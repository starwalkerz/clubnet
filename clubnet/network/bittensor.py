"""Bittensor network integration for ClubNet"""

import asyncio
import logging
from typing import Optional, Callable, Any
from dataclasses import dataclass

import bittensor as bt

from ..protocol.messages import ClubNetMessage, MessageType
from ..protocol.encoding import encode_message, decode_message

logger = logging.getLogger(__name__)


@dataclass
class BittensorConfig:
    subnet_uid: Optional[int] = None
    chain_endpoint: str = "wss://entrypoint-finney.opentensor.ai:443"
    hotkey_name: Optional[str] = None
    wallet_name: Optional[str] = None
    network: str = "finney"


class ClubNetSynapse(bt.Synapse):
    message: str = ""
    response: str = ""


class BittensorNetwork:
    def __init__(self, config: BittensorConfig):
        self.config = config
        self.wallet: Optional[bt.Wallet] = None
        self.subtensor: Optional[bt.Subtensor] = None
        self.metagraph: Optional[bt.Metagraph] = None
        self.axon: Optional[bt.Axon] = None
        self.dendrite: Optional[bt.Dendrite] = None
        self.subnet_uid: Optional[int] = None
        self._running = False
        self._handlers: dict[MessageType, list[Callable]] = {}

    def setup_wallet(self) -> bt.Wallet:
        self.wallet = bt.Wallet(
            name=self.config.wallet_name or "default",
            hotkey=self.config.hotkey_name or "default",
        )
        logger.info(f"Wallet configured: {self.wallet.hotkey_str}")
        return self.wallet

    def setup_subtensor(self) -> bt.Subtensor:
        self.subtensor = bt.Subtensor(
            network=self.config.network,
            chain_endpoint=self.config.chain_endpoint,
        )
        logger.info(f"Subtensor connected: {self.config.chain_endpoint}")
        return self.subtensor

    def setup_axon(self) -> bt.Axon:
        if self.wallet is None:
            self.setup_wallet()
        
        self.axon = bt.Axon(
            wallet=self.wallet,
            port=8091,
            ip="0.0.0.0",
        )
        
        self.axon.attach_forward_fn(self._forward_fn)
        self.axon.attach_blacklist_fn(self._blacklist_fn)
        self.axon.attach_priority_fn(self._priority_fn)
        
        logger.info(f"Axon configured: {self.axon.ip}:{self.axon.port}")
        return self.axon

    def _forward_fn(self, synapse: ClubNetSynapse) -> ClubNetSynapse:
        synapse.response = "processed"
        for handler in self._handlers.get(MessageType.STATE_UPDATE, []):
            try:
                handler(synapse)
            except Exception as e:
                logger.error(f"Forward handler error: {e}")
        return synapse

    def _blacklist_fn(self, synapse: ClubNetSynapse) -> tuple[bool, str]:
        return False, ""

    def _priority_fn(self, synapse: ClubNetSynapse) -> float:
        return 1.0

    async def register(self) -> bool:
        try:
            if self.wallet is None:
                self.setup_wallet()
            if self.subtensor is None:
                self.setup_subtensor()

            self.subnet_uid = self.config.subnet_uid or 1
            
            logger.info(f"Registering with UID: {self.subnet_uid}")
            
            success = self.subtensor.register(
                wallet=self.wallet,
                netuid=self.subnet_uid,
                wait_for_finalization=True,
            )
            
            if success:
                logger.info(f"Registered successfully with UID: {self.subnet_uid}")
            else:
                logger.warning("Registration may have failed, continuing anyway")
            
            return True
        except Exception as e:
            logger.error(f"Registration failed: {e}")
            return False

    async def sync_metagraph(self) -> None:
        if self.subtensor is None:
            self.setup_subtensor()
        
        self.metagraph = bt.Metagraph(
            netuid=self.subnet_uid or 1,
            network=self.config.network,
            sync=True,
        )
        self.metagraph.sync(subtensor=self.subtensor)
        
        logger.debug(f"Metagraph synced: {len(self.metagraph.uids)} nodes")

    def get_peers(self) -> list[str]:
        if self.metagraph is None:
            return []
        return [str(uid) for uid in self.metagraph.uids]

    def get_peer_info(self, uid: int) -> Optional[dict]:
        if self.metagraph is None or uid >= len(self.metagraph.uids):
            return None
        
        try:
            axon_info = self.metagraph.axons[uid]
            return {
                "uid": int(self.metagraph.uids[uid]),
                "hotkey": str(self.metagraph.hotkeys[uid]),
                "stake": float(self.metagraph.S[uid]),
                "trust": float(self.metagraph.T[uid]),
                "rank": float(self.metagraph.R[uid]),
                "incentive": float(self.metagraph.I[uid]),
                "axon_ip": axon_info.ip,
                "axon_port": axon_info.port,
            }
        except (IndexError, ValueError):
            return None

    async def serve_axon(self) -> bool:
        if self.subtensor is None:
            self.setup_subtensor()
        if self.axon is None:
            self.setup_axon()
        
        try:
            self.subtensor.serve_axon(
                netuid=self.subnet_uid or 1,
                axon=self.axon,
            )
            logger.info("Axon serving started")
            return True
        except Exception as e:
            logger.error(f"Failed to serve axon: {e}")
            return False

    async def send_message(
        self,
        destination: int,
        message: ClubNetMessage,
        timeout: float = 5.0,
    ) -> bool:
        if self.subtensor is None:
            logger.warning("Subtensor not initialized")
            return False

        try:
            if self.dendrite is None:
                if self.wallet is None:
                    self.setup_wallet()
                self.dendrite = bt.Dendrite(wallet=self.wallet)

            if self.metagraph is None:
                await self.sync_metagraph()

            if destination >= len(self.metagraph.axons):
                logger.error(f"Invalid destination UID: {destination}")
                return False

            synapse = ClubNetSynapse()
            synapse.message = encode_message(message).decode("utf-8")

            axons = [self.metagraph.axons[destination]]
            responses = self.dendrite.forward(
                axons=axons,
                synapse=synapse,
                timeout=timeout,
            )

            return True
        except Exception as e:
            logger.error(f"Failed to send message: {e}")
            return False

    async def broadcast(
        self,
        message: ClubNetMessage,
        exclude: Optional[int] = None,
    ) -> int:
        if self.metagraph is None:
            await self.sync_metagraph()

        sent_count = 0
        for i, axon in enumerate(self.metagraph.axons):
            if exclude is not None and i == exclude:
                continue
            try:
                if self.send_message(i, message):
                    sent_count += 1
            except Exception:
                pass
        
        return sent_count

    def register_handler(self, msg_type: MessageType, handler: Callable) -> None:
        if msg_type not in self._handlers:
            self._handlers[msg_type] = []
        self._handlers[msg_type].append(handler)

    async def handle_incoming(self, message: ClubNetMessage) -> None:
        for handler in self._handlers.get(message.msg_type, []):
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(message)
                else:
                    handler(message)
            except Exception as e:
                logger.error(f"Handler error: {e}")

    async def start(self) -> None:
        self._running = True
        
        if self.subtensor is None:
            self.setup_subtensor()
        if self.wallet is None:
            self.setup_wallet()
        
        await self.serve_axon()
        asyncio.create_task(self._sync_loop())

    async def stop(self) -> None:
        self._running = False
        
        if self.axon:
            try:
                self.subtensor.serve_axon(
                    netuid=self.subnet_uid or 1,
                    axon=self.axon,
                    serve=False,
                )
            except Exception as e:
                logger.error(f"Error stopping axon: {e}")

    async def _sync_loop(self) -> None:
        while self._running:
            try:
                await self.sync_metagraph()
                await asyncio.sleep(30)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Sync loop error: {e}")
                await asyncio.sleep(5)

    def get_network_info(self) -> dict[str, Any]:
        if self.metagraph is None:
            return {"status": "not_connected"}
        
        return {
            "status": "connected",
            "subnet_uid": self.subnet_uid,
            "total_nodes": len(self.metagraph.uids),
            "chain_endpoint": self.config.chain_endpoint,
            "network": self.config.network,
            "block": self.metagraph.block.item() if hasattr(self.metagraph.block, 'item') else self.metagraph.block,
        }

    def get_chain_info(self) -> dict[str, Any]:
        if self.subtensor is None:
            return {"status": "not_connected"}
        
        return {
            "block": self.subtensor.get_current_block(),
            "network": self.config.network,
            "stake": float(self.subtensor.get_total_stake_for_uid(self.subnet_uid or 1, self.wallet.hotkey_str)) if self.wallet else 0,
        }
