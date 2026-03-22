"""Base sensor interface for ClubNet"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional
import time
import random


@dataclass
class SensorReading:
    sensor_id: str
    value: float
    unit: str
    timestamp: int = field(default_factory=lambda: int(time.time()))
    quality: float = 1.0
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "sensor_id": self.sensor_id,
            "value": self.value,
            "unit": self.unit,
            "timestamp": self.timestamp,
            "quality": self.quality,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SensorReading":
        return cls(
            sensor_id=data["sensor_id"],
            value=data["value"],
            unit=data["unit"],
            timestamp=data.get("timestamp", int(time.time())),
            quality=data.get("quality", 1.0),
            metadata=data.get("metadata", {}),
        )

    def is_valid(self) -> bool:
        return self.quality >= 0.5


@dataclass
class SensorConfig:
    sensor_id: str
    name: str
    sensor_type: str
    unit: str
    min_value: float = 0.0
    max_value: float = 100.0
    poll_interval: float = 1.0
    calibration_offset: float = 0.0
    enabled: bool = True


class BaseSensor(ABC):
    def __init__(self, config: SensorConfig):
        self.config = config
        self._last_reading: Optional[SensorReading] = None
        self._calibration_offset = config.calibration_offset

    @abstractmethod
    async def read(self) -> float:
        pass

    async def get_reading(self) -> SensorReading:
        raw_value = await self.read()
        calibrated_value = raw_value + self._calibration_offset
        
        clamped_value = max(
            self.config.min_value,
            min(self.config.max_value, calibrated_value)
        )
        
        quality = self._calculate_quality(raw_value, clamped_value)
        
        reading = SensorReading(
            sensor_id=self.config.sensor_id,
            value=clamped_value,
            unit=self.config.unit,
            quality=quality,
            metadata={
                "raw_value": raw_value,
                "sensor_type": self.config.sensor_type,
                "name": self.config.name,
            },
        )
        
        self._last_reading = reading
        return reading

    def _calculate_quality(self, raw: float, calibrated: float) -> float:
        if raw < self.config.min_value or raw > self.config.max_value:
            return 0.3
        
        if self.config.max_value == self.config.min_value:
            return 1.0
        
        range_ratio = (calibrated - self.config.min_value) / (self.config.max_value - self.config.min_value)
        
        if 0.1 <= range_ratio <= 0.9:
            return 1.0
        elif range_ratio < 0:
            return 0.5
        else:
            return 0.8

    def calibrate(self, offset: float) -> None:
        self._calibration_offset = offset
        self.config.calibration_offset = offset

    def reset_calibration(self) -> None:
        self._calibration_offset = 0.0
        self.config.calibration_offset = 0.0

    @property
    def last_reading(self) -> Optional[SensorReading]:
        return self._last_reading


class SimulatedSensor(BaseSensor):
    async def read(self) -> float:
        base_value = (self.config.min_value + self.config.max_value) / 2
        noise = random.uniform(-5, 5)
        return base_value + noise
