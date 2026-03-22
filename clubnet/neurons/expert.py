import torch
import logging
import argparse
import time
import bittensor as bt
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

from agents.expert import DomainExpertAgent, ExpertiseDomain, ConsultationRequest, ExpertInsight
from template.protocol import ClubNetSynapse


@dataclass
class ConsultationRequestSynapse(bt.Synapse):
    request_id: str = ""
    requesting_node_id: str = ""
    domain: str = "general"
    data_payload: bytes = b""
    logs: bytes = b""
    inference_results: bytes = b""
    context: bytes = b""
    priority: str = "normal"

    def deserialize(self) -> dict:
        import json
        return {
            "request_id": self.request_id,
            "requesting_node_id": self.requesting_node_id,
            "domain": self.domain,
            "data_payload": json.loads(self.data_payload.decode()) if self.data_payload else {},
            "logs": json.loads(self.logs.decode()) if self.logs else [],
            "inference_results": json.loads(self.inference_results.decode()) if self.inference_results else [],
            "context": json.loads(self.context.decode()) if self.context else {},
            "priority": self.priority,
        }


@dataclass
class ConsultationResponseSynapse(bt.Synapse):
    insight_id: str = ""
    expert_node_id: str = ""
    analysis_type: str = ""
    confidence: float = 0.0
    findings: bytes = b""
    recommendations: bytes = b""
    anomalies: bytes = b""
    raw_data_summary: bytes = b""
    requires_human_intervention: bool = False
    priority: str = "normal"
    reward_amount: float = 0.0

    def deserialize(self) -> dict:
        import json
        return {
            "insight_id": self.insight_id,
            "expert_node_id": self.expert_node_id,
            "analysis_type": self.analysis_type,
            "confidence": self.confidence,
            "findings": json.loads(self.findings.decode()) if self.findings else [],
            "recommendations": json.loads(self.recommendations.decode()) if self.recommendations else [],
            "anomalies": json.loads(self.anomalies.decode()) if self.anomalies else [],
            "raw_data_summary": json.loads(self.raw_data_summary.decode()) if self.raw_data_summary else {},
            "requires_human_intervention": self.requires_human_intervention,
            "priority": self.priority,
            "reward_amount": self.reward_amount,
        }


@dataclass
class ExpertStatusSynapse(bt.Synapse):
    node_id: str = ""
    domain: str = ""
    running: bool = False
    total_consultations: int = 0
    successful_analyses: int = 0
    avg_response_time: float = 0.0
    knowledge_base_version: str = ""

    def deserialize(self) -> dict:
        return {
            "node_id": self.node_id,
            "domain": self.domain,
            "running": self.running,
            "total_consultations": self.total_consultations,
            "successful_analyses": self.successful_analyses,
            "avg_response_time": self.avg_response_time,
            "knowledge_base_version": self.knowledge_base_version,
        }


class ClubNetExpert(bt.Miner):
    """
    ClubNet Expert Node - Domain-specific AI expert for the ClubNet subnet.
    
    Expert nodes provide specialized analysis for agent nodes by:
    1. Receiving consultation requests with sensor data, logs, and inference results
    2. Analyzing the data using domain-specific knowledge
    3. Generating insights, recommendations, and anomaly alerts
    4. Triggering human intervention when necessary
    5. Earning XNET token rewards for their services
    """

    def __init__(
        self,
        subnet_uid: int,
        wallet: bt.Wallet,
        domain: ExpertiseDomain = ExpertiseDomain.GENERAL,
        model_path: Optional[str] = None,
        reward_config: Optional[Dict[str, float]] = None
    ):
        super().__init__(wallet=wallet)
        self.subnet_uid = subnet_uid
        self.wallet = wallet
        self.domain = domain
        self.model_path = model_path
        
        self.reward_config = reward_config or {
            "base_reward": 1.0,
            "anomaly_detection_bonus": 0.5,
            "intervention_trigger_bonus": 1.0,
            "response_time_bonus": 0.3,
            "confidence_bonus": 0.5,
        }
        
        self.expert_agent = DomainExpertAgent(
            node_id=wallet.hotkey_str,
            domain=domain,
            model_loader=self._load_model if model_path else None
        )
        
        self.axon = bt.Axon(wallet=wallet, port=8092)
        self._setup_axon()
        
        self.consultations_this_epoch = 0
        self.total_rewards_earned = 0.0
        self.last_reward_sync = 0
        
        logging.info(f"ClubNetExpert initialized: UID={subnet_uid}, Domain={domain.value}")

    def _load_model(self, domain: ExpertiseDomain):
        if not self.model_path:
            return None
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("expert_model", self.model_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return getattr(module, 'ExpertModel', None)
        except Exception as e:
            logging.error(f"Failed to load model from {self.model_path}: {e}")
            return None

    def _setup_axon(self):
        self.axon.attach(
            forward_fn=self.handle_consultation,
            blacklist_fn=self.blacklist_check,
            priority_fn=self.consultation_priority
        ).attach(
            forward_fn=self.handle_status_request,
            blacklist_fn=self.blacklist_check,
            priority_fn=self.status_priority
        ).attach(
            forward_fn=self.handle_expert_query,
            blacklist_fn=self.blacklist_check,
            priority_fn=self.expert_query_priority
        )

    def blacklist_check(self, synapse: bt.Synapse) -> bool:
        return False

    def consultation_priority(self, synapse: ConsultationRequestSynapse) -> float:
        priority_map = {"critical": 2.0, "high": 1.5, "normal": 1.0, "low": 0.5}
        return priority_map.get(synapse.priority, 1.0)

    def status_priority(self, synapse: bt.Synapse) -> float:
        return 0.3

    def expert_query_priority(self, synapse: bt.Synapse) -> float:
        return 0.5

    def handle_consultation(self, synapse: ConsultationRequestSynapse) -> ConsultationResponseSynapse:
        start_time = time.time()
        
        try:
            request = ConsultationRequest(
                request_id=synapse.request_id,
                requesting_node_id=synapse.requesting_node_id,
                domain=ExpertiseDomain(synapse.domain) if synapse.domain in [d.value for d in ExpertiseDomain] else ExpertiseDomain.GENERAL,
                data_payload=synapse.deserialize()["data_payload"],
                logs=synapse.deserialize()["logs"],
                inference_results=synapse.deserialize()["inference_results"],
                context=synapse.deserialize()["context"],
                priority=synapse.priority,
                timestamp=int(time.time())
            )
            
            insight = self.expert_agent.process_consultation(request)
            
            reward = self._calculate_reward(insight, time.time() - start_time)
            
            self.consultations_this_epoch += 1
            self.total_rewards_earned += reward
            
            response = ConsultationResponseSynapse(
                insight_id=insight.insight_id,
                expert_node_id=insight.expert_node_id,
                analysis_type=insight.analysis_type,
                confidence=insight.confidence,
                findings=self._serialize_list(insight.findings),
                recommendations=self._serialize_list(insight.recommendations),
                anomalies=self._serialize_list(insight.anomalies),
                raw_data_summary=self._serialize_dict(insight.raw_data_summary),
                requires_human_intervention=insight.requires_human_intervention,
                priority=insight.priority,
                reward_amount=reward
            )
            
            return response
            
        except Exception as e:
            logging.error(f"Consultation handling failed: {e}")
            return ConsultationResponseSynapse(
                insight_id=f"error_{int(time.time())}",
                expert_node_id=self.wallet.hotkey_str,
                analysis_type="error",
                findings=self._serialize_list([f"Error: {str(e)}"])
            )

    def handle_status_request(self, synapse: ExpertStatusSynapse) -> ExpertStatusSynapse:
        status = self.expert_agent.get_expert_status()
        return ExpertStatusSynapse(
            node_id=status["node_id"],
            domain=status["domain"],
            running=status["running"],
            total_consultations=status["total_consultations"],
            successful_analyses=status["successful_analyses"],
            avg_response_time=status["avg_response_time"],
            knowledge_base_version=status["knowledge_base_version"]
        )

    def handle_expert_query(self, synapse: ClubNetSynapse) -> dict:
        return {
            "node_id": self.wallet.hotkey_str,
            "domain": self.domain.value,
            "type": "expert_node",
            "available": self.expert_agent.is_running()
        }

    def _calculate_reward(self, insight: ExpertInsight, response_time: float) -> float:
        reward = self.reward_config["base_reward"]
        
        if insight.anomalies:
            anomaly_count = len(insight.anomalies)
            reward += self.reward_config["anomaly_detection_bonus"] * min(anomaly_count, 5)
        
        if insight.requires_human_intervention:
            reward += self.reward_config["intervention_trigger_bonus"]
        
        if response_time < 1.0:
            reward += self.reward_config["response_time_bonus"]
        elif response_time > 10.0:
            reward *= 0.5
        
        if insight.confidence > 0.8:
            reward += self.reward_config["confidence_bonus"] * (insight.confidence - 0.8)
        
        return reward

    def _serialize_list(self, items: List[Any]) -> bytes:
        import json
        return json.dumps(items).encode()

    def _serialize_dict(self, data: Dict[str, Any]) -> bytes:
        import json
        return json.dumps(data).encode()

    def sync_rewards(self):
        try:
            current_time = int(time.time())
            if current_time - self.last_reward_sync > 300:
                self.last_reward_sync = current_time
                logging.info(f"Total rewards earned: {self.total_rewards_earned:.4f} XNET")
        except Exception as e:
            logging.error(f"Reward sync failed: {e}")

    def get_expert_info(self) -> Dict[str, Any]:
        return {
            "subnet_uid": self.subnet_uid,
            "node_id": self.wallet.hotkey_str,
            "domain": self.domain.value,
            "consultations_this_epoch": self.consultations_this_epoch,
            "total_rewards": self.total_rewards_earned,
            "running": self.expert_agent.is_running(),
            "status": self.expert_agent.get_expert_status()
        }

    def run(self):
        self.axon.start()
        logging.info(f"ClubNetExpert running on port 8092, domain: {self.domain.value}")
        
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(self.expert_agent.start())
        
        while True:
            try:
                self.sync_rewards()
                time.sleep(5)
            except KeyboardInterrupt:
                break
            except Exception as e:
                logging.error(f"Expert node error: {e}")
                time.sleep(1)


def main():
    parser = argparse.ArgumentParser(description="ClubNet Expert Node")
    parser.add_argument("--netuid", type=int, default=1, help="Subnet UID")
    parser.add_argument("--domain", type=str, default="general", 
                       choices=[d.value for d in ExpertiseDomain],
                       help="Expertise domain")
    parser.add_argument("--model-path", type=str, default=None, help="Path to domain model")
    parser.add_argument("--subtensor.chain_endpoint", type=str, default=None)
    parser.add_argument("--wallet.name", type=str, default="default")
    parser.add_argument("--wallet.hotkey", type=str, default="default")
    parser.add_argument("--port", type=int, default=8092)
    
    args = bt.subtensor.add_args(parser).parse_args()
    
    wallet = bt.Wallet(args)
    subtensor = bt.Subtensor(args)
    
    if not subtensor.is_registered(wallet=wallet, netuid=args.netuid):
        logging.error(f"Not registered on subnet {args.netuid}")
        return
    
    domain = ExpertiseDomain(args.domain)
    
    expert = ClubNetExpert(
        subnet_uid=args.netuid,
        wallet=wallet,
        domain=domain,
        model_path=args.model_path
    )
    expert.run()


if __name__ == "__main__":
    main()
