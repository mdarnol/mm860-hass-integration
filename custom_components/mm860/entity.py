"""Base entity class for the Mantel Mount MM860 integration."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MM860Coordinator


class MM860Entity(CoordinatorEntity[MM860Coordinator]):
    """Base class providing shared device info and unique ID logic."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: MM860Coordinator,
        entry_id: str,
        unique_suffix: str,
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry_id}_{unique_suffix}"
        self._entry_id = entry_id

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info, populating sw_version from live coordinator data."""
        firmware: str | None = None
        if self.coordinator.data is not None:
            raw = self.coordinator.data.get("firmware", "")
            firmware = raw if raw else None
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry_id)},
            name="Mantel Mount MM860",
            manufacturer="MantelMount",
            model="MM860",
            sw_version=firmware,
        )
