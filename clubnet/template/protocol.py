import bittensor as bt
import torch
from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from enum import Enum


class MessageType(str, Enum):
    STATE = "STATE"
    COMMAND = "COMMAND"
    RESPONSE = "RESPONSE"
    ERROR = "ERROR"
    SENSOR_DATA = "SENSOR_DATA"
    INFERENCE = "INFERENCE"


@dataclass
class ClubNetSynapse(bt.Synapse):
    version: str = "1.0"
    msg_type: str = "STATE"
    sender: str = ""
    payload: bytes = b""
    ttl: int = 10
    timestamp: int = 0

    def deserialize(self) -> dict:
        return {
            "version": self.version,
            "msg_type": self.msg_type,
            "sender": self.sender,
            "payload": self.payload.decode() if self.payload else "",
            "ttl": self.ttl,
            "timestamp": self.timestamp
        }


@dataclass
class SensorDataRequest(bt.Synapse):
    sensor_ids: List[str] = None
    time_range: Optional[tuple] = None
    
    def deserialize(self) -> dict:
        return {
            "sensor_ids": self.sensor_ids or [],
            "time_range": self.time_range
        }


@dataclass
class SensorDataResponse(bt.Synapse):
    readings: List[Dict[str, Any]] = None
    
    def deserialize(self) -> dict:
        return {
            "readings": self.readings or []
        }


@dataclass
class InferenceRequest(bt.Synapse):
    sensor_data: List[Dict[str, Any]] = None
    model_type: str = "default"
    params: Dict[str, Any] = None
    
    def deserialize(self) -> dict:
        return {
            "sensor_data": self.sensor_data or [],
            "model_type": self.model_type,
            "params": self.params or {}
        }


@dataclass
class InferenceResponse(bt.Synapse):
    results: List[Dict[str, Any]] = None
    confidence: float = 0.0
    
    def deserialize(self) -> dict:
        return {
            "results": self.results or [],
            "confidence": self.confidence
        }


@dataclass
class StateQuery(bt.Synapse):
    state_type: str = "full"
    include_sensors: bool = True
    include_inference: bool = True
    
    def deserialize(self) -> dict:
        return {
            "state_type": self.state_type,
            "include_sensors": self.include_sensors,
            "include_inference": self.include_inference
        }


@dataclass
class StateResponse(bt.Synapse):
    node_id: str = ""
    state: Dict[str, Any] = None
    version: str = "1.0"
    
    def deserialize(self) -> dict:
        return {
            "node_id": self.node_id,
            "state": self.state or {},
            "version": self.version
        }
