"""OpenClaw compatibility layer for ClubNet"""

from .agent_adapter import OpenClawAgentAdapter
from .tools import (
    ClubNetTools,
    SensorTool,
    NodeStatusTool,
    AgentControlTool,
    GossipTool,
)
from .soul_template import SOUL_TEMPLATE

__all__ = [
    "OpenClawAgentAdapter",
    "ClubNetTools",
    "SensorTool",
    "NodeStatusTool",
    "AgentControlTool",
    "GossipTool",
    "SOUL_TEMPLATE",
]
