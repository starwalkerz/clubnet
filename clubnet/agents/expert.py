import time
import logging
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
from collections import deque

logger = logging.getLogger(__name__)


class ExpertiseDomain(str, Enum):
    MEDICAL = "medical"
    INDUSTRIAL = "industrial"
    AGRICULTURAL = "agricultural"
    ENVIRONMENTAL = "environmental"
    ENERGY = "energy"
    SECURITY = "security"
    MANUFACTURING = "manufacturing"
    LOGISTICS = "logistics"
    GENERAL = "general"


@dataclass
class ExpertInsight:
    insight_id: str
    expert_node_id: str
    domain: ExpertiseDomain
    analysis_type: str
    confidence: float
    findings: List[str]
    recommendations: List[str]
    anomalies: List[Dict[str, Any]]
    raw_data_summary: Dict[str, Any]
    timestamp: int
    requires_human_intervention: bool = False
    priority: str = "normal"


@dataclass
class ConsultationRequest:
    request_id: str
    requesting_node_id: str
    domain: ExpertiseDomain
    data_payload: Dict[str, Any]
    logs: List[Dict[str, Any]]
    inference_results: List[Dict[str, Any]]
    context: Dict[str, Any] = field(default_factory=dict)
    timestamp: int = 0
    priority: str = "normal"


@dataclass
class ExpertNodeState:
    node_id: str
    domain: ExpertiseDomain
    knowledge_base_version: str
    total_consultations: int = 0
    successful_analyses: int = 0
    avg_response_time: float = 0.0
    anomaly_alerts: int = 0
    human_interventions_triggered: int = 0
    last_active: int = 0


class DomainExpertAgent:
    """
    Domain Expert Agent - Provides specialized analysis for agent nodes.
    
    Expert nodes receive data from regular agent nodes, analyze it using
    domain-specific knowledge, and provide insights and recommendations.
    """

    def __init__(
        self,
        node_id: str,
        domain: ExpertiseDomain,
        knowledge_base: Optional[Dict[str, Any]] = None,
        model_loader: Optional[Callable] = None
    ):
        self.node_id = node_id
        self.domain = domain
        self.knowledge_base = knowledge_base or self._default_knowledge_base()
        self.model_loader = model_loader
        self.model = None
        self.state = ExpertNodeState(
            node_id=node_id,
            domain=domain,
            knowledge_base_version="1.0"
        )
        self._consultation_history: deque = deque(maxlen=1000)
        self._anomaly_patterns = self._initialize_anomaly_patterns()
        self._insights_cache: Dict[str, ExpertInsight] = {}
        self._running = False
        logger.info(f"DomainExpertAgent initialized: {node_id} ({domain.value})")

    def _default_knowledge_base(self) -> Dict[str, Any]:
        kb = {
            "thresholds": self._get_domain_thresholds(),
            "patterns": {},
            "rules": self._get_domain_rules(),
            "anomaly_schemas": self._get_anomaly_schemas(),
        }
        return kb

    def _get_domain_thresholds(self) -> Dict[str, Dict[str, float]]:
        thresholds = {
            ExpertiseDomain.MEDICAL: {
                "heart_rate_critical": 150.0,
                "heart_rate_low": 40.0,
                "temperature_critical": 39.5,
                "blood_pressure_systolic_high": 180.0,
                "oxygen_saturation_low": 90.0,
            },
            ExpertiseDomain.INDUSTRIAL: {
                "temperature_high": 85.0,
                "vibration_critical": 10.0,
                "pressure_high": 150.0,
                "efficiency_low": 0.70,
            },
            ExpertiseDomain.AGRICULTURAL: {
                "soil_moisture_low": 20.0,
                "soil_moisture_high": 80.0,
                "temperature_high": 35.0,
                "temperature_low": 5.0,
                "humidity_high": 90.0,
            },
            ExpertiseDomain.ENVIRONMENTAL: {
                "air_quality_low": 50.0,
                "noise_critical": 85.0,
                "uv_critical": 11.0,
                "pm25_critical": 150.0,
            },
            ExpertiseDomain.ENERGY: {
                "voltage_high": 250.0,
                "voltage_low": 210.0,
                "current_high": 45.0,
                "power_factor_low": 0.85,
            },
            ExpertiseDomain.SECURITY: {
                "access_denied_rate": 0.1,
                "intrusion_attempts": 5,
                "unauthorized_devices": 1,
            },
            ExpertiseDomain.GENERAL: {
                "cpu_high": 90.0,
                "memory_high": 85.0,
                "error_rate_high": 0.05,
            },
        }
        return thresholds.get(self.domain, thresholds[ExpertiseDomain.GENERAL])

    def _get_domain_rules(self) -> List[Dict[str, Any]]:
        rules = {
            ExpertiseDomain.MEDICAL: [
                {"type": "heart_rate", "condition": "above", "threshold": 150, "severity": "critical"},
                {"type": "oxygen", "condition": "below", "threshold": 90, "severity": "critical"},
            ],
            ExpertiseDomain.INDUSTRIAL: [
                {"type": "temperature", "condition": "above", "threshold": 85, "severity": "warning"},
                {"type": "vibration", "condition": "above", "threshold": 10, "severity": "critical"},
            ],
            ExpertiseDomain.GENERAL: [
                {"type": "error_rate", "condition": "above", "threshold": 0.05, "severity": "warning"},
            ],
        }
        return rules.get(self.domain, rules[ExpertiseDomain.GENERAL])

    def _get_anomaly_schemas(self) -> Dict[str, Any]:
        return {
            "type": "anomaly",
            "fields": ["sensor_id", "value", "expected_range", "deviation", "severity"],
            "required": ["sensor_id", "value", "severity"],
        }

    def _initialize_anomaly_patterns(self) -> Dict[str, Any]:
        return {
            "sudden_spike": {"threshold_multiplier": 3.0, "time_window": 60},
            "gradual_drift": {"threshold_multiplier": 1.5, "time_window": 3600},
            "pattern_break": {"consecutive_deviations": 5},
        }

    async def start(self):
        self._running = True
        if self.model_loader:
            self.model = self.model_loader(self.domain)
        logger.info(f"Expert agent started: {self.node_id}")

    async def stop(self):
        self._running = False
        logger.info(f"Expert agent stopped: {self.node_id}")

    def is_running(self) -> bool:
        return self._running

    async def process_consultation(self, request: ConsultationRequest) -> ExpertInsight:
        start_time = time.time()
        self.state.total_consultations += 1

        try:
            analysis_result = await self._analyze_data(
                request.data_payload,
                request.logs,
                request.inference_results
            )
            
            anomalies = self._detect_anomalies(
                request.data_payload,
                request.logs,
                request.inference_results
            )
            
            recommendations = self._generate_recommendations(
                analysis_result,
                anomalies,
                request.context
            )
            
            requires_intervention = self._check_intervention_required(anomalies)
            
            insight = ExpertInsight(
                insight_id=f"{self.node_id}_{request.request_id}_{int(time.time())}",
                expert_node_id=self.node_id,
                domain=self.domain,
                analysis_type=analysis_result.get("type", "general"),
                confidence=analysis_result.get("confidence", 0.5),
                findings=analysis_result.get("findings", []),
                recommendations=recommendations,
                anomalies=anomalies,
                raw_data_summary=self._summarize_raw_data(request),
                timestamp=int(time.time()),
                requires_human_intervention=requires_intervention,
                priority=self._determine_priority(anomalies)
            )
            
            self._consultation_history.append({
                "request": request,
                "insight": insight,
                "processing_time": time.time() - start_time
            })
            
            if requires_intervention:
                self.state.human_interventions_triggered += 1
            if anomalies:
                self.state.anomaly_alerts += 1
            self.state.successful_analyses += 1
            self.state.last_active = int(time.time())
            
            response_time = time.time() - start_time
            self.state.avg_response_time = (
                (self.state.avg_response_time * (self.state.total_consultations - 1) + response_time)
                / self.state.total_consultations
            )
            
            self._insights_cache[insight.insight_id] = insight
            
            return insight
            
        except Exception as e:
            logger.error(f"Consultation processing failed: {e}")
            raise

    async def _analyze_data(
        self,
        data: Dict[str, Any],
        logs: List[Dict[str, Any]],
        inference_results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        findings = []
        confidence = 0.0
        
        sensor_analysis = self._analyze_sensors(data)
        findings.extend(sensor_analysis["findings"])
        confidence += sensor_analysis["confidence"] * 0.4
        
        log_analysis = self._analyze_logs(logs)
        findings.extend(log_analysis["findings"])
        confidence += log_analysis["confidence"] * 0.3
        
        inference_analysis = self._analyze_inference(inference_results)
        findings.extend(inference_analysis["findings"])
        confidence += inference_analysis["confidence"] * 0.3
        
        if self.model:
            model_insights = await self._run_model_inference(data, logs, inference_results)
            findings.extend(model_insights.get("findings", []))
            confidence = (confidence + model_insights.get("confidence", 0.5)) / 2
        
        return {
            "type": f"{self.domain.value}_analysis",
            "findings": findings,
            "confidence": min(confidence, 1.0)
        }

    def _analyze_sensors(self, data: Dict[str, Any]) -> Dict[str, Any]:
        findings = []
        confidence = 0.8
        
        thresholds = self.knowledge_base.get("thresholds", {})
        
        for sensor_id, reading in data.items():
            value = reading.get("value", 0) if isinstance(reading, dict) else reading
            
            for threshold_name, threshold_value in thresholds.items():
                if threshold_name in sensor_id.lower() or self._matches_threshold_type(sensor_id, threshold_name):
                    if value > threshold_value:
                        findings.append(f"High {sensor_id}: {value} exceeds threshold {threshold_value}")
                        confidence -= 0.1
        
        return {"findings": findings, "confidence": max(confidence, 0.3)}

    def _analyze_logs(self, logs: List[Dict[str, Any]]) -> Dict[str, Any]:
        findings = []
        confidence = 0.7
        
        error_count = 0
        warning_count = 0
        
        for log in logs:
            level = log.get("level", "").upper()
            if level == "ERROR":
                error_count += 1
                findings.append(f"Error detected: {log.get('message', 'Unknown error')}")
            elif level == "WARNING":
                warning_count += 1
        
        if error_count > 5:
            findings.append(f"High error rate: {error_count} errors in recent logs")
            confidence -= 0.2
        
        return {"findings": findings, "confidence": max(confidence, 0.3)}

    def _analyze_inference(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        findings = []
        confidence = 0.75
        
        for result in results:
            pred = result.get("prediction", {})
            conf = result.get("confidence", 0.5)
            
            if conf < 0.6:
                findings.append(f"Low confidence inference: {conf}")
                confidence -= 0.1
        
        return {"findings": findings, "confidence": max(confidence, 0.3)}

    async def _run_model_inference(
        self,
        data: Dict[str, Any],
        logs: List[Dict[str, Any]],
        inference_results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        if not self.model:
            return {"findings": [], "confidence": 0.5}
        
        try:
            combined_input = {
                "sensors": data,
                "logs": logs,
                "inference": inference_results
            }
            
            if hasattr(self.model, 'predict'):
                prediction = self.model.predict(combined_input)
                return prediction
            elif hasattr(self.model, '__call__'):
                return await self.model(combined_input)
            
        except Exception as e:
            logger.error(f"Model inference failed: {e}")
        
        return {"findings": [], "confidence": 0.5}

    def _detect_anomalies(
        self,
        data: Dict[str, Any],
        logs: List[Dict[str, Any]],
        inference_results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        anomalies = []
        thresholds = self.knowledge_base.get("thresholds", {})
        
        for sensor_id, reading in data.items():
            value = reading.get("value", 0) if isinstance(reading, dict) else reading
            
            for threshold_name, threshold_value in thresholds.items():
                if self._matches_threshold_type(sensor_id, threshold_name):
                    deviation = (value - threshold_value) / threshold_value if threshold_value != 0 else 0
                    
                    if abs(deviation) > 0.5:
                        severity = "critical" if abs(deviation) > 1.0 else "warning"
                        anomalies.append({
                            "sensor_id": sensor_id,
                            "value": value,
                            "expected_range": f"0-{threshold_value}",
                            "deviation": deviation,
                            "severity": severity,
                            "timestamp": reading.get("timestamp", int(time.time())) if isinstance(reading, dict) else int(time.time())
                        })
        
        return anomalies

    def _matches_threshold_type(self, sensor_id: str, threshold_name: str) -> bool:
        sensor_lower = sensor_id.lower()
        threshold_type = threshold_name.split("_")[0]
        return threshold_type in sensor_lower

    def _generate_recommendations(
        self,
        analysis: Dict[str, Any],
        anomalies: List[Dict[str, Any]],
        context: Dict[str, Any]
    ) -> List[str]:
        recommendations = []
        
        if not anomalies:
            recommendations.append("All parameters within normal range")
            return recommendations
        
        critical_count = sum(1 for a in anomalies if a.get("severity") == "critical")
        warning_count = sum(1 for a in anomalies if a.get("severity") == "warning")
        
        if critical_count > 0:
            recommendations.append(f"URGENT: {critical_count} critical anomalies detected - immediate attention required")
        
        if warning_count > 0:
            recommendations.append(f"Warning: {warning_count} parameters outside optimal range")
        
        for anomaly in anomalies[:3]:
            sensor = anomaly.get("sensor_id", "unknown")
            recommendations.append(f"Investigate {sensor} - value {anomaly.get('value')} outside expected range")
        
        recommendations.append("Consider running diagnostic tests on affected systems")
        
        return recommendations[:5]

    def _check_intervention_required(self, anomalies: List[Dict[str, Any]]) -> bool:
        critical_count = sum(1 for a in anomalies if a.get("severity") == "critical")
        
        if critical_count >= 2:
            return True
        
        for anomaly in anomalies:
            if anomaly.get("severity") == "critical":
                deviation = abs(anomaly.get("deviation", 0))
                if deviation > 2.0:
                    return True
        
        return False

    def _determine_priority(self, anomalies: List[Dict[str, Any]]) -> str:
        if not anomalies:
            return "low"
        
        critical_count = sum(1 for a in anomalies if a.get("severity") == "critical")
        
        if critical_count >= 3:
            return "critical"
        elif critical_count >= 1:
            return "high"
        elif any(a.get("severity") == "warning" for a in anomalies):
            return "normal"
        
        return "low"

    def _summarize_raw_data(self, request: ConsultationRequest) -> Dict[str, Any]:
        return {
            "data_points": len(request.data_payload),
            "log_entries": len(request.logs),
            "inference_results": len(request.inference_results),
            "domain": self.domain.value,
            "context_keys": list(request.context.keys()) if request.context else [],
        }

    def get_expert_status(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "domain": self.domain.value,
            "running": self._running,
            "total_consultations": self.state.total_consultations,
            "successful_analyses": self.state.successful_analyses,
            "anomaly_alerts": self.state.anomaly_alerts,
            "human_interventions_triggered": self.state.human_interventions_triggered,
            "avg_response_time": self.state.avg_response_time,
            "knowledge_base_version": self.state.knowledge_base_version,
            "last_active": self.state.last_active,
        }

    def get_insight(self, insight_id: str) -> Optional[ExpertInsight]:
        return self._insights_cache.get(insight_id)

    def get_recent_insights(self, limit: int = 10) -> List[ExpertInsight]:
        return list(self._insights_cache.values())[-limit:]

    def get_domain(self) -> ExpertiseDomain:
        return self.domain

    def update_knowledge_base(self, updates: Dict[str, Any]):
        if "thresholds" in updates:
            self.knowledge_base["thresholds"].update(updates["thresholds"])
        if "rules" in updates:
            self.knowledge_base["rules"].extend(updates["rules"])
        logger.info(f"Knowledge base updated: {self.node_id}")
