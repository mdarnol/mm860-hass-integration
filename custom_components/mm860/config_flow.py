"""Config flow for the Mantel Mount MM860 integration."""
from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError

from .client import MM860Client
from .const import CONF_SCAN_INTERVAL, DEFAULT_PORT, DEFAULT_SCAN_INTERVAL, DOMAIN

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): vol.All(str, vol.Length(min=1)),
        vol.Optional(CONF_PORT, default=DEFAULT_PORT): vol.All(int, vol.Range(min=1, max=65535)),
        vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): vol.All(
            int, vol.Range(min=5, max=60)
        ),
    }
)


class CannotConnect(HomeAssistantError):
    """Raised when we cannot connect to the MM860."""


async def _validate_connection(hass: HomeAssistant, data: dict) -> dict:
    """Attempt a status query to verify the host/port are reachable."""
    client = MM860Client(host=data[CONF_HOST], port=data.get(CONF_PORT, DEFAULT_PORT))
    try:
        status = await client.query_status()
    finally:
        client.close()
    if status is None:
        raise CannotConnect
    return {"title": f"MM860 ({data[CONF_HOST]})"}


class MM860ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the UI config flow for MM860."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> MM860OptionsFlow:
        """Return the options flow for this entry."""
        return MM860OptionsFlow()

    async def async_step_user(
        self, user_input: dict | None = None
    ) -> config_entries.ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                info = await _validate_connection(self.hass, user_input)
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(f"mm860_{user_input[CONF_HOST]}")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=info["title"], data=user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )


class MM860OptionsFlow(config_entries.OptionsFlow):
    """Allow the user to change port and poll interval after initial setup."""

    async def async_step_init(
        self, user_input: dict | None = None
    ) -> config_entries.ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        # self.config_entry is injected by HA before the first step runs (HA 2024.1+),
        # ensuring we always read from the live entry rather than a stale constructor arg.
        current_port = self.config_entry.options.get(
            CONF_PORT, self.config_entry.data.get(CONF_PORT, DEFAULT_PORT)
        )
        current_interval = self.config_entry.options.get(
            CONF_SCAN_INTERVAL,
            self.config_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        )

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_PORT, default=current_port): vol.All(
                        int, vol.Range(min=1, max=65535)
                    ),
                    vol.Optional(CONF_SCAN_INTERVAL, default=current_interval): vol.All(
                        int, vol.Range(min=5, max=60)
                    ),
                }
            ),
        )
