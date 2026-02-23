"""Sensor entities for the Mantel Mount MM860."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.entity_registry import EntityCategory

from .const import DOMAIN, EVENT_DESCRIPTIONS, FAULT_DESCRIPTIONS, UNIT_AMPERE, UNIT_DEGREES, UNIT_MILLIAMPERE
from .coordinator import MM860Coordinator
from .entity import MM860Entity


@dataclass(frozen=True, kw_only=True)
class MM860SensorDescription(SensorEntityDescription):
    """Extends SensorEntityDescription with a value accessor."""

    value_fn: Callable[[dict], float | int | str | None]


SENSORS: tuple[MM860SensorDescription, ...] = (
    MM860SensorDescription(
        key="temperature",
        name="Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        value_fn=lambda d: d["temperature"],
    ),
    MM860SensorDescription(
        key="fault_description",
        name="Fault",
        entity_category=EntityCategory.DIAGNOSTIC,
        # Returns None (unknown) when there is no fault — the fault_present binary
        # sensor handles the "is there a fault?" question; this sensor answers
        # "what IS the fault?" and has no meaningful state when fault == 0.
        value_fn=lambda d: None if d["fault"] == 0 else FAULT_DESCRIPTIONS.get(
            d["fault"], f"Unknown fault {d['fault']}"
        ),
    ),
    MM860SensorDescription(
        key="elevation",
        name="Elevation",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UNIT_DEGREES,
        value_fn=lambda d: d["elevation"],
    ),
    MM860SensorDescription(
        key="azimuth",
        name="Azimuth",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UNIT_DEGREES,
        value_fn=lambda d: d["azimuth"],
    ),
    MM860SensorDescription(
        key="left_actuator",
        name="Left Actuator Position",
        entity_category=EntityCategory.DIAGNOSTIC,
        # Diagnostic encoder counts (0-6000); no standard HA unit exists.
        # state_class omitted to avoid HA validation warnings for unitless MEASUREMENT.
        value_fn=lambda d: d["left_actuator"],
    ),
    MM860SensorDescription(
        key="right_actuator",
        name="Right Actuator Position",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d["right_actuator"],
    ),
    MM860SensorDescription(
        key="memory_index",
        name="Last Memory Position",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d["memory_index"],
    ),
    MM860SensorDescription(
        key="tv_current",
        name="TV Current",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UNIT_MILLIAMPERE,
        value_fn=lambda d: d["tv_current"],
    ),
    MM860SensorDescription(
        key="left_motor_current",
        name="Left Motor Current",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UNIT_AMPERE,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d["left_motor_current"],
    ),
    MM860SensorDescription(
        key="right_motor_current",
        name="Right Motor Current",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UNIT_AMPERE,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d["right_motor_current"],
    ),
    MM860SensorDescription(
        key="last_event",
        name="Last Event",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: EVENT_DESCRIPTIONS.get(d["last_event"], f"Unknown ({d['last_event']})"),
    ),
    MM860SensorDescription(
        key="firmware",
        name="Firmware",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d["firmware"] or None,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: MM860Coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [MM860Sensor(coordinator, entry.entry_id, desc) for desc in SENSORS]
    )


class MM860Sensor(MM860Entity, SensorEntity):
    """A sensor entity backed by a single field from the MM860 status."""

    entity_description: MM860SensorDescription

    def __init__(
        self,
        coordinator: MM860Coordinator,
        entry_id: str,
        description: MM860SensorDescription,
    ) -> None:
        super().__init__(coordinator, entry_id, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | int | str | None:
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
