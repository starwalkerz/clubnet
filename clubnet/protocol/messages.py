"""Message types for ClubNet protocol"""

from enum import Enum
from dataclasses import dataclass, field
from typing import Any, Optional
import time
import uuid


class MessageType(Enum):
    STATE_UPDATE = "state_update"
    HEARTBEAT = "heartbeat"
    INFERENCE_RESULT = "inference_result"
    ADMIN_COMMAND = "admin_command"
    SENSOR_SYNC = "sensor_sync"
    RESPONSE = "response"
    ERROR = "error"
    JOIN = "join"
    LEAVE = "leave"


@dataclass
class ClubNetMessage:
    version: str = "1.0"
    msg_type: MessageType = MessageType.HEARTBEAT
    sender: str = ""
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    payload: dict[str, Any] = field(default_factory=dict)
    signature: Optional[str] = None
    timestamp: int = field(default_factory=lambda: int(time.time()))
    ttl: int = 10
    target: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "msg_type": self.msg_type.value,
            "sender": self.sender,
            "message_id": self.message_id,
            "payload": self.payload,
            "signature": self.signature,
            "timestamp": self.timestamp,
            "ttl": self.ttl,
            "target": self.target,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ClubNetMessage":
        return cls(
            version=data.get("version", "1.0"),
            msg_type=MessageType(data.get("msg_type", "heartbeat")),
            sender=data.get("sender", ""),
            message_id=data.get("message_id", str(uuid.uuid4())),
            payload=data.get("payload", {}),
            signature=data.get("signature"),
            timestamp=data.get("timestamp", int(time.time())),
            ttl=data.get("ttl", 10),
            target=data.get("target"),
        )

    def decrement_ttl(self) -> bool:
        self.ttl -= 1
        return self.ttl > 0

    def is_expired(self) -> bool:
        return self.ttl <= 0


@dataclass
class StateUpdatePayload:
    node_id: str
    position: tuple[float, float]
    sensors: dict[str, Any]
    inference_results: dict[str, Any]
    health: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "node_id": self.node_id,
            "position": list(self.position),
            "sensors": self.sensors,
            "inference_results": self.inference_results,
            "health": self.health,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "StateUpdatePayload":
        return cls(
            node_id=data["node_id"],
            position=tuple(data["position"]) if isinstance(data["position"], list) else data["position"],
            sensors=data.get("sensors", {}),
            inference_results=data.get("inference_results", {}),
            health=data.get("health", "unknown"),
            metadata=data.get("metadata", {}),
        )


@dataclass
class CommandPayload:
    command_id: str
    command_type: str
    target: str
    params: dict[str, Any]
    issued_by: str
    timestamp: int

    def to_dict(self) -> dict:
        return {
            "command_id": self.command_id,
            "command_type": self.command_type,
            "target": self.target,
            "params": self.params,
            "issued_by": self.issued_by,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "CommandPayload":
        return cls(
            command_id=data["command_id"],
            command_type=data["command_type"],
            target=data["target"],
            params=data.get("params", {}),
            issued_by=data["issued_by"],
            timestamp=data["timestamp"],
        )


@dataclass
class HeartbeatPayload:
    node_id: str
    is_alive: bool = True
    peer_count: int = 0
    uptime: float = 0.0

    def to_dict(self) -> dict:
        return {
            "node_id": self.node_id,
            "is_alive": self.is_alive,
            "peer_count": self.peer_count,
            "uptime": self.uptime,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "HeartbeatPayload":
        return cls(
            node_id=data["node_id"],
            is_alive=data.get("is_alive", True),
            peer_count=data.get("peer_count", 0),
            uptime=data.get("uptime", 0.0),
        )
