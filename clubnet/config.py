"""Configuration management for ClubNet"""

import os
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, field

import yaml


@dataclass
class NetworkConfig:
    subnet_uid: Optional[int] = None
    chain_endpoint: str = "wss://entrypoint-finney.opentensor.ai:443"
    hotkey: Optional[str] = None
    coldkey: Optional[str] = None


@dataclass
class GossipConfig:
    fanout: int = 3
    interval: float = 2.0
    staleness: int = 30
    max_peers: int = 10


@dataclass
class SensorConfig:
    poll_interval: float = 1.0
    buffer_size: int = 100
    retention: int = 3600


@dataclass
class AgentConfig:
    decision_threshold: float = 0.75
    learning_rate: float = 0.01
    max_actions_per_cycle: int = 5


@dataclass
class LoggingConfig:
    level: str = "INFO"
    transmit_to_admin: bool = True
    batch_size: int = 50
    transmit_interval: float = 10.0


@dataclass
class ClubNetConfig:
    network: NetworkConfig = field(default_factory=NetworkConfig)
    gossip: GossipConfig = field(default_factory=GossipConfig)
    sensors: SensorConfig = field(default_factory=SensorConfig)
    agents: AgentConfig = field(default_factory=AgentConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    node_id: Optional[str] = None
    position: tuple[float, float] = (0.0, 0.0)

    @classmethod
    def from_yaml(cls, path: Path) -> "ClubNetConfig":
        if not path.exists():
            return cls()
        with open(path) as f:
            data = yaml.safe_load(f)
        if not data:
            return cls()
        
        config = cls()
        if "network" in data:
            config.network = NetworkConfig(**data["network"])
        if "gossip" in data:
            config.gossip = GossipConfig(**data["gossip"])
        if "sensors" in data:
            config.sensors = SensorConfig(**data["sensors"])
        if "agents" in data:
            config.agents = AgentConfig(**data["agents"])
        if "logging" in data:
            config.logging = LoggingConfig(**data["logging"])
        if "node_id" in data:
            config.node_id = data["node_id"]
        if "position" in data:
            config.position = tuple(data["position"])
        return config

    def to_yaml(self, path: Path) -> None:
        data = {
            "network": self.network.__dict__,
            "gossip": self.gossip.__dict__,
            "sensors": self.sensors.__dict__,
            "agents": self.agents.__dict__,
            "logging": self.logging.__dict__,
            "node_id": self.node_id,
            "position": list(self.position),
        }
        with open(path, "w") as f:
            yaml.dump(data, f, default_flow_style=False)


def load_config(config_path: Optional[str] = None) -> ClubNetConfig:
    if config_path:
        return ClubNetConfig.from_yaml(Path(config_path))
    
    env_path = os.getenv("CLUBNET_CONFIG")
    if env_path:
        return ClubNetConfig.from_yaml(Path(env_path))
    
    default_path = Path.home() / ".clubnet" / "config.yaml"
    if default_path.exists():
        return ClubNetConfig.from_yaml(default_path)
    
    return ClubNetConfig()
