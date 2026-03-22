"""Inference engine for ClubNet agents"""

import asyncio
import time
from typing import Any, Optional
import logging

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

from .base import BaseAgent, AgentAction
from ..sensors.base import SensorReading

logger = logging.getLogger(__name__)


class InferenceEngine:
    def __init__(self, model_path: Optional[str] = None):
        self.model_path = model_path
        self._model = None
        self._is_loaded = False

    async def load(self) -> bool:
        if self._is_loaded:
            return True
        
        if self.model_path:
            logger.info(f"Loading model from {self.model_path}")
        
        self._is_loaded = True
        return True

    def predict(self, features: list[float]) -> dict[str, Any]:
        if not self._is_loaded:
            return {"error": "model_not_loaded"}
        
        if not HAS_NUMPY:
            return self._simple_predict(features)
        
        try:
            features_array = np.array(features).reshape(1, -1)
            return {
                "prediction": float(np.mean(features_array)),
                "confidence": 0.85,
            }
        except Exception as e:
            logger.error(f"Prediction error: {e}")
            return {"error": str(e)}

    def _simple_predict(self, features: list[float]) -> dict[str, Any]:
        if not features:
            return {"prediction": 0.0, "confidence": 0.0}
        
        mean_val = sum(features) / len(features)
        return {
            "prediction": mean_val,
            "confidence": 0.7,
        }

    async def train(self, X: list[list[float]], y: list[float]) -> dict[str, Any]:
        if not HAS_NUMPY:
            return {"status": "skipped", "reason": "numpy_not_available"}
        
        logger.info(f"Training on {len(X)} samples")
        return {"status": "trained", "samples": len(X)}


class InferenceAgent(BaseAgent):
    def __init__(
        self,
        agent_id: str,
        decision_threshold: float = 0.75,
        inference_config: Optional[dict] = None,
    ):
        super().__init__(agent_id, decision_threshold)
        
        config = inference_config or {}
        self.inference_engine = InferenceEngine(model_path=config.get("model_path"))
        self._inference_mode = config.get("mode", "realtime")
        self._thresholds = config.get("thresholds", {
            "warning": 0.7,
            "critical": 0.9,
        })

    async def analyze(self, readings: dict[str, SensorReading]) -> dict[str, Any]:
        analysis = {
            "timestamp": int(time.time()),
            "sensor_count": len(readings),
            "inferences": {},
            "alerts": [],
            "confidence": 0.0,
        }

        if not readings:
            analysis["confidence"] = 0.3
            return analysis

        features = []
        sensor_ids = []
        
        for sensor_id, reading in readings.items():
            features.append(reading.value)
            sensor_ids.append(sensor_id)
            
            if reading.quality < self._thresholds["warning"]:
                analysis["alerts"].append({
                    "type": "quality_warning",
                    "sensor_id": sensor_id,
                    "quality": reading.quality,
                })

        if features:
            prediction = self.inference_engine.predict(features)
            analysis["inferences"]["global"] = prediction
            
            for i, sensor_id in enumerate(sensor_ids):
                single_feature = [features[i]] if i < len(features) else [0]
                analysis["inferences"][sensor_id] = self.inference_engine.predict(single_feature)

            max_value = max(features)
            if max_value > self._thresholds["critical"]:
                analysis["alerts"].append({
                    "type": "critical_threshold",
                    "value": max_value,
                })

        analysis["confidence"] = sum(
            readings[sid].quality for sid in readings
        ) / max(len(readings), 1)

        return analysis

    async def decide(self, analysis: dict[str, Any]) -> list[AgentAction]:
        actions = []

        for alert in analysis.get("alerts", []):
            if alert["type"] == "critical_threshold":
                actions.append(AgentAction(
                    action_id=f"critical_{int(time.time())}",
                    action_type="EMERGENCY_STOP",
                    target="all",
                    params={"reason": "critical_threshold_exceeded"},
                    confidence=analysis["confidence"],
                ))

            elif alert["type"] == "quality_warning":
                actions.append(AgentAction(
                    action_id=f"recalibrate_{alert['sensor_id']}",
                    action_type="SENSOR_RECALIBRATE",
                    target=alert["sensor_id"],
                    params={"quality": alert["quality"]},
                    confidence=analysis["confidence"],
                ))

        return actions

    async def execute(self, actions: list[AgentAction]) -> dict[str, Any]:
        results = {}
        
        for action in actions:
            if action.action_type == "EMERGENCY_STOP":
                logger.critical(f"EMERGENCY STOP triggered: {action.params}")
                results[action.action_id] = {"status": "emergency_stopped"}
                
            elif action.action_type == "SENSOR_RECALIBRATE":
                if self._node and self._node.sensor_hub:
                    await self._node.sensor_hub.recalibrate(action.target)
                    results[action.action_id] = {"status": "recalibrated"}
            
            else:
                results[action.action_id] = {"status": "pending"}

        return results

    def set_inference_mode(self, mode: str) -> None:
        valid_modes = ["realtime", "batch", "adaptive"]
        if mode in valid_modes:
            self._inference_mode = mode
            logger.info(f"Inference mode set to: {mode}")

    def set_thresholds(self, thresholds: dict[str, float]) -> None:
        self._thresholds.update(thresholds)
