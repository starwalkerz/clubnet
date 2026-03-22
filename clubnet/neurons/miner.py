import torch
import logging
import argparse
import bittensor as bt
from typing import List, Dict, Any, Optional

from template.protocol import (
    SensorDataRequest, SensorDataResponse,
    InferenceRequest, InferenceResponse,
    StateQuery, StateResponse
)
from nodes.edge import ClubNode
from sensors.handler import SensorHub
from agents.inference import InferenceEngine


class ClubNetMiner(bt.Miner):
    def __init__(
        self,
        subnet_uid: int,
        wallet: bt.Wallet,
        sensor_config: Optional[Dict[str, Any]] = None,
        inference_config: Optional[Dict[str, Any]] = None
    ):
        super().__init__(wallet=wallet)
        self.subnet_uid = subnet_uid
        self.node = ClubNode(
            node_id=wallet.hotkey_str,
            position=sensor_config.get("position", [0.0, 0.0]) if sensor_config else [0.0, 0.0]
        )
        self.sensor_hub = SensorHub(
            poll_interval=sensor_config.get("poll_interval", 1.0) if sensor_config else 1.0,
            buffer_size=sensor_config.get("buffer_size", 100) if sensor_config else 100
        )
        self.inference_engine = InferenceEngine(
            threshold=inference_config.get("decision_threshold", 0.75) if inference_config else 0.75
        )
        self.axon = bt.Axon(wallet=wallet, port=8091)
        self._setup_axon()
        logging.info(f"ClubNetMiner initialized with UID: {subnet_uid}")

    def _setup_axon(self):
        self.axon.attach(
            forward_fn=self.handle_sensor_request,
            blacklist_fn=self.blacklist_check,
            priority_fn=self.priority_check
        ).attach(
            forward_fn=self.handle_inference_request,
            blacklist_fn=self.blacklist_check,
            priority_fn=self.priority_check
        ).attach(
            forward_fn=self.handle_state_request,
            blacklist_fn=self.blacklist_check,
            priority_fn=self.priority_check
        )

    def blacklist_check(self, synapse: bt.Synapse) -> bool:
        return False

    def priority_check(self, synapse: bt.Synapse) -> float:
        if isinstance(synapse, SensorDataRequest):
            return 1.0
        elif isinstance(synapse, InferenceRequest):
            return 0.8
        return 0.5

    def handle_sensor_request(self, synapse: SensorDataRequest) -> SensorDataResponse:
        readings = []
        for sensor_id in synapse.sensor_ids or []:
            sensor = self.sensor_hub.get_sensor(sensor_id)
            if sensor:
                reading = self.sensor_hub.read_sensor(sensor_id)
                if reading:
                    readings.append({
                        "sensor_id": sensor_id,
                        "value": reading.value,
                        "unit": reading.unit,
                        "timestamp": reading.timestamp,
                        "quality": reading.quality
                    })
        return SensorDataResponse(readings=readings)

    def handle_inference_request(self, synapse: InferenceRequest) -> InferenceResponse:
        results = []
        total_confidence = 0.0
        for data in synapse.sensor_data or []:
            result = self.inference_engine.infer(
                data.get("value", 0),
                data.get("sensor_type", "generic")
            )
            results.append({
                "input": data,
                "prediction": result.prediction,
                "confidence": result.confidence
            })
            total_confidence += result.confidence
        avg_confidence = total_confidence / len(results) if results else 0.0
        return InferenceResponse(results=results, confidence=avg_confidence)

    def handle_state_request(self, synapse: StateQuery) -> StateResponse:
        state = {
            "node_id": self.node.node_id,
            "position": self.node.position,
            "sensors": {},
            "inference_results": {},
            "health": self.node.health.value if hasattr(self.node.health, 'value') else "healthy"
        }
        if synapse.include_sensors:
            for sensor_id in self.sensor_hub.list_sensors():
                reading = self.sensor_hub.read_sensor(sensor_id)
                if reading:
                    state["sensors"][sensor_id] = {
                        "value": reading.value,
                        "unit": reading.unit,
                        "timestamp": reading.timestamp
                    }
        if synapse.include_inference:
            state["inference_results"] = self.inference_engine.get_recent_results()
        return StateResponse(
            node_id=self.node.node_id,
            state=state,
            version="1.0"
        )

    def run(self):
        self.axon.start()
        logging.info(f"ClubNetMiner running on port 8091")
        while True:
            self.sensor_hub.poll_once()
            self.inference_engine.process_buffer(self.sensor_hub.get_buffer())
            torch.cuda.empty_cache() if torch.cuda.is_available() else None


def main():
    parser = argparse.ArgumentParser(description="ClubNet Miner")
    parser.add_argument("--netuid", type=int, default=1, help="Subnet UID")
    parser.add_argument("--subtensor.chain_endpoint", type=str, default=None, help="Chain endpoint")
    parser.add_argument("--wallet.name", type=str, default="default", help="Wallet name")
    parser.add_argument("--wallet.hotkey", type=str, default="default", help="Hotkey name")
    parser.add_argument("--port", type=int, default=8091, help="Axon port")
    args = bt.subtensor.add_args(parser).parse_args()
    
    wallet = bt.Wallet(args)
    subtensor = bt.Subtensor(args)
    
    if not subtensor.is_registered(wallet=wallet, netuid=args.netuid):
        logging.error(f"Not registered on subnet {args.netuid}")
        return
    
    miner = ClubNetMiner(
        subnet_uid=args.netuid,
        wallet=wallet
    )
    miner.run()


if __name__ == "__main__":
    main()
