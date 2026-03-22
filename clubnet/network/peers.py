"""Peer management for ClubNet"""

import asyncio
import time
from dataclasses import dataclass, field
from typing import Optional, Callable
import logging

logger = logging.getLogger(__name__)


@dataclass
class Peer:
    peer_id: str
    hotkey: str
    coldkey: str = ""
    last_seen: float = field(default_factory=time.time)
    latency: float = 0.0
    stake: float = 0.0
    is_trusted: bool = False
    metadata: dict = field(default_factory=dict)


class PeerManager:
    def __init__(self, max_peers: int = 10):
        self.max_peers = max_peers
        self._peers: dict[str, Peer] = {}
        self._lock = asyncio.Lock()
        self._ping_interval = 5.0
        self._running = False

    async def add_peer(self, peer_id: str, hotkey: str, **kwargs) -> Peer:
        async with self._lock:
            if peer_id in self._peers:
                self._peers[peer_id].last_seen = time.time()
                return self._peers[peer_id]
            
            peer = Peer(
                peer_id=peer_id,
                hotkey=hotkey,
                coldkey=kwargs.get("coldkey", ""),
                stake=kwargs.get("stake", 0.0),
                is_trusted=kwargs.get("is_trusted", False),
                metadata=kwargs.get("metadata", {}),
            )
            self._peers[peer_id] = peer
            logger.info(f"Added peer: {peer_id}")
            return peer

    async def remove_peer(self, peer_id: str) -> None:
        async with self._lock:
            if peer_id in self._peers:
                del self._peers[peer_id]
                logger.info(f"Removed peer: {peer_id}")

    async def get_peer(self, peer_id: str) -> Optional[Peer]:
        async with self._lock:
            return self._peers.get(peer_id)

    async def get_all_peers(self) -> list[Peer]:
        async with self._lock:
            return list(self._peers.values())

    async def get_active_peers(self, staleness: int = 30) -> list[Peer]:
        now = time.time()
        async with self._lock:
            return [
                p for p in self._peers.values()
                if (now - p.last_seen) < staleness
            ]

    async def update_peer(self, peer_id: str, **kwargs) -> None:
        async with self._lock:
            if peer_id in self._peers:
                peer = self._peers[peer_id]
                for key, value in kwargs.items():
                    if hasattr(peer, key):
                        setattr(peer, key, value)
                peer.last_seen = time.time()

    async def mark_stale(self, staleness: int = 30) -> list[str]:
        now = time.time()
        stale_peers = []
        async with self._lock:
            for peer_id, peer in self._peers.items():
                if (now - peer.last_seen) >= staleness:
                    stale_peers.append(peer_id)
        return stale_peers

    async def get_trusted_peers(self) -> list[Peer]:
        async with self._lock:
            return [p for p in self._peers.values() if p.is_trusted]

    async def get_peer_count(self) -> int:
        async with self._lock:
            return len(self._peers)

    async def start_ping_loop(self) -> None:
        self._running = True
        asyncio.create_task(self._ping_loop())

    async def stop_ping_loop(self) -> None:
        self._running = False

    async def _ping_loop(self) -> None:
        while self._running:
            try:
                await asyncio.sleep(self._ping_interval)
                stale = await self.mark_stale()
                for peer_id in stale:
                    await self.update_peer(peer_id, is_trusted=False)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Ping loop error: {e}")

    def get_stats(self) -> dict:
        return {
            "total_peers": len(self._peers),
            "max_peers": self.max_peers,
            "trusted_peers": sum(1 for p in self._peers.values() if p.is_trusted),
        }
