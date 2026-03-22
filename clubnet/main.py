"""Main entry point for ClubNet Edge Node"""

import asyncio
import argparse
import logging
import signal
import sys
from pathlib import Path

from config import load_config, ClubNetConfig
from nodes.edge import EdgeNode
from agents.inference import InferenceAgent
from agents.governance import GovernanceAgent
from sensors.types import SensorType
from logging.logger import ClubNetLogger
from logging.transmission import LogTransmitter, AdminTransmissionService
from protocol.messages import MessageType

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class ClubNetNode:
    def __init__(self, config: ClubNetConfig):
        self.config = config
        self.node: Optional[EdgeNode] = None
        self.logger: Optional[ClubNetLogger] = None
        self.transmitter: Optional[LogTransmitter] = None
        self.admin_transmission: Optional[AdminTransmissionService] = None
        self._running = False

    async def initialize(self) -> None:
        self.node = EdgeNode(
            node_id=self.config.node_id,
            position=self.config.position,
            gossip_config={
                "fanout": self.config.gossip.fanout,
                "interval": self.config.gossip.interval,
                "staleness": self.config.gossip.staleness,
            },
        )

        self.logger = ClubNetLogger(
            node_id=self.node.node_id,
            max_entries=1000,
            log_level=self.config.logging.level,
        )

        self.admin_transmission = AdminTransmissionService(node_id=self.node.node_id)

        self.transmitter = LogTransmitter(
            logger=self.logger,
            node_id=self.node.node_id,
            batch_size=self.config.logging.batch_size,
            transmit_interval=self.config.logging.transmit_interval,
        )

        if self.config.logging.transmit_to_admin:
            self.transmitter.set_transmit_callback(
                self.admin_transmission.transmit_log_batch
            )

        self.logger.register_handler(self.transmitter.enqueue)

        await self.node.initialize()
        self.node.register_command_handler(
            "EMERGENCY_STOP",
            self._handle_emergency_stop
        )
        self.node.register_command_handler(
            "SET_THRESHOLD",
            self._handle_set_threshold
        )
        self.node.register_command_handler(
            "UPDATE_CONFIG",
            self._handle_update_config
        )

        agent = InferenceAgent(
            agent_id=f"{self.node.node_id}_agent",
            decision_threshold=self.config.agents.decision_threshold,
            inference_config={
                "mode": "realtime",
                "thresholds": {"warning": 0.7, "critical": 0.9},
            },
        )
        self.node.set_agent(agent)

        await self._setup_default_sensors()

        logger.info(f"ClubNet Node {self.node.node_id} initialized")

    async def _setup_default_sensors(self) -> None:
        if not self.node.sensor_hub:
            return

        await self.node.sensor_hub.add_sensor(
            "temp_01",
            SensorType.TEMPERATURE,
            "Temperature Sensor 1"
        )
        await self.node.sensor_hub.add_sensor(
            "humid_01",
            SensorType.HUMIDITY,
            "Humidity Sensor 1"
        )
        await self.node.sensor_hub.add_sensor(
            "motion_01",
            SensorType.MOTION,
            "Motion Sensor 1"
        )
        await self.node.sensor_hub.add_sensor(
            "light_01",
            SensorType.LIGHT,
            "Light Sensor 1"
        )

        self.logger.info(f"Setup {len(self.node.sensor_hub._sensors)} default sensors")

    async def _handle_emergency_stop(self, params: dict) -> dict:
        self.logger.critical("EMERGENCY_STOP received", params)
        return {"status": "stopped", "reason": params.get("reason", "admin_command")}

    async def _handle_set_threshold(self, params: dict) -> dict:
        self.logger.info(f"Threshold update: {params}")
        return {"status": "updated", "params": params}

    async def _handle_update_config(self, params: dict) -> dict:
        self.logger.info(f"Config update: {params}")
        return {"status": "updated", "params": params}

    async def start(self) -> None:
        self._running = True

        if self.node.sensor_hub:
            await self.node.sensor_hub.start()

        await self.node.start()

        if self.transmitter:
            await self.transmitter.start()

        if self.admin_transmission:
            await self.admin_transmission.transmit_status(self.node.get_extended_status())

        self.logger.info("ClubNet Node started")

    async def stop(self) -> None:
        self._running = False

        if self.transmitter:
            await self.transmitter.stop()

        if self.node:
            await self.node.stop()

        if self.node and self.node.sensor_hub:
            await self.node.sensor_hub.stop()

        self.logger.info("ClubNet Node stopped")

    async def run(self) -> None:
        await self.initialize()
        await self.start()

        try:
            while self._running:
                await asyncio.sleep(5)
                status = self.node.get_extended_status() if self.node else {}
                self.logger.debug(f"Status: {status.get('health', 'unknown')}")
        except asyncio.CancelledError:
            pass
        finally:
            await self.stop()


async def main_async(config_path: str = None) -> None:
    config = load_config(config_path)
    
    clubnet = ClubNetNode(config)
    
    loop = asyncio.get_event_loop()
    
    def signal_handler(sig):
        logger.info(f"Received signal {sig}, shutting down...")
        asyncio.create_task(clubnet.stop())
    
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, lambda s=sig: signal_handler(s))
        except NotImplementedError:
            pass

    try:
        await clubnet.run()
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        await clubnet.stop()


def main():
    parser = argparse.ArgumentParser(description="ClubNet Edge Node")
    parser.add_argument(
        "--config",
        "-c",
        type=str,
        help="Path to configuration file",
    )
    parser.add_argument(
        "--node-id",
        type=str,
        help="Node ID (overrides config)",
    )
    parser.add_argument(
        "--position",
        type=str,
        help="Node position as 'lat,lon'",
    )
    parser.add_argument(
        "--log-level",
        type=str,
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        default="INFO",
        help="Logging level",
    )
    args = parser.parse_args()

    config = load_config(args.config)
    
    if args.node_id:
        config.node_id = args.node_id
    
    if args.position:
        try:
            lat, lon = map(float, args.position.split(","))
            config.position = (lat, lon)
        except ValueError:
            logger.error(f"Invalid position format: {args.position}")
            sys.exit(1)
    
    if args.log_level:
        config.logging.level = args.log_level

    try:
        asyncio.run(main_async(args.config))
    except KeyboardInterrupt:
        logger.info("Shutting down...")


if __name__ == "__main__":
    main()
