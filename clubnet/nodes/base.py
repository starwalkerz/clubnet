"""Base node class for ClubNet"""

import asyncio
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional
import logging

from ..protocol.gossip import GossipProtocol
from ..protocol.messages import ClubNetMessage, MessageType, HeartbeatPayload

logger = logging.getLogger(__name__)


@dataclass
class NodeState:
    node_id: str
    position: tuple[float, float]
    sensors: dict[str, Any]
    inference_results: dict[str, Any]
    health: str = "unknown"
    last_updated: int = field(default_factory=lambda: int(time.time()))
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "node_id": self.node_id,
            "position": list(self.position),
            "sensors": self.sensors,
            "inference_results": self.inference_results,
            "health": self.health,
            "last_updated": self.last_updated,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "NodeState":
        return cls(
            node_id=data["node_id"],
            position=tuple(data["position"]) if isinstance(data["position"], list) else data["position"],
            sensors=data.get("sensors", {}),
            inference_results=data.get("inference_results", {}),
            health=data.get("health", "unknown"),
            last_updated=data.get("last_updated", int(time.time())),
            metadata=data.get("metadata", {}),
        )


class BaseNode(ABC):
    def __init__(
        self,
        node_id: Optional[str] = None,
        position: tuple[float, float] = (0.0, 0.0),
        gossip_config: Optional[dict] = None,
    ):
        self.node_id = node_id or str(uuid.uuid4())[:8]
        self.position = position
        self.start_time = time.time()
        
        gossip_cfg = gossip_config or {}
        self.gossip = GossipProtocol(
            node_id=self.node_id,
            fanout=gossip_cfg.get("fanout", 3),
            interval=gossip_cfg.get("interval", 2.0),
            staleness=gossip_cfg.get("staleness", 30),
        )
        
        self._state: Optional[NodeState] = None
        self._running = False
        self._heartbeat_interval = 5.0

    @property
    def uptime(self) -> float:
        return time.time() - self.start_time

    @abstractmethod
    async def initialize(self) -> None:
        pass

    @abstractmethod
    async def collect_state(self) -> NodeState:
        pass

    async def update_state(self) -> None:
        self._state = await self.collect_state()
        await self.gossip.broadcast_state(self._state.to_dict())

    async def start(self) -> None:
        self._running = True
        await self.initialize()
        await self.gossip.start()
        asyncio.create_task(self._state_loop())
        asyncio.create_task(self._heartbeat_loop())
        logger.info(f"Node {self.node_id} started")

    async def stop(self) -> None:
        self._running = False
        await self.gossip.stop()
        logger.info(f"Node {self.node_id} stopped")

    async def _state_loop(self) -> None:
        while self._running:
            try:
                await self.update_state()
                await asyncio.sleep(2.0)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"State loop error: {e}")

    async def _heartbeat_loop(self) -> None:
        while self._running:
            try:
                await asyncio.sleep(self._heartbeat_interval)
                msg = ClubNetMessage(
                    msg_type=MessageType.HEARTBEAT,
                    sender=self.node_id,
                    payload=HeartbeatPayload(
                        node_id=self.node_id,
                        is_alive=True,
                        peer_count=len(self.gossip.get_active_peers()),
                        uptime=self.uptime,
                    ).to_dict(),
                )
                await self.gossip.receive_message(msg)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Heartbeat error: {e}")

    def get_status(self) -> dict:
        return {
            "node_id": self.node_id,
            "position": self.position,
            "health": self._state.health if self._state else "unknown",
            "uptime": self.uptime,
            "gossip_stats": self.gossip.get_network_stats(),
        }
