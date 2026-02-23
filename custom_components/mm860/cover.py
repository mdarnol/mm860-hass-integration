"""Cover entity for the Mantel Mount MM860 (controls mount elevation)."""
from __future__ import annotations

from homeassistant.components.cover import (
    ATTR_POSITION,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, MAX_ELEVATION_DEGREES
from .coordinator import MM860Coordinator
from .entity import MM860Entity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: MM860Coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([MM860Cover(coordinator, entry.entry_id)])


class MM860Cover(MM860Entity, CoverEntity):
    """Represents the MM860 mount as a cover entity.

    "Open" = deployed (TV extended out from the wall).
    "Closed" = stowed (TV retracted/flush to the wall).

    open_cover()  → recall memory 1 (deploy to the user's saved position)
    close_cover() → stow (MMR0)
    stop_cover()  → jog stop (MMJ0)
    set_cover_position(0-100) → absolute elevation as % of MAX_ELEVATION_DEGREES

    No device_class is set because no HA cover class maps cleanly to a
    motorized TV mount; omitting it gives a neutral generic cover icon and
    avoids incorrect voice-assistant phrasings (e.g. "close the shade").
    """

    _attr_name = "Mount"
    _attr_supported_features = (
        CoverEntityFeature.OPEN
        | CoverEntityFeature.CLOSE
        | CoverEntityFeature.STOP
        | CoverEntityFeature.SET_POSITION
    )

    def __init__(self, coordinator: MM860Coordinator, entry_id: str) -> None:
        super().__init__(coordinator, entry_id, "cover")

    @property
    def current_cover_position(self) -> int | None:
        """Return elevation as 0-100%, where 100 = MAX_ELEVATION_DEGREES.

        Clamped to [0, 100] in case the device reports beyond the nominal max.
        """
        if self.coordinator.data is None:
            return None
        elevation = self.coordinator.data["elevation"]
        position = round((elevation / MAX_ELEVATION_DEGREES) * 100)
        return max(0, min(100, position))

    @property
    def is_closed(self) -> bool | None:
        """Return True when the mount is stowed (elevation < 1°).

        Returns None when the device reports an unknown position (lost flag).
        """
        if self.coordinator.data is None:
            return None
        if self.coordinator.data.get("lost"):
            return None
        return self.coordinator.data["elevation"] < 1.0

    async def async_open_cover(self, **kwargs) -> None:
        """Deploy: recall memory position 1."""
        await self.coordinator.client.recall_memory(1)
        await self.coordinator.async_request_refresh()

    async def async_close_cover(self, **kwargs) -> None:
        """Stow the mount."""
        await self.coordinator.client.stow()
        await self.coordinator.async_request_refresh()

    async def async_stop_cover(self, **kwargs) -> None:
        """Stop all movement."""
        await self.coordinator.client.jog(0)
        await self.coordinator.async_request_refresh()

    async def async_set_cover_position(self, **kwargs) -> None:
        """Move to a specific position (0-100% → 0-MAX_ELEVATION_DEGREES).

        The MM860 P command sets both elevation and azimuth simultaneously. We
        preserve the coordinator's last-known azimuth when only changing elevation.
        If the device is mid-move when this is called, the cached azimuth may be
        stale and the command will actively drive azimuth to that stale value — an
        unavoidable TOCTOU hazard given the poll-based protocol.
        """
        if self.coordinator.data is None:
            raise HomeAssistantError("MM860 data unavailable; cannot set position")
        position: int = kwargs[ATTR_POSITION]
        elevation = round((position / 100.0) * MAX_ELEVATION_DEGREES)
        azimuth = self.coordinator.data["azimuth"]
        await self.coordinator.client.move_to(float(elevation), azimuth)
        await self.coordinator.async_request_refresh()
