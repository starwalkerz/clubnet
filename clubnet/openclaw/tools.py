"""ClubNet tools for OpenClaw integration"""

import asyncio
import time
from typing import Any, Optional
from dataclasses import dataclass


@dataclass
class ToolParameter:
    name: str
    type: str
    description: str
    required: bool = False
    default: Any = None


@dataclass
class ClubNetTool:
    name: str
    description: str
    parameters: list[ToolParameter]
    
    def to_schema(self) -> dict:
        properties = {}
        required = []
        
        for param in self.parameters:
            properties[param.name] = {
                "type": param.type,
                "description": param.description,
            }
            if param.default is not None:
                properties[param.name]["default"] = param.default
            if param.required:
                required.append(param.name)
        
        return {
            "name": self.name,
            "description": self.description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required if required else None,
            },
        }


class SensorTool:
    name = "sensor_read"
    description = "Read sensor data from ClubNet edge node"
    
    parameters = [
        ToolParameter("sensor_id", "string", "Sensor ID to read", required=False),
        ToolParameter("all", "boolean", "Read all sensors", required=False, default=False),
    ]
    
    def __init__(self, edge_node):
        self.edge_node = edge_node
    
    async def __call__(self, sensor_id: Optional[str] = None, all: bool = False) -> dict:
        if not self.edge_node or not self.edge_node.sensor_hub:
            return {"error": "No sensor hub available"}
        
        if all or not sensor_id:
            readings = await self.edge_node.sensor_hub.get_all_readings()
            return {
                "readings": {
                    sid: {
                        "value": r.value,
                        "unit": r.unit,
                        "quality": r.quality,
                        "timestamp": r.timestamp,
                    }
                    for sid, r in readings.items()
                },
                "count": len(readings),
            }
        else:
            reading = await self.edge_node.sensor_hub.read_sensor(sensor_id)
            if reading:
                return {
                    "sensor_id": sensor_id,
                    "value": reading.value,
                    "unit": reading.unit,
                    "quality": reading.quality,
                    "timestamp": reading.timestamp,
                }
            return {"error": f"Sensor {sensor_id} not found"}


class NodeStatusTool:
    name = "node_status"
    description = "Get ClubNet edge node status"
    
    parameters = [
        ToolParameter("extended", "boolean", "Get extended status", required=False, default=False),
    ]
    
    def __init__(self, edge_node):
        self.edge_node = edge_node
    
    async def __call__(self, extended: bool = False) -> dict:
        if not self.edge_node:
            return {"error": "No edge node available"}
        
        if extended:
            return self.edge_node.get_extended_status()
        return self.edge_node.get_status()


class AgentControlTool:
    name = "agent_control"
    description = "Control ClubNet AI agent"
    
    parameters = [
        ToolParameter("action", "string", "Action: status, suspend, resume, calibrate", required=True),
        ToolParameter("target", "string", "Target (sensor_id or all)", required=False, default="all"),
    ]
    
    def __init__(self, edge_node):
        self.edge_node = edge_node
    
    async def __call__(self, action: str, target: str = "all") -> dict:
        if not self.edge_node:
            return {"error": "No edge node available"}
        
        if action == "status":
            if self.edge_node.agent:
                return self.edge_node.agent.get_status()
            return {"error": "No agent available"}
        
        elif action == "calibrate" and target != "all":
            if self.edge_node.sensor_hub:
                success = await self.edge_node.sensor_hub.recalibrate(target)
                return {"status": "success" if success else "failed", "sensor_id": target}
            return {"error": "No sensor hub available"}
        
        elif action == "suspend":
            if self.edge_node.agent:
                await self.edge_node.agent.stop()
                return {"status": "suspended"}
            return {"error": "No agent available"}
        
        elif action == "resume":
            if self.edge_node.agent:
                await self.edge_node.agent.start()
                return {"status": "resumed"}
            return {"error": "No agent available"}
        
        return {"error": f"Unknown action: {action}"}


class GossipTool:
    name = "gossip_status"
    description = "Get gossip protocol status"
    
    parameters = [
        ToolParameter("peers", "boolean", "Get peer list", required=False, default=False),
    ]
    
    def __init__(self, edge_node):
        self.edge_node = edge_node
    
    async def __call__(self, peers: bool = False) -> dict:
        if not self.edge_node:
            return {"error": "No edge node available"}
        
        stats = self.edge_node.gossip.get_network_stats()
        
        if peers:
            active = self.edge_node.gossip.get_active_peers()
            stats["peer_list"] = active
        
        return stats


class CommandTool:
    name = "execute_command"
    description = "Execute a ClubNet admin command"
    
    parameters = [
        ToolParameter("command_type", "string", "Command type", required=True),
        ToolParameter("params", "object", "Command parameters", required=False, default={}),
        ToolParameter("target", "string", "Target node ID", required=False, default="all"),
    ]
    
    def __init__(self, edge_node, command_executor):
        self.edge_node = edge_node
        self.command_executor = command_executor
    
    async def __call__(
        self,
        command_type: str,
        params: dict = None,
        target: str = "all",
    ) -> dict:
        if not self.command_executor:
            return {"error": "No command executor available"}
        
        if params is None:
            params = {}
        
        result = await self.command_executor.execute(
            command_type=command_type,
            params=params,
            target=target,
            executor_id="openclaw_adapter",
        )
        
        return result


class ClubNetTools:
    """Collection of ClubNet tools for OpenClaw"""
    
    def __init__(self, edge_node=None, command_executor=None):
        self.edge_node = edge_node
        self.command_executor = command_executor
        self._tools: dict[str, Any] = {}
        
        if edge_node:
            self._initialize_tools()
    
    def _initialize_tools(self):
        self._tools["sensor_read"] = SensorTool(self.edge_node)
        self._tools["node_status"] = NodeStatusTool(self.edge_node)
        self._tools["agent_control"] = AgentControlTool(self.edge_node)
        self._tools["gossip_status"] = GossipTool(self.edge_node)
        
        if self.command_executor:
            self._tools["execute_command"] = CommandTool(self.edge_node, self.command_executor)
    
    def get_tools(self) -> dict[str, Any]:
        return self._tools
    
    def get_tool_schemas(self) -> list[dict]:
        schemas = []
        for tool in self._tools.values():
            if hasattr(tool, 'to_schema'):
                schemas.append(tool.to_schema())
            else:
                schemas.append({
                    "name": getattr(tool, 'name', 'unknown'),
                    "description": getattr(tool, 'description', ''),
                    "parameters": {
                        "type": "object",
                        "properties": {},
                    },
                })
        return schemas
    
    def get_tool(self, name: str) -> Optional[Any]:
        return self._tools.get(name)
    
    async def execute_tool(self, name: str, **kwargs) -> Any:
        tool = self.get_tool(name)
        if not tool:
            return {"error": f"Tool {name} not found"}
        
        try:
            if asyncio.iscoroutinefunction(tool):
                return await tool(**kwargs)
            else:
                return tool(**kwargs)
        except Exception as e:
            return {"error": str(e)}
