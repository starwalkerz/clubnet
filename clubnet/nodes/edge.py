"""Edge node implementation for ClubNet"""

import asyncio
import logging
from typing import Optional, Any, Callable
from dataclasses import dataclass

from .base import BaseNode, NodeState
from ..protocol.messages import ClubNetMessage, MessageType
from ..agents.base import BaseAgent
from ..sensors.handler import SensorHub

logger = logging.getLogger(__name__)


class EdgeNode(BaseNode):
    def __init__(
        self,
        node_id: Optional[str] = None,
        position: tuple[float, float] = (0.0, 0.0),
        gossip_config: Optional[dict] = None,
    ):
        super().__init__(node_id, position, gossip_config)
        
        self.sensor_hub: Optional[SensorHub] = None
        self.agent: Optional[BaseAgent] = None
        self._command_handlers: dict[str, Callable] = {}
        self._inference_cache: dict[str, Any] = {}

    async def initialize(self) -> None:
        self.sensor_hub = SensorHub(node_id=self.node_id)
        await self.sensor_hub.start()
        
        self.gossip.register_handler(MessageType.ADMIN_COMMAND, self._handle_admin_command)
        self.gossip.register_handler(MessageType.SENSOR_SYNC, self._handle_sensor_sync)
        
        logger.info(f"Edge node {self.node_id} initialized")

    async def collect_state(self) -> NodeState:
        sensor_data = {}
        if self.sensor_hub:
            readings = await self.sensor_hub.get_all_readings()
            for sensor_id, reading in readings.items():
                sensor_data[sensor_id] = reading.to_dict()

        inference_results = {}
        if self.agent:
            inference_results = self.agent.get_results()

        return NodeState(
            node_id=self.node_id,
            position=self.position,
            sensors=sensor_data,
            inference_results=inference_results,
            health="healthy",
            metadata={
                "agent_active": self.agent is not None,
                "sensors_count": len(sensor_data),
            },
        )

    def set_agent(self, agent: BaseAgent) -> None:
        self.agent = agent
        self.agent.set_node(self)
        logger.info(f"Agent attached to node {self.node_id}")

    def register_command_handler(self, command_type: str, handler: Callable) -> None:
        self._command_handlers[command_type] = handler
        logger.debug(f"Registered handler for command: {command_type}")

    async def _handle_admin_command(self, msg: ClubNetMessage) -> None:
        if msg.target and msg.target != self.node_id and msg.target != "all":
            return

        payload = msg.payload
        command_type = payload.get("command_type")
        
        if command_type in self._command_handlers:
            try:
                await self._command_handlers[command_type](payload)
                logger.info(f"Executed command: {command_type} on {self.node_id}")
            except Exception as e:
                logger.error(f"Command execution failed: {e}")
        else:
            logger.warning(f"Unknown command type: {command_type}")

    async def _handle_sensor_sync(self, msg: ClubNetMessage) -> None:
        if self.sensor_hub:
            sync_data = msg.payload.get("sensors", {})
            for sensor_id, data in sync_data.items():
                await self.sensor_hub.update_sensor_config(sensor_id, data)

    async def execute_command(self, command_type: str, params: dict) -> dict:
        if command_type not in self._command_handlers:
            return {"status": "error", "message": f"Unknown command: {command_type}"}
        
        try:
            result = await self._command_handlers[command_type](params)
            return {"status": "success", "result": result}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    async def run_inference_cycle(self) -> dict[str, Any]:
        if not self.agent or not self.sensor_hub:
            return {}
        
        readings = await self.sensor_hub.get_all_readings()
        self._inference_cache = await self.agent.process(readings)
        return self._inference_cache

    def get_extended_status(self) -> dict:
        base = self.get_status()
        base.update({
            "inference_cache_size": len(self._inference_cache),
            "registered_commands": list(self._command_handlers.keys()),
            "sensor_status": self.sensor_hub.get_status() if self.sensor_hub else {},
            "agent_status": self.agent.get_status() if self.agent else None,
        })
        return base
