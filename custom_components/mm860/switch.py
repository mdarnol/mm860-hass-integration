"""Switch entities for the Mantel Mount MM860."""
from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import MM860Coordinator
from .entity import MM860Entity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: MM860Coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([MM860AlpsSwitch(coordinator, entry.entry_id)])


class MM860AlpsSwitch(MM860Entity, SwitchEntity):
    """Switch to enable/disable Auto Lowering Power Sensing (ALPS).

    The MM860 does not report ALPS state in its status response, so this
    switch operates in assumed/optimistic mode and tracks the last command sent.
    """

    _attr_name = "ALPS"
    _attr_assumed_state = True
    _attr_is_on = False

    def __init__(self, coordinator: MM860Coordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "alps")

    async def async_turn_on(self, **kwargs: object) -> None:
        await self.coordinator.client.set_alps(True)
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: object) -> None:
        await self.coordinator.client.set_alps(False)
        self._attr_is_on = False
        self.async_write_ha_state()
