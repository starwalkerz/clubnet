import torch
import logging
import time
import argparse
import bittensor as bt
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass

from template.protocol import (
    SensorDataRequest, SensorDataResponse,
    InferenceRequest, InferenceResponse,
    StateQuery, StateResponse
)


@dataclass
class MinerScore:
    uid: int
    hotkey: str
    last_response_time: float
    response_quality: float
    data_accuracy: float
    availability: float
    total_score: float = 0.0


class ClubNetValidator(bt.Validator):
    def __init__(self, subnet_uid: int, wallet: bt.Wallet):
        super().__init__(wallet=wallet)
        self.subnet_uid = subnet_uid
        self.mettagraph = bt.Metagraph(netuid=subnet_uid)
        self.miner_scores: Dict[int, MinerScore] = {}
        self.dendrite = bt.Dendrite(wallet=wallet)
        self.scores = torch.zeros(self.mettagraph.n)
        logging.info(f"ClubNetValidator initialized for subnet {subnet_uid}")

    def query_miners(self, uids: List[int]) -> Dict[int, Any]:
        responses = {}
        queries = [
            StateQuery(state_type="full", include_sensors=True, include_inference=True)
            for _ in uids
        ]
        results = self.dendrite.query(
            self.mettagraph.axons[uids],
            queries
        )
        for i, uid in enumerate(uids):
            try:
                if results[i] and hasattr(results[i], 'deserialize'):
                    responses[uid] = results[i].deserialize()
                else:
                    responses[uid] = results[i]
            except Exception as e:
                logging.error(f"Failed to query miner {uid}: {e}")
                responses[uid] = None
        return responses

    def query_sensor_data(self, uids: List[int], sensor_ids: List[str]) -> Dict[int, Any]:
        responses = {}
        queries = [SensorDataRequest(sensor_ids=sensor_ids) for _ in uids]
        results = self.dendrite.query(
            self.mettagraph.axons[uids],
            queries
        )
        for i, uid in enumerate(uids):
            try:
                if results[i] and hasattr(results[i], 'deserialize'):
                    responses[uid] = results[i].deserialize()
                else:
                    responses[uid] = results[i]
            except Exception as e:
                logging.error(f"Failed to query sensor data from miner {uid}: {e}")
                responses[uid] = None
        return responses

    def validate_miner(self, uid: int, state: Dict[str, Any]) -> float:
        score = 0.0
        if not state:
            return score
        if "node_id" in state:
            score += 0.2
        if "sensors" in state and len(state["sensors"]) > 0:
            score += 0.3
        if "health" in state:
            score += 0.2
        if "inference_results" in state:
            score += 0.2
        if "position" in state:
            score += 0.1
        return min(score, 1.0)

    def update_scores(self, responses: Dict[int, Any]):
        for uid, response in responses.items():
            if uid >= len(self.scores):
                continue
            validation_score = self.validate_miner(uid, response)
            self.scores[uid] = (self.scores[uid] * 0.9) + (validation_score * 0.1)

    def run(self):
        logging.info("ClubNetValidator running...")
        while True:
            try:
                self.mettagraph.sync()
                active_uids = [
                    i for i in range(len(self.mettagraph.S))
                    if self.mettagraph.S[i] > 0
                ]
                if len(active_uids) > 0:
                    responses = self.query_miners(active_uids[:10])
                    self.update_scores(responses)
                    bt.subtensor(self.subnet_uid).set_weights(
                        netuid=self.subnet_uid,
                        wallet=self.wallet,
                        weights=self.scores / (self.scores.sum() + 1e-8),
                        uids=torch.arange(len(self.scores))
                    )
                time.sleep(5)
            except Exception as e:
                logging.error(f"Validator loop error: {e}")
                time.sleep(1)

    def get_network_stats(self) -> Dict[str, Any]:
        self.mettagraph.sync()
        return {
            "total_miners": len(self.mettagraph.S),
            "active_miners": int((self.mettagraph.S > 0).sum().item()),
            "total_stake": float(self.mettagraph.S.sum().item()),
            "avg_trust": float(self.mettagraph.T[self.mettagraph.T > 0].mean().item()) if (self.mettagraph.T > 0).any() else 0.0,
            "scores": {
                int(uid): float(self.scores[uid])
                for uid in range(len(self.scores))
            }
        }


def main():
    parser = argparse.ArgumentParser(description="ClubNet Validator")
    parser.add_argument("--netuid", type=int, default=1, help="Subnet UID")
    parser.add_argument("--subtensor.chain_endpoint", type=str, default=None)
    parser.add_argument("--wallet.name", type=str, default="default")
    parser.add_argument("--wallet.hotkey", type=str, default="default")
    parser.add_argument("--no_prompt", action="store_true")
    args = bt.subtensor.add_args(parser).parse_args()
    
    wallet = bt.Wallet(args)
    subtensor = bt.Subtensor(args)
    
    if not subtensor.is_registered(wallet=wallet, netuid=args.netuid):
        logging.error(f"Not registered on subnet {args.netuid}")
        return
    
    validator = ClubNetValidator(
        subnet_uid=args.netuid,
        wallet=wallet
    )
    validator.run()


if __name__ == "__main__":
    main()
