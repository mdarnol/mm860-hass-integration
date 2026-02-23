"""DataUpdateCoordinator for the Mantel Mount MM860."""
from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import MM860Client
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


class MM860Coordinator(DataUpdateCoordinator[dict]):
    """Coordinator that periodically polls the MM860 for status."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: MM860Client,
        scan_interval: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )
        self.client = client

    async def _async_update_data(self) -> dict:
        try:
            status = await self.client.query_status()
        except Exception as err:
            # Log with traceback so unexpected errors (e.g. UnicodeDecodeError from a
            # corrupt datagram) are visible in the HA log, not just the UpdateFailed message.
            _LOGGER.exception("Unexpected error communicating with MM860")
            raise UpdateFailed(f"Unexpected error communicating with MM860: {err}") from err
        if status is None:
            raise UpdateFailed("No response from MM860 — check host/port and network")
        return status
