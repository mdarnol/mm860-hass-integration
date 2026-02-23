"""Binary sensor entities for the Mantel Mount MM860."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.entity_registry import EntityCategory

from .const import DOMAIN
from .coordinator import MM860Coordinator
from .entity import MM860Entity


@dataclass(frozen=True, kw_only=True)
class MM860BinarySensorDescription(BinarySensorEntityDescription):
    """Extends BinarySensorEntityDescription with a value accessor."""

    value_fn: Callable[[dict], bool | None]


BINARY_SENSORS: tuple[MM860BinarySensorDescription, ...] = (
    MM860BinarySensorDescription(
        key="tv_state",
        name="TV Power",
        device_class=BinarySensorDeviceClass.POWER,
        value_fn=lambda d: d["tv_state"],
    ),
    MM860BinarySensorDescription(
        key="fault_present",
        name="Fault",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda d: d["fault"] != 0,
    ),
    MM860BinarySensorDescription(
        key="left_at_limit",
        name="Left At Limit",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d["left_at_limit"],
    ),
    MM860BinarySensorDescription(
        key="right_at_limit",
        name="Right At Limit",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d["right_at_limit"],
    ),
    MM860BinarySensorDescription(
        key="lost",
        name="Position Unknown",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d["lost"],
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: MM860Coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [MM860BinarySensor(coordinator, entry.entry_id, desc) for desc in BINARY_SENSORS]
    )


class MM860BinarySensor(MM860Entity, BinarySensorEntity):
    """A binary sensor entity backed by a boolean field from the MM860 status."""

    entity_description: MM860BinarySensorDescription

    def __init__(
        self,
        coordinator: MM860Coordinator,
        entry_id: str,
        description: MM860BinarySensorDescription,
    ) -> None:
        super().__init__(coordinator, entry_id, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
