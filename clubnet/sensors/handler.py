"""Sensor hub for managing multiple sensors"""

import asyncio
import time
from collections import defaultdict
from dataclasses import dataclass
from typing import Optional
import logging

from .base import BaseSensor, SensorReading, SensorConfig
from .types import SensorType, create_sensor

logger = logging.getLogger(__name__)


@dataclass
class SensorSummary:
    sensor_id: str
    name: str
    latest_value: float
    unit: str
    reading_count: int
    avg_quality: float
    last_update: int


class SensorHub:
    def __init__(
        self,
        node_id: str,
        poll_interval: float = 1.0,
        buffer_size: int = 100,
    ):
        self.node_id = node_id
        self.poll_interval = poll_interval
        self.buffer_size = buffer_size
        
        self._sensors: dict[str, BaseSensor] = {}
        self._readings_buffer: dict[str, list[SensorReading]] = defaultdict(list)
        self._reading_counts: dict[str, int] = defaultdict(int)
        self._quality_sums: dict[str, float] = defaultdict(float)
        self._running = False
        self._lock = asyncio.Lock()

    async def add_sensor(
        self,
        sensor_id: str,
        sensor_type: SensorType,
        name: Optional[str] = None,
        **kwargs,
    ) -> BaseSensor:
        async with self._lock:
            sensor = create_sensor(sensor_id, sensor_type, name, **kwargs)
            self._sensors[sensor_id] = sensor
            logger.info(f"Added sensor: {sensor_id} ({sensor_type.value})")
            return sensor

    async def remove_sensor(self, sensor_id: str) -> bool:
        async with self._lock:
            if sensor_id in self._sensors:
                del self._sensors[sensor_id]
                logger.info(f"Removed sensor: {sensor_id}")
                return True
            return False

    async def get_sensor(self, sensor_id: str) -> Optional[BaseSensor]:
        async with self._lock:
            return self._sensors.get(sensor_id)

    async def read_sensor(self, sensor_id: str) -> Optional[SensorReading]:
        sensor = await self.get_sensor(sensor_id)
        if not sensor:
            return None
        
        reading = await sensor.get_reading()
        
        async with self._lock:
            self._readings_buffer[sensor_id].append(reading)
            if len(self._readings_buffer[sensor_id]) > self.buffer_size:
                self._readings_buffer[sensor_id].pop(0)
            self._reading_counts[sensor_id] += 1
            self._quality_sums[sensor_id] += reading.quality
        
        return reading

    async def read_all(self) -> dict[str, SensorReading]:
        readings = {}
        for sensor_id in list(self._sensors.keys()):
            reading = await self.read_sensor(sensor_id)
            if reading:
                readings[sensor_id] = reading
        return readings

    async def get_all_readings(self) -> dict[str, SensorReading]:
        readings = {}
        for sensor_id, sensor in self._sensors.items():
            if sensor.last_reading:
                readings[sensor_id] = sensor.last_reading
        return readings

    async def get_buffer(self, sensor_id: str, limit: int = 100) -> list[SensorReading]:
        async with self._lock:
            buffer = self._readings_buffer.get(sensor_id, [])
            return buffer[-limit:]

    async def update_sensor_config(self, sensor_id: str, config: dict) -> bool:
        sensor = await self.get_sensor(sensor_id)
        if not sensor:
            return False
        
        if "calibration_offset" in config:
            sensor.calibrate(config["calibration_offset"])
        if "poll_interval" in config:
            sensor.config.poll_interval = config["poll_interval"]
        if "enabled" in config:
            sensor.config.enabled = config["enabled"]
        
        logger.info(f"Updated sensor config: {sensor_id}")
        return True

    async def recalibrate(self, sensor_id: str) -> bool:
        sensor = await self.get_sensor(sensor_id)
        if not sensor:
            return False
        
        sensor.reset_calibration()
        logger.info(f"Recalibrated sensor: {sensor_id}")
        return True

    async def get_summary(self) -> list[SensorSummary]:
        summaries = []
        async with self._lock:
            for sensor_id, sensor in self._sensors.items():
                last_reading = sensor.last_reading
                readings = self._readings_buffer.get(sensor_id, [])
                count = self._reading_counts[sensor_id]
                quality_sum = self._quality_sums[sensor_id]
                
                avg_quality = quality_sum / count if count > 0 else 0.0
                
                summaries.append(SensorSummary(
                    sensor_id=sensor_id,
                    name=sensor.config.name,
                    latest_value=last_reading.value if last_reading else 0.0,
                    unit=sensor.config.unit,
                    reading_count=count,
                    avg_quality=avg_quality,
                    last_update=last_reading.timestamp if last_reading else 0,
                ))
        return summaries

    def get_status(self) -> dict:
        return {
            "sensor_count": len(self._sensors),
            "total_readings": sum(self._reading_counts.values()),
            "running": self._running,
            "poll_interval": self.poll_interval,
            "buffer_size": self.buffer_size,
        }

    async def start(self) -> None:
        self._running = True
        asyncio.create_task(self._poll_loop())

    async def stop(self) -> None:
        self._running = False

    async def _poll_loop(self) -> None:
        while self._running:
            try:
                await self.read_all()
                await asyncio.sleep(self.poll_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Poll loop error: {e}")
