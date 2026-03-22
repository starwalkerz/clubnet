"""Gossip protocol implementation for ClubNet"""

import asyncio
import random
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Callable, Optional
import logging

from .messages import ClubNetMessage, MessageType, StateUpdatePayload


logger = logging.getLogger(__name__)


@dataclass
class GossipState:
    state: dict[str, any]
    version: int
    timestamp: int
    sender: str


@dataclass 
class PeerInfo:
    peer_id: str
    last_seen: float
    last_state_version: int
    is_active: bool = True


class GossipProtocol:
    def __init__(
        self,
        node_id: str,
        fanout: int = 3,
        interval: float = 2.0,
        staleness: int = 30,
    ):
        self.node_id = node_id
        self.fanout = fanout
        self.interval = interval
        self.staleness = staleness
        
        self._peers: dict[str, PeerInfo] = {}
        self._state_table: dict[str, GossipState] = {}
        self._pending_messages: list[ClubNetMessage] = []
        self._handlers: dict[MessageType, list[Callable]] = defaultdict(list)
        self._running = False
        self._lock = asyncio.Lock()

    def add_peer(self, peer_id: str) -> None:
        self._peers[peer_id] = PeerInfo(
            peer_id=peer_id,
            last_seen=time.time(),
            last_state_version=0,
        )
        logger.debug(f"Added peer: {peer_id}")

    def remove_peer(self, peer_id: str) -> None:
        if peer_id in self._peers:
            del self._peers[peer_id]
            logger.debug(f"Removed peer: {peer_id}")

    def get_active_peers(self) -> list[str]:
        now = time.time()
        return [
            pid for pid, info in self._peers.items()
            if info.is_active and (now - info.last_seen) < self.staleness
        ]

    def register_handler(self, msg_type: MessageType, handler: Callable) -> None:
        self._handlers[msg_type].append(handler)

    async def broadcast_state(self, state: dict) -> None:
        async with self._lock:
            self._state_table[self.node_id] = GossipState(
                state=state,
                version=self._state_table.get(self.node_id, GossipState({}, 0, 0, "")).version + 1,
                timestamp=int(time.time()),
                sender=self.node_id,
            )

        payload = StateUpdatePayload(
            node_id=self.node_id,
            position=state.get("position", (0.0, 0.0)),
            sensors=state.get("sensors", {}),
            inference_results=state.get("inference_results", {}),
            health=state.get("health", "unknown"),
            metadata=state.get("metadata", {}),
        )

        msg = ClubNetMessage(
            msg_type=MessageType.STATE_UPDATE,
            sender=self.node_id,
            payload=payload.to_dict(),
            ttl=self.fanout + 2,
        )

        await self._push_to_peers(msg)

    async def receive_message(self, msg: ClubNetMessage) -> None:
        if msg.is_expired():
            logger.debug(f"Dropped expired message: {msg.message_id}")
            return

        if msg.sender == self.node_id:
            return

        async with self._lock:
            await self._handle_message(msg)

    async def _handle_message(self, msg: ClubNetMessage) -> None:
        if msg.msg_type == MessageType.STATE_UPDATE:
            payload = StateUpdatePayload.from_dict(msg.payload)
            existing = self._state_table.get(payload.node_id)
            
            if existing is None or payload.node_id == self.node_id:
                return
            
            should_forward = existing is None or msg.timestamp > existing.timestamp
            
            self._state_table[payload.node_id] = GossipState(
                state=msg.payload,
                version=msg.timestamp,
                timestamp=msg.timestamp,
                sender=payload.node_id,
            )
            
            self._peers[msg.sender].last_seen = time.time()
            
            if should_forward:
                msg_decremented = ClubNetMessage(
                    version=msg.version,
                    msg_type=msg.msg_type,
                    sender=msg.sender,
                    message_id=msg.message_id,
                    payload=msg.payload,
                    signature=msg.signature,
                    timestamp=msg.timestamp,
                    ttl=msg.ttl - 1,
                    target=msg.target,
                )
                await self._push_to_peers(msg_decremented)

        elif msg.msg_type == MessageType.HEARTBEAT:
            if msg.sender in self._peers:
                self._peers[msg.sender].last_seen = time.time()
        
        for handler in self._handlers[msg.msg_type]:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(msg)
                else:
                    handler(msg)
            except Exception as e:
                logger.error(f"Handler error for {msg.msg_type}: {e}")

    async def _push_to_peers(self, msg: ClubNetMessage) -> None:
        active_peers = self.get_active_peers()
        if not active_peers:
            return

        targets = random.sample(
            active_peers,
            min(self.fanout, len(active_peers))
        )

        for peer_id in targets:
            if peer_id != self.node_id:
                self._pending_messages.append(msg)
                logger.debug(f"Push to peer: {peer_id}, msg: {msg.message_id}")

    async def pull_from_peers(self) -> list[ClubNetMessage]:
        active_peers = self.get_active_peers()
        if not active_peers:
            return []

        peer = random.choice(active_peers)
        logger.debug(f"Pulling state from: {peer}")
        return []

    async def get_states(self) -> dict[str, GossipState]:
        async with self._lock:
            return dict(self._state_table)

    async def start(self) -> None:
        self._running = True
        asyncio.create_task(self._run_gossip_loop())

    async def stop(self) -> None:
        self._running = False

    async def _run_gossip_loop(self) -> None:
        while self._running:
            try:
                await asyncio.sleep(self.interval)
                
                self._pending_messages.clear()
                
                active_peers = self.get_active_peers()
                for peer_id in active_peers:
                    if peer_id != self.node_id:
                        self._peers[peer_id].peer_count = len(active_peers)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Gossip loop error: {e}")

    def get_network_stats(self) -> dict:
        active_peers = self.get_active_peers()
        return {
            "total_peers": len(self._peers),
            "active_peers": len(active_peers),
            "states_known": len(self._state_table),
            "pending_messages": len(self._pending_messages),
        }
