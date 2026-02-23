"""Number entity for MM860 azimuth control."""
from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, UNIT_DEGREES
from .coordinator import MM860Coordinator
from .entity import MM860Entity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: MM860Coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([MM860AzimuthNumber(coordinator, entry.entry_id)])


class MM860AzimuthNumber(MM860Entity, NumberEntity):
    """Control the MM860 azimuth (left/right pan) position."""

    _attr_name = "Azimuth"
    _attr_native_min_value = -90.0
    _attr_native_max_value = 90.0
    _attr_native_step = 1.0
    _attr_native_unit_of_measurement = UNIT_DEGREES
    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator: MM860Coordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "azimuth_set")

    @property
    def native_value(self) -> float | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data["azimuth"]

    async def async_set_native_value(self, value: float) -> None:
        """Set the azimuth, preserving the current elevation.

        The MM860 P command sets both elevation and azimuth simultaneously. We
        preserve the coordinator's last-known elevation when only changing azimuth.
        If the device is mid-move, the cached elevation may be stale and the command
        will actively drive elevation to that stale value — an unavoidable TOCTOU
        hazard given the poll-based protocol.
        """
        if self.coordinator.data is None:
            raise HomeAssistantError("MM860 data unavailable; cannot set azimuth")
        elevation = self.coordinator.data["elevation"]
        await self.coordinator.client.move_to(elevation, value)
        await self.coordinator.async_request_refresh()
