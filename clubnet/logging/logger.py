"""Logger service for ClubNet"""

import asyncio
import time
import json
from collections import deque
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Any
from pathlib import Path
import logging

from ..protocol.messages import ClubNetMessage, MessageType


class LogLevel(Enum):
    DEBUG = 10
    INFO = 20
    WARNING = 30
    ERROR = 40
    CRITICAL = 50


LEVEL_NAMES = {
    "DEBUG": LogLevel.DEBUG,
    "INFO": LogLevel.INFO,
    "WARNING": LogLevel.WARNING,
    "ERROR": LogLevel.ERROR,
    "CRITICAL": LogLevel.CRITICAL,
}


@dataclass
class LogEntry:
    timestamp: int
    level: LogLevel
    source: str
    message: str
    node_id: str
    data: dict[str, Any] = field(default_factory=dict)
    entry_id: str = ""

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "level": self.level.name,
            "source": self.source,
            "message": self.message,
            "node_id": self.node_id,
            "data": self.data,
            "entry_id": self.entry_id,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "LogEntry":
        return cls(
            timestamp=data["timestamp"],
            level=LEVEL_NAMES.get(data["level"], LogLevel.INFO),
            source=data["source"],
            message=data["message"],
            node_id=data["node_id"],
            data=data.get("data", {}),
            entry_id=data.get("entry_id", ""),
        )


class ClubNetLogger:
    def __init__(
        self,
        node_id: str,
        max_entries: int = 1000,
        log_level: str = "INFO",
        persist_path: Optional[Path] = None,
    ):
        self.node_id = node_id
        self.max_entries = max_entries
        self._entries: deque[LogEntry] = deque(maxlen=max_entries)
        self._min_level = LEVEL_NAMES.get(log_level, LogLevel.INFO)
        self._persist_path = persist_path
        self._handlers: list[callable] = []
        self._lock = asyncio.Lock()

    def log(
        self,
        level: LogLevel,
        source: str,
        message: str,
        data: Optional[dict] = None,
    ) -> LogEntry:
        entry = LogEntry(
            timestamp=int(time.time()),
            level=level,
            source=source,
            message=message,
            node_id=self.node_id,
            data=data or {},
            entry_id=f"{self.node_id}_{len(self._entries)}",
        )

        if entry.level.value >= self._min_level.value:
            self._entries.append(entry)
            
            for handler in self._handlers:
                try:
                    handler(entry)
                except Exception:
                    pass

        return entry

    def debug(self, source: str, message: str, data: Optional[dict] = None) -> LogEntry:
        return self.log(LogLevel.DEBUG, source, message, data)

    def info(self, source: str, message: str, data: Optional[dict] = None) -> LogEntry:
        return self.log(LogLevel.INFO, source, message, data)

    def warning(self, source: str, message: str, data: Optional[dict] = None) -> LogEntry:
        return self.log(LogLevel.WARNING, source, message, data)

    def error(self, source: str, message: str, data: Optional[dict] = None) -> LogEntry:
        return self.log(LogLevel.ERROR, source, message, data)

    def critical(self, source: str, message: str, data: Optional[dict] = None) -> LogEntry:
        return self.log(LogLevel.CRITICAL, source, message, data)

    def set_level(self, level: str) -> None:
        self._min_level = LEVEL_NAMES.get(level, LogLevel.INFO)

    def register_handler(self, handler: callable) -> None:
        self._handlers.append(handler)

    async def get_entries(
        self,
        level: Optional[LogLevel] = None,
        since: Optional[int] = None,
        limit: int = 100,
        source: Optional[str] = None,
    ) -> list[LogEntry]:
        async with self._lock:
            entries = list(self._entries)
        
        filtered = []
        for entry in entries:
            if level and entry.level.value < level.value:
                continue
            if since and entry.timestamp < since:
                continue
            if source and entry.source != source:
                continue
            filtered.append(entry)
        
        return filtered[-limit:]

    async def get_entry_count(self, level: Optional[LogLevel] = None) -> int:
        async with self._lock:
            if level:
                return sum(1 for e in self._entries if e.level == level)
            return len(self._entries)

    async def export_logs(self, filepath: Path, format: str = "json") -> bool:
        entries = await self.get_entries(limit=self.max_entries)
        
        try:
            if format == "json":
                with open(filepath, "w") as f:
                    for entry in entries:
                        f.write(json.dumps(entry.to_dict()) + "\n")
            elif format == "csv":
                with open(filepath, "w") as f:
                    f.write("timestamp,level,source,message,node_id\n")
                    for entry in entries:
                        f.write(f'{entry.timestamp},{entry.level.name},{entry.source},"{entry.message}",{entry.node_id}\n')
            return True
        except Exception:
            return False

    def get_stats(self) -> dict:
        counts = {}
        for level in LogLevel:
            counts[level.name] = sum(1 for e in self._entries if e.level == level)
        
        return {
            "total_entries": len(self._entries),
            "max_entries": self.max_entries,
            "by_level": counts,
            "min_level": self._min_level.name,
        }


class LogAggregator:
    def __init__(self):
        self._logs_by_node: dict[str, list[LogEntry]] = {}
        self._lock = asyncio.Lock()

    async def receive_log(self, entry: LogEntry) -> None:
        async with self._lock:
            if entry.node_id not in self._logs_by_node:
                self._logs_by_node[entry.node_id] = []
            self._logs_by_node[entry.node_id].append(entry)

    async def get_node_logs(self, node_id: str, limit: int = 100) -> list[LogEntry]:
        async with self._lock:
            logs = self._logs_by_node.get(node_id, [])
            return logs[-limit:]

    async def get_all_logs(self, limit: int = 1000) -> list[LogEntry]:
        async with self._lock:
            all_logs = []
            for logs in self._logs_by_node.values():
                all_logs.extend(logs)
            all_logs.sort(key=lambda x: x.timestamp, reverse=True)
            return all_logs[:limit]

    def get_stats(self) -> dict:
        return {
            "nodes_reporting": len(self._logs_by_node),
            "total_logs": sum(len(l) for l in self._logs_by_node.values()),
        }
