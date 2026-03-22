"""Expert coordination module for ClubNet admin system"""

import uuid
import time
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque

from .roles import Role, Permission, AdminUser

logger = logging.getLogger(__name__)


class InsightPriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


class HumanInterventionType(str, Enum):
    AUTOMATIC = "automatic"
    MANUAL = "manual"
    ESCALATION = "escalation"


@dataclass
class ExpertInsightSummary:
    insight_id: str
    expert_node_id: str
    expert_domain: str
    summary: str
    priority: InsightPriority
    anomalies_count: int
    requires_intervention: bool
    confidence: float
    timestamp: int
    raw_insight: Optional[Dict[str, Any]] = None


@dataclass
class HumanIntervention:
    intervention_id: str
    insight_id: str
    intervention_type: HumanInterventionType
    priority: InsightPriority
    reason: str
    requested_by: str
    status: str = "pending"
    resolution: Optional[str] = None
    resolved_by: Optional[str] = None
    created_at: int = 0
    resolved_at: Optional[int] = None


@dataclass
class NetworkSummary:
    total_nodes: int
    total_agents: int
    total_experts: int
    total_anomalies: int
    critical_interventions: int
    recent_insights: List[ExpertInsightSummary]
    network_health: str
    timestamp: int


class ExpertCoordinator:
    """
    Coordinates expert insights and human intervention for ClubNet.
    
    This module:
    - Receives insights from expert nodes
    - Generates summaries for administrators
    - Manages human intervention workflows
    - Provides raw data access when needed
    """

    def __init__(self, role_manager):
        self.role_manager = role_manager
        self._pending_insights: deque = deque(maxlen=1000)
        self._insights_cache: Dict[str, ExpertInsightSummary] = {}
        self._interventions: Dict[str, HumanIntervention] = {}
        self._intervention_history: deque = deque(maxlen=500)
        self._expert_nodes: Dict[str, Dict[str, Any]] = {}
        self._intervention_callbacks: List[callable] = []
        logger.info("ExpertCoordinator initialized")

    def register_expert_node(
        self,
        node_id: str,
        domain: str,
        endpoint: str,
        status: str = "active"
    ):
        self._expert_nodes[node_id] = {
            "node_id": node_id,
            "domain": domain,
            "endpoint": endpoint,
            "status": status,
            "last_seen": int(time.time()),
            "total_insights": 0,
            "anomalies_detected": 0,
        }
        logger.info(f"Expert node registered: {node_id} ({domain})")

    def unregister_expert_node(self, node_id: str) -> bool:
        if node_id in self._expert_nodes:
            del self._expert_nodes[node_id]
            logger.info(f"Expert node unregistered: {node_id}")
            return True
        return False

    def get_expert_nodes(self, domain: Optional[str] = None) -> List[Dict[str, Any]]:
        if domain:
            return [e for e in self._expert_nodes.values() if e["domain"] == domain]
        return list(self._expert_nodes.values())

    def process_insight(
        self,
        expert_node_id: str,
        insight_data: Dict[str, Any]
    ) -> ExpertInsightSummary:
        insight_id = insight_data.get("insight_id", str(uuid.uuid4()))
        
        anomalies = insight_data.get("anomalies", [])
        anomaly_count = len(anomalies)
        
        priority = self._determine_priority(insight_data.get("priority", "normal"), anomaly_count)
        requires_intervention = insight_data.get("requires_human_intervention", False)
        
        summary = self._generate_summary(insight_data)
        
        insight_summary = ExpertInsightSummary(
            insight_id=insight_id,
            expert_node_id=expert_node_id,
            expert_domain=self._expert_nodes.get(expert_node_id, {}).get("domain", "unknown"),
            summary=summary,
            priority=InsightPriority(priority) if isinstance(priority, str) else priority,
            anomalies_count=anomaly_count,
            requires_intervention=requires_intervention,
            confidence=insight_data.get("confidence", 0.5),
            timestamp=insight_data.get("timestamp", int(time.time())),
            raw_insight=insight_data
        )
        
        self._pending_insights.append(insight_summary)
        self._insights_cache[insight_id] = insight_summary
        
        if expert_node_id in self._expert_nodes:
            self._expert_nodes[expert_node_id]["total_insights"] += 1
            self._expert_nodes[expert_node_id]["anomalies_detected"] += anomaly_count
            self._expert_nodes[expert_node_id]["last_seen"] = int(time.time())
        
        if requires_intervention or priority == "critical":
            self._trigger_intervention(insight_summary, HumanInterventionType.AUTOMATIC)
        
        self._notify_intervention_callbacks(insight_summary)
        
        return insight_summary

    def _determine_priority(self, base_priority: str, anomaly_count: int) -> InsightPriority:
        if anomaly_count >= 5:
            return InsightPriority.CRITICAL
        if anomaly_count >= 3 or base_priority == "critical":
            return InsightPriority.HIGH
        if anomaly_count >= 1 or base_priority == "high":
            return InsightPriority.NORMAL
        return InsightPriority.LOW

    def _generate_summary(self, insight_data: Dict[str, Any]) -> str:
        findings = insight_data.get("findings", [])
        recommendations = insight_data.get("recommendations", [])
        anomalies = insight_data.get("anomalies", [])
        
        summary_parts = []
        
        if findings:
            summary_parts.append(f"Key findings: {'; '.join(findings[:3])}")
        
        if anomalies:
            critical = [a for a in anomalies if a.get("severity") == "critical"]
            if critical:
                summary_parts.append(f"CRITICAL: {len(critical)} critical anomalies detected")
            warning = [a for a in anomalies if a.get("severity") == "warning"]
            if warning:
                summary_parts.append(f"Warning: {len(warning)} parameters outside range")
        
        if recommendations:
            summary_parts.append(f"Recommendations: {'; '.join(recommendations[:2])}")
        
        if not summary_parts:
            return "All systems operating normally"
        
        return " | ".join(summary_parts)

    def _trigger_intervention(
        self,
        insight: ExpertInsightSummary,
        intervention_type: HumanInterventionType
    ):
        intervention = HumanIntervention(
            intervention_id=str(uuid.uuid4()),
            insight_id=insight.insight_id,
            intervention_type=intervention_type,
            priority=insight.priority,
            reason=insight.summary,
            requested_by="system",
            status="pending",
            created_at=int(time.time())
        )
        
        self._interventions[intervention.intervention_id] = intervention
        self._intervention_history.append(intervention)
        
        logger.warning(
            f"Human intervention triggered: {intervention.intervention_id} "
            f"(priority: {insight.priority.value}, type: {intervention_type.value})"
        )

    def initiate_intervention(
        self,
        insight_id: str,
        reason: str,
        requested_by: AdminUser,
        priority: InsightPriority = InsightPriority.NORMAL
    ) -> HumanIntervention:
        if insight_id not in self._insights_cache:
            raise ValueError(f"Insight not found: {insight_id}")
        
        insight = self._insights_cache[insight_id]
        
        if not requested_by.has_permission(Permission.EXECUTE_COMMANDS):
            raise PermissionError("Insufficient permissions for intervention")
        
        intervention = HumanIntervention(
            intervention_id=str(uuid.uuid4()),
            insight_id=insight_id,
            intervention_type=HumanInterventionType.MANUAL,
            priority=priority,
            reason=reason,
            requested_by=requested_by.username,
            status="pending",
            created_at=int(time.time())
        )
        
        self._interventions[intervention.intervention_id] = intervention
        self._intervention_history.append(intervention)
        
        logger.info(
            f"Manual intervention initiated: {intervention.intervention_id} "
            f"by {requested_by.username}"
        )
        
        return intervention

    def resolve_intervention(
        self,
        intervention_id: str,
        resolution: str,
        resolved_by: AdminUser
    ) -> bool:
        if intervention_id not in self._interventions:
            return False
        
        if not resolved_by.has_permission(Permission.EXECUTE_COMMANDS):
            raise PermissionError("Insufficient permissions to resolve intervention")
        
        intervention = self._interventions[intervention_id]
        intervention.status = "resolved"
        intervention.resolution = resolution
        intervention.resolved_by = resolved_by.username
        intervention.resolved_at = int(time.time())
        
        logger.info(
            f"Intervention resolved: {intervention_id} "
            f"by {resolved_by.username}: {resolution}"
        )
        
        return True

    def get_intervention(self, intervention_id: str) -> Optional[HumanIntervention]:
        return self._interventions.get(intervention_id)

    def get_pending_interventions(
        self,
        priority: Optional[InsightPriority] = None
    ) -> List[HumanIntervention]:
        pending = [
            i for i in self._interventions.values()
            if i.status == "pending"
        ]
        
        if priority:
            pending = [i for i in pending if i.priority == priority]
        
        return sorted(pending, key=lambda x: (
            self._priority_order(x.priority),
            -x.created_at
        ))

    def _priority_order(self, priority: InsightPriority) -> int:
        return {
            InsightPriority.CRITICAL: 0,
            InsightPriority.HIGH: 1,
            InsightPriority.NORMAL: 2,
            InsightPriority.LOW: 3,
        }.get(priority, 4)

    def get_insight(self, insight_id: str) -> Optional[ExpertInsightSummary]:
        return self._insights_cache.get(insight_id)

    def get_recent_insights(
        self,
        limit: int = 50,
        domain: Optional[str] = None,
        priority: Optional[InsightPriority] = None
    ) -> List[ExpertInsightSummary]:
        insights = list(self._insights_cache.values())
        
        if domain:
            insights = [i for i in insights if i.expert_domain == domain]
        if priority:
            insights = [i for i in insights if i.priority == priority]
        
        insights.sort(key=lambda x: x.timestamp, reverse=True)
        return insights[:limit]

    def get_network_summary(self) -> NetworkSummary:
        total_agents = len([e for e in self._expert_nodes.values() if e["domain"] == "agent"])
        total_experts = len(self._expert_nodes) - total_agents
        
        insights = list(self._insights_cache.values())
        recent_24h = [
            i for i in insights
            if i.timestamp > int(time.time()) - 86400
        ]
        
        critical_interventions = len([
            i for i in self.get_pending_interventions(InsightPriority.CRITICAL)
        ])
        
        network_health = self._calculate_network_health(
            len(self._expert_nodes),
            len(recent_24h),
            critical_interventions
        )
        
        return NetworkSummary(
            total_nodes=len(self._expert_nodes) + total_agents,
            total_agents=total_agents,
            total_experts=total_experts,
            total_anomalies=sum(i.anomalies_count for i in recent_24h),
            critical_interventions=critical_interventions,
            recent_insights=recent_24h[:10],
            network_health=network_health,
            timestamp=int(time.time())
        )

    def _calculate_network_health(
        self,
        node_count: int,
        recent_insights: int,
        critical_interventions: int
    ) -> str:
        if critical_interventions > 0:
            return "degraded"
        if node_count == 0:
            return "offline"
        if recent_insights < 5:
            return "low_activity"
        return "healthy"

    def get_admin_summary(
        self,
        include_raw: bool = False
    ) -> Dict[str, Any]:
        summary = self.get_network_summary()
        
        result = {
            "timestamp": summary.timestamp,
            "network_health": summary.network_health,
            "nodes": {
                "total": summary.total_nodes,
                "experts": summary.total_experts,
                "agents": summary.total_agents,
            },
            "insights_summary": {
                "total_anomalies_24h": summary.total_anomalies,
                "critical_interventions": summary.critical_interventions,
            },
            "pending_interventions": {
                "critical": len(self.get_pending_interventions(InsightPriority.CRITICAL)),
                "high": len(self.get_pending_interventions(InsightPriority.HIGH)),
                "normal": len(self.get_pending_interventions(InsightPriority.NORMAL)),
            },
            "recent_insights": [
                {
                    "insight_id": i.insight_id,
                    "domain": i.expert_domain,
                    "summary": i.summary,
                    "priority": i.priority.value,
                    "anomalies": i.anomalies_count,
                    "requires_intervention": i.requires_intervention,
                    "timestamp": i.timestamp,
                }
                for i in summary.recent_insights[:5]
            ],
        }
        
        if include_raw:
            result["raw_data"] = {
                "all_insights": [
                    {
                        **vars(i),
                        "raw_insight": i.raw_insight,
                    }
                    for i in list(self._insights_cache.values())[-100:]
                ],
                "all_interventions": [
                    vars(i) for i in self._intervention_history
                ],
            }
        
        return result

    def register_intervention_callback(self, callback: callable):
        self._intervention_callbacks.append(callback)

    def _notify_intervention_callbacks(self, insight: ExpertInsightSummary):
        for callback in self._intervention_callbacks:
            try:
                callback(insight)
            except Exception as e:
                logger.error(f"Intervention callback error: {e}")

    def get_expert_performance(self, expert_node_id: str) -> Optional[Dict[str, Any]]:
        if expert_node_id not in self._expert_nodes:
            return None
        
        expert = self._expert_nodes[expert_node_id]
        insights = [
            i for i in self._insights_cache.values()
            if i.expert_node_id == expert_node_id
        ]
        
        if not insights:
            return None
        
        avg_confidence = sum(i.confidence for i in insights) / len(insights)
        total_anomalies = sum(i.anomalies_count for i in insights)
        interventions_triggered = sum(1 for i in insights if i.requires_intervention)
        
        return {
            "node_id": expert_node_id,
            "domain": expert["domain"],
            "total_insights": expert["total_insights"],
            "avg_confidence": avg_confidence,
            "total_anomalies": total_anomalies,
            "interventions_triggered": interventions_triggered,
            "last_seen": expert["last_seen"],
            "status": expert["status"],
        }
