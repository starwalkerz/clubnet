"""State management for ClubNet nodes"""

import asyncio
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class StateEntry:
    key: str
    value: Any
    version: int
    timestamp: int
    source: str


class StateManager:
    def __init__(self, max_history: int = 100):
        self._state: dict[str, Any] = {}
        self._versions: dict[str, int] = {}
        self._history: dict[str, deque] = {k: deque(maxlen=max_history) for k in ["*"]}
        self._lock = asyncio.Lock()
        self._max_history = max_history

    async def get(self, key: str) -> Optional[Any]:
        async with self._lock:
            return self._state.get(key)

    async def set(self, key: str, value: Any, source: str = "local") -> int:
        async with self._lock:
            if key not in self._versions:
                self._versions[key] = 0
            
            self._versions[key] += 1
            version = self._versions[key]
            
            entry = StateEntry(
                key=key,
                value=value,
                version=version,
                timestamp=int(time.time()),
                source=source,
            )
            
            if key not in self._history:
                self._history[key] = deque(maxlen=self._max_history)
            self._history[key].append(entry)
            
            self._state[key] = value
            
            logger.debug(f"State updated: {key} v{version}")
            return version

    async def delete(self, key: str) -> bool:
        async with self._lock:
            if key in self._state:
                del self._state[key]
                if key in self._versions:
                    del self._versions[key]
                return True
            return False

    async def get_version(self, key: str) -> int:
        async with self._lock:
            return self._versions.get(key, 0)

    async def get_history(self, key: str) -> list[StateEntry]:
        async with self._lock:
            return list(self._history.get(key, []))

    async def get_all(self) -> dict[str, Any]:
        async with self._lock:
            return dict(self._state)

    async def merge_remote(self, remote_state: dict[str, Any], source: str) -> dict[str, int]:
        updated = {}
        async with self._lock:
            for key, value in remote_state.items():
                remote_version = value.get("version", 0) if isinstance(value, dict) else 0
                local_version = self._versions.get(key, 0)
                
                if remote_version > local_version:
                    self._versions[key] = remote_version
                    actual_value = value.get("value") if isinstance(value, dict) else value
                    self._state[key] = actual_value
                    updated[key] = remote_version
                    
                    if key not in self._history:
                        self._history[key] = deque(maxlen=self._max_history)
                    self._history[key].append(StateEntry(
                        key=key,
                        value=actual_value,
                        version=remote_version,
                        timestamp=int(time.time()),
                        source=source,
                    ))
        return updated

    async def clear(self) -> None:
        async with self._lock:
            self._state.clear()
            self._versions.clear()
            for key in self._history:
                self._history[key].clear()
