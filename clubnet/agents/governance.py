"""Agent governance logic for ClubNet"""

import asyncio
import time
from typing import Any, Optional
from collections import defaultdict
import logging

from .base import BaseAgent, AgentAction
from ..sensors.base import SensorReading
from ..protocol.messages import ClubNetMessage, MessageType

logger = logging.getLogger(__name__)


class GovernanceAgent(BaseAgent):
    def __init__(
        self,
        agent_id: str,
        decision_threshold: float = 0.75,
        learning_rate: float = 0.01,
    ):
        super().__init__(agent_id, decision_threshold, learning_rate)
        
        self._consensus_threshold = 0.6
        self._peer_states: dict[str, dict] = {}
        self._governance_rules: dict[str, Any] = {}
        self._voting_records: dict[str, list] = defaultdict(list)

    async def analyze(self, readings: dict[str, SensorReading]) -> dict[str, Any]:
        analysis = {
            "readings_count": len(readings),
            "anomalies": [],
            "aggregates": {},
            "confidence": 0.0,
        }

        if not readings:
            analysis["confidence"] = 0.5
            return analysis

        values = []
        for sensor_id, reading in readings.items():
            values.append(reading.value)
            if reading.quality < 0.5:
                analysis["anomalies"].append({
                    "sensor_id": sensor_id,
                    "reason": "low_quality",
                    "quality": reading.quality,
                })

        if values:
            analysis["aggregates"]["mean"] = sum(values) / len(values)
            analysis["aggregates"]["min"] = min(values)
            analysis["aggregates"]["max"] = max(values)
            analysis["aggregates"]["count"] = len(values)

        anomaly_ratio = len(analysis["anomalies"]) / max(len(readings), 1)
        analysis["confidence"] = 1.0 - anomaly_ratio

        return analysis

    async def decide(self, analysis: dict[str, Any]) -> list[AgentAction]:
        actions = []
        anomalies = analysis.get("anomalies", [])

        for anomaly in anomalies:
            actions.append(AgentAction(
                action_id=f"fix_{anomaly['sensor_id']}",
                action_type="SENSOR_RECALIBRATE",
                target=anomaly["sensor_id"],
                params={"reason": anomaly["reason"]},
                confidence=analysis["confidence"],
            ))

        if analysis.get("aggregates", {}).get("mean", 0) > 100:
            actions.append(AgentAction(
                action_id="alert_high_value",
                action_type="ALERT_THRESHOLD",
                target="all",
                params={"condition": "high", "value": analysis["aggregates"]["mean"]},
                confidence=analysis["confidence"],
            ))

        return actions

    async def execute(self, actions: list[AgentAction]) -> dict[str, Any]:
        results = {}
        
        for action in actions:
            try:
                if action.action_type == "SENSOR_RECALIBRATE":
                    if self._node and self._node.sensor_hub:
                        await self._node.sensor_hub.recalibrate(action.target)
                        results[action.action_id] = {"status": "calibrated"}
                
                elif action.action_type == "ALERT_THRESHOLD":
                    results[action.action_id] = {
                        "status": "alert_sent",
                        "condition": action.params.get("condition"),
                    }
                
                else:
                    results[action.action_id] = {"status": "unknown_action"}
                    
            except Exception as e:
                results[action.action_id] = {"status": "error", "message": str(e)}

        return results

    async def sync_with_peers(self, states: dict[str, dict]) -> None:
        self._peer_states.update(states)

    async def request_consensus(
        self,
        topic: str,
        value: Any,
        ttl: int = 3,
    ) -> Optional[bool]:
        if self._node is None:
            return None

        msg = ClubNetMessage(
            msg_type=MessageType.STATE_UPDATE,
            sender=self._node.node_id,
            payload={
                "topic": topic,
                "value": value,
                "ttl": ttl,
                "type": "consensus_request",
            },
            ttl=ttl,
        )

        votes_for = 1
        votes_against = 0

        self._voting_records[topic].append({
            "voter": self._node.node_id,
            "vote": True,
            "timestamp": int(time.time()),
        })

        return votes_for / (votes_for + votes_against) >= self._consensus_threshold

    def get_governance_status(self) -> dict:
        return {
            "peer_count": len(self._peer_states),
            "governance_rules": len(self._governance_rules),
            "voting_records": {k: len(v) for k, v in self._voting_records.items()},
            "consensus_threshold": self._consensus_threshold,
        }
