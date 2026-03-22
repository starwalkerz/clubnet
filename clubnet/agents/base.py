"""Base agent class for ClubNet AI governance"""

import asyncio
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional
import logging

from ..sensors.base import SensorReading

logger = logging.getLogger(__name__)


@dataclass
class AgentAction:
    action_id: str
    action_type: str
    target: str
    params: dict[str, Any]
    confidence: float
    timestamp: int = field(default_factory=lambda: int(time.time()))
    executed: bool = False


class BaseAgent(ABC):
    def __init__(
        self,
        agent_id: str,
        decision_threshold: float = 0.75,
        learning_rate: float = 0.01,
        max_actions_per_cycle: int = 5,
    ):
        self.agent_id = agent_id
        self.decision_threshold = decision_threshold
        self.learning_rate = learning_rate
        self.max_actions_per_cycle = max_actions_per_cycle
        
        self._node = None
        self._running = False
        self._cycle_count = 0
        self._last_cycle_time = 0.0
        self._results_cache: dict[str, Any] = {}
        self._pending_actions: list[AgentAction] = []
        self._action_history: list[AgentAction] = []
        self._model_weights: dict[str, float] = {}

    def set_node(self, node) -> None:
        self._node = node

    @abstractmethod
    async def analyze(self, readings: dict[str, SensorReading]) -> dict[str, Any]:
        pass

    @abstractmethod
    async def decide(self, analysis: dict[str, Any]) -> list[AgentAction]:
        pass

    @abstractmethod
    async def execute(self, actions: list[AgentAction]) -> dict[str, Any]:
        pass

    async def process(self, readings: dict[str, SensorReading]) -> dict[str, Any]:
        self._cycle_count += 1
        self._last_cycle_time = time.time()

        analysis = await self.analyze(readings)
        self._results_cache["analysis"] = analysis

        if analysis.get("confidence", 0) >= self.decision_threshold:
            actions = await self.decide(analysis)
            self._pending_actions = actions[:self.max_actions_per_cycle]
            
            results = await self.execute(self._pending_actions)
            self._results_cache["actions"] = results
            
            for action in self._pending_actions:
                action.executed = True
                self._action_history.append(action)
            
            self._results_cache["executed_count"] = len([a for a in self._pending_actions if a.executed])
        else:
            self._results_cache["executed_count"] = 0
            logger.debug(f"Analysis confidence below threshold: {analysis.get('confidence', 0)}")

        self._results_cache["cycle"] = self._cycle_count
        self._results_cache["timestamp"] = int(time.time())

        return self._results_cache

    async def learn(self, outcomes: dict[str, Any]) -> None:
        for key, value in outcomes.items():
            if key in self._model_weights:
                error = value - self._model_weights[key]
                self._model_weights[key] += self.learning_rate * error

    def get_results(self) -> dict[str, Any]:
        return dict(self._results_cache)

    def get_status(self) -> dict:
        return {
            "agent_id": self.agent_id,
            "cycle_count": self._cycle_count,
            "last_cycle_time": self._last_cycle_time,
            "pending_actions": len(self._pending_actions),
            "action_history_count": len(self._action_history),
            "model_weights": dict(self._model_weights),
        }

    async def start(self) -> None:
        self._running = True
        asyncio.create_task(self._run_loop())

    async def stop(self) -> None:
        self._running = False

    async def _run_loop(self) -> None:
        while self._running:
            try:
                await asyncio.sleep(5.0)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Agent loop error: {e}")
