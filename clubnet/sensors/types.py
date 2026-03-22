"""Sensor type definitions for ClubNet"""

from enum import Enum
from typing import Optional
import random
import asyncio

from .base import BaseSensor, SensorConfig, SensorReading


class SensorType(Enum):
    TEMPERATURE = "temperature"
    HUMIDITY = "humidity"
    PRESSURE = "pressure"
    MOTION = "motion"
    LIGHT = "light"
    GAS = "gas"
    DISTANCE = "distance"
    SOUND = "sound"
    VIBRATION = "vibration"
    CUSTOM = "custom"


class TemperatureSensor(BaseSensor):
    async def read(self) -> float:
        return random.uniform(15.0, 35.0)


class HumiditySensor(BaseSensor):
    async def read(self) -> float:
        return random.uniform(30.0, 80.0)


class PressureSensor(BaseSensor):
    async def read(self) -> float:
        return random.uniform(990.0, 1010.0)


class MotionSensor(BaseSensor):
    async def read(self) -> float:
        return 1.0 if random.random() > 0.9 else 0.0


class LightSensor(BaseSensor):
    async def read(self) -> float:
        return random.uniform(0.0, 1000.0)


class GasSensor(BaseSensor):
    async def read(self) -> float:
        return random.uniform(0.0, 500.0)


class DistanceSensor(BaseSensor):
    async def read(self) -> float:
        return random.uniform(5.0, 100.0)


class SoundSensor(BaseSensor):
    async def read(self) -> float:
        return random.uniform(30.0, 90.0)


class VibrationSensor(BaseSensor):
    async def read(self) -> float:
        return random.uniform(0.0, 10.0)


SENSOR_CLASSES = {
    SensorType.TEMPERATURE: TemperatureSensor,
    SensorType.HUMIDITY: HumiditySensor,
    SensorType.PRESSURE: PressureSensor,
    SensorType.MOTION: MotionSensor,
    SensorType.LIGHT: LightSensor,
    SensorType.GAS: GasSensor,
    SensorType.DISTANCE: DistanceSensor,
    SensorType.SOUND: SoundSensor,
    SensorType.VIBRATION: VibrationSensor,
}


def create_sensor(
    sensor_id: str,
    sensor_type: SensorType,
    name: Optional[str] = None,
    unit: Optional[str] = None,
) -> BaseSensor:
    type_configs = {
        SensorType.TEMPERATURE: {"unit": "°C", "min": 0.0, "max": 50.0},
        SensorType.HUMIDITY: {"unit": "%", "min": 0.0, "max": 100.0},
        SensorType.PRESSURE: {"unit": "hPa", "min": 950.0, "max": 1050.0},
        SensorType.MOTION: {"unit": "bool", "min": 0.0, "max": 1.0},
        SensorType.LIGHT: {"unit": "lux", "min": 0.0, "max": 10000.0},
        SensorType.GAS: {"unit": "ppm", "min": 0.0, "max": 1000.0},
        SensorType.DISTANCE: {"unit": "cm", "min": 2.0, "max": 400.0},
        SensorType.SOUND: {"unit": "dB", "min": 20.0, "max": 120.0},
        SensorType.VIBRATION: {"unit": "g", "min": 0.0, "max": 20.0},
    }

    config_data = type_configs.get(sensor_type, {"unit": "unit", "min": 0.0, "max": 100.0})

    config = SensorConfig(
        sensor_id=sensor_id,
        name=name or f"{sensor_type.value}_{sensor_id}",
        sensor_type=sensor_type.value,
        unit=unit or config_data["unit"],
        min_value=config_data["min"],
        max_value=config_data["max"],
    )

    sensor_class = SENSOR_CLASSES.get(sensor_type, BaseSensor)
    return sensor_class(config)
