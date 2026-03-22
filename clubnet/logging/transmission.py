"""Transmission service for sending logs to administrators"""

import asyncio
import time
from collections import deque
from dataclasses import dataclass
from typing import Optional, Callable, Any
import logging

from .logger import ClubNetLogger, LogEntry, LogLevel
from ..protocol.messages import ClubNetMessage, MessageType
from ..protocol.encoding import encode_message

logger = logging.getLogger(__name__)


@dataclass
class TransmissionBatch:
    batch_id: str
    entries: list[LogEntry]
    node_id: str
    created_at: int


class LogTransmitter:
    def __init__(
        self,
        logger: ClubNetLogger,
        node_id: str,
        batch_size: int = 50,
        transmit_interval: float = 10.0,
        admin_recipients: Optional[list[str]] = None,
    ):
        self.logger = logger
        self.node_id = node_id
        self.batch_size = batch_size
        self.transmit_interval = transmit_interval
        self.admin_recipients = admin_recipients or []
        
        self._pending_entries: deque[LogEntry] = deque()
        self._running = False
        self._transmit_callback: Optional[Callable] = None
        self._transmission_log: list[TransmissionBatch] = []

    def set_transmit_callback(self, callback: Callable) -> None:
        self._transmit_callback = callback

    def add_recipient(self, recipient_id: str) -> None:
        if recipient_id not in self.admin_recipients:
            self.admin_recipients.append(recipient_id)

    def remove_recipient(self, recipient_id: str) -> bool:
        if recipient_id in self.admin_recipients:
            self.admin_recipients.remove(recipient_id)
            return True
        return False

    async def enqueue(self, entry: LogEntry) -> None:
        if entry.level.value >= LogLevel.WARNING.value:
            self._pending_entries.append(entry)

    async def start(self) -> None:
        self._running = True
        asyncio.create_task(self._transmission_loop())

    async def stop(self) -> None:
        self._running = False
        await self._flush()

    async def _transmission_loop(self) -> None:
        while self._running:
            try:
                await asyncio.sleep(self.transmit_interval)
                await self._flush()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Transmission loop error: {e}")

    async def _flush(self) -> None:
        if not self._pending_entries:
            return

        entries_to_send = []
        while self._pending_entries and len(entries_to_send) < self.batch_size:
            entries_to_send.append(self._pending_entries.popleft())

        if not entries_to_send:
            return

        batch = TransmissionBatch(
            batch_id=f"batch_{self.node_id}_{int(time.time())}",
            entries=entries_to_send,
            node_id=self.node_id,
            created_at=int(time.time()),
        )

        self._transmission_log.append(batch)

        if len(self._transmission_log) > 100:
            self._transmission_log = self._transmission_log[-100:]

        if self._transmit_callback:
            try:
                await self._transmit_callback(batch)
            except Exception as e:
                logger.error(f"Transmission callback error: {e}")
                for entry in entries_to_send:
                    self._pending_entries.appendleft(entry)

    def get_pending_count(self) -> int:
        return len(self._pending_entries)

    def get_transmission_stats(self) -> dict:
        return {
            "pending_entries": len(self._pending_entries),
            "total_batches": len(self._transmission_log),
            "recipients": len(self.admin_recipients),
            "batch_size": self.batch_size,
            "interval": self.transmit_interval,
        }


class AdminTransmissionService:
    def __init__(self, node_id: str):
        self.node_id = node_id
        self._subscribers: dict[str, Callable] = {}
        self._pending_transmissions: deque[dict] = deque(maxlen=1000)

    def subscribe(self, admin_id: str, callback: Callable) -> None:
        self._subscribers[admin_id] = callback

    def unsubscribe(self, admin_id: str) -> bool:
        if admin_id in self._subscribers:
            del self._subscribers[admin_id]
            return True
        return False

    async def transmit_to_admins(
        self,
        data: dict[str, Any],
        priority: str = "normal",
    ) -> int:
        transmitted = 0
        
        for admin_id, callback in self._subscribers.items():
            try:
                transmission = {
                    "admin_id": admin_id,
                    "data": data,
                    "priority": priority,
                    "timestamp": int(time.time()),
                    "node_id": self.node_id,
                }
                
                self._pending_transmissions.append(transmission)
                
                if asyncio.iscoroutinefunction(callback):
                    await callback(transmission)
                else:
                    callback(transmission)
                
                transmitted += 1
            except Exception as e:
                logger.error(f"Transmission to {admin_id} failed: {e}")

        return transmitted

    async def transmit_log_batch(self, batch: TransmissionBatch) -> int:
        data = {
            "type": "log_batch",
            "batch_id": batch.batch_id,
            "entries": [e.to_dict() for e in batch.entries],
            "node_id": batch.node_id,
            "count": len(batch.entries),
        }
        return await self.transmit_to_admins(data, priority="high" if batch.entries and batch.entries[0].level == LogLevel.CRITICAL else "normal")

    async def transmit_status(self, status: dict) -> int:
        data = {
            "type": "status_update",
            "status": status,
            "node_id": self.node_id,
        }
        return await self.transmit_to_admins(data)

    async def transmit_alert(self, alert: dict) -> int:
        data = {
            "type": "alert",
            "alert": alert,
            "node_id": self.node_id,
        }
        return await self.transmit_to_admins(data, priority="high")

    def get_pending_count(self) -> int:
        return len(self._pending_transmissions)

    def get_subscriber_count(self) -> int:
        return len(self._subscribers)
