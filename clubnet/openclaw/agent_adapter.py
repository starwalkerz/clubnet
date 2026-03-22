"""OpenClaw agent adapter for ClubNet edge nodes"""

import asyncio
import json
import logging
from typing import Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class OpenClawMessageType(Enum):
    USER_MESSAGE = "user_message"
    SYSTEM_MESSAGE = "system_message"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    HEARTBEAT = "heartbeat"


@dataclass
class OpenClawMessage:
    msg_type: OpenClawMessageType
    content: Any
    metadata: dict = field(default_factory=dict)
    session_id: str = "main"
    timestamp: int = 0


@dataclass
class OpenClawToolCall:
    tool_name: str
    parameters: dict
    call_id: str


@dataclass
class OpenClawResponse:
    message: str
    tool_calls: list[OpenClawToolCall] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)


class OpenClawAgentAdapter:
    """
    Adapter that makes ClubNet edge nodes compatible with OpenClaw.
    
    This adapter:
    - Exposes ClubNet functionality as OpenClaw tools
    - Bridges OpenClaw messages to ClubNet protocol
    - Enables OpenClaw agents to control ClubNet nodes
    """

    def __init__(
        self,
        node_id: str,
        edge_node=None,
        tools: Optional[list] = None,
    ):
        self.node_id = node_id
        self.edge_node = edge_node
        self._tools: dict[str, Callable] = {}
        self._session_handlers: dict[str, Callable] = {}
        self._running = False
        
        if tools:
            for tool in tools:
                self.register_tool(tool)

    def register_tool(self, tool: Callable) -> None:
        tool_name = getattr(tool, 'name', tool.__name__)
        self._tools[tool_name] = tool
        logger.info(f"Registered OpenClaw tool: {tool_name}")

    def unregister_tool(self, tool_name: str) -> bool:
        if tool_name in self._tools:
            del self._tools[tool_name]
            return True
        return False

    def get_tool_schemas(self) -> list[dict]:
        schemas = []
        for name, tool in self._tools.items():
            schema = {
                "name": name,
                "description": getattr(tool, 'description', f"ClubNet tool: {name}'),
                "parameters": getattr(tool, 'parameters', {"type": "object", "properties": {}}),
            }
            schemas.append(schema)
        return schemas

    async def process_message(self, message: OpenClawMessage) -> OpenClawResponse:
        if message.msg_type == OpenClawMessageType.USER_MESSAGE:
            return await self._handle_user_message(message)
        elif message.msg_type == OpenClawMessageType.TOOL_RESULT:
            return await self._handle_tool_result(message)
        else:
            return OpenClawResponse(message="Unsupported message type")

    async def _handle_user_message(self, message: OpenClawMessage) -> OpenClawResponse:
        content = message.content
        
        if isinstance(content, str):
            return await self._route_message(content, message)
        
        return OpenClawResponse(message="Message received")

    async def _handle_tool_result(self, message: OpenClawMessage) -> OpenClawResponse:
        result = message.content
        tool_name = message.metadata.get("tool_name")
        
        logger.info(f"Tool result for {tool_name}: {result}")
        return OpenClawResponse(
            message=f"Tool {tool_name} completed",
            metadata={"result": result}
        )

    async def _route_message(self, content: str, message: OpenClawMessage) -> OpenClawResponse:
        content_lower = content.lower()
        
        if "sensor" in content_lower or "read" in content_lower:
            return await self._handle_sensor_query(content)
        elif "status" in content_lower or "node" in content_lower:
            return await self._handle_status_query()
        elif "gossip" in content_lower or "network" in content_lower:
            return await self._handle_network_query()
        elif "agent" in content_lower or "control" in content_lower:
            return await self._handle_agent_control(content)
        else:
            return OpenClawResponse(
                message=f"ClubNet node {self.node_id} received: {content}",
                tool_calls=self._generate_relevant_tools()
            )

    async def _handle_sensor_query(self, content: str) -> OpenClawResponse:
        if not self.edge_node or not self.edge_node.sensor_hub:
            return OpenClawResponse(message="No sensor hub available")
        
        readings = await self.edge_node.sensor_hub.get_all_readings()
        
        if not readings:
            return OpenClawResponse(message="No sensor readings available")
        
        summary = []
        for sensor_id, reading in readings.items():
            summary.append(f"{sensor_id}: {reading.value} {reading.unit}")
        
        return OpenClawResponse(
            message=f"Sensor readings:\n" + "\n".join(summary),
            metadata={"type": "sensor_readings", "count": len(readings)}
        )

    async def _handle_status_query(self) -> OpenClawResponse:
        if not self.edge_node:
            return OpenClawResponse(message="No edge node available")
        
        status = self.edge_node.get_extended_status()
        
        return OpenClawResponse(
            message=f"Node {self.node_id} status: {status.get('health', 'unknown')}",
            metadata=status
        )

    async def _handle_network_query(self) -> OpenClawResponse:
        if not self.edge_node:
            return OpenClawResponse(message="No edge node available")
        
        gossip_stats = self.edge_node.gossip.get_network_stats()
        
        return OpenClawResponse(
            message=f"Network peers: {gossip_stats.get('active_peers', 0)}",
            metadata=gossip_stats
        )

    async def _handle_agent_control(self, content: str) -> OpenClawResponse:
        if not self.edge_node or not self.edge_node.agent:
            return OpenClawResponse(message="No agent available")
        
        agent_status = self.edge_node.agent.get_status()
        
        return OpenClawResponse(
            message=f"Agent status: Cycle {agent_status.get('cycle_count', 0)}",
            metadata=agent_status
        )

    def _generate_relevant_tools(self) -> list[OpenClawToolCall]:
        tools = []
        for name in self._tools:
            tools.append(OpenClawToolCall(
                tool_name=name,
                parameters={},
                call_id=f"suggested_{name}"
            ))
        return tools

    async def call_tool(self, tool_name: str, parameters: dict) -> Any:
        if tool_name not in self._tools:
            raise ValueError(f"Unknown tool: {tool_name}")
        
        tool = self._tools[tool_name]
        
        try:
            if asyncio.iscoroutinefunction(tool):
                return await tool(**parameters)
            else:
                return tool(**parameters)
        except Exception as e:
            logger.error(f"Tool {tool_name} failed: {e}")
            return {"error": str(e)}

    async def subscribe_to_session(self, session_id: str, handler: Callable) -> None:
        self._session_handlers[session_id] = handler
        logger.info(f"Subscribed to session: {session_id}")

    async def unsubscribe_from_session(self, session_id: str) -> bool:
        if session_id in self._session_handlers:
            del self._session_handlers[session_id]
            return True
        return False

    async def broadcast_to_sessions(self, message: OpenClawMessage) -> int:
        sent = 0
        for session_id, handler in self._session_handlers.items():
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(message)
                else:
                    handler(message)
                sent += 1
            except Exception as e:
                logger.error(f"Failed to broadcast to session {session_id}: {e}")
        return sent

    def get_adapter_info(self) -> dict:
        return {
            "node_id": self.node_id,
            "adapter_type": "openclaw",
            "version": "1.0.0",
            "registered_tools": list(self._tools.keys()),
            "active_sessions": list(self._session_handlers.keys()),
        }
