"""Button entities for the Mantel Mount MM860."""
from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .client import MM860Client
from .const import DOMAIN
from .coordinator import MM860Coordinator
from .entity import MM860Entity


@dataclass(frozen=True, kw_only=True)
class MM860ButtonDescription(ButtonEntityDescription):
    """Extends ButtonEntityDescription with an async action callable."""

    action: Callable[[MM860Client], Awaitable[None]]


BUTTONS: tuple[MM860ButtonDescription, ...] = (
    MM860ButtonDescription(
        key="stow",
        name="Home",
        action=lambda c: c.stow(),
    ),
    MM860ButtonDescription(
        key="recall_1",
        name="Recall Memory 1",
        action=lambda c: c.recall_memory(1),
    ),
    MM860ButtonDescription(
        key="recall_2",
        name="Recall Memory 2",
        action=lambda c: c.recall_memory(2),
    ),
    MM860ButtonDescription(
        key="recall_3",
        name="Recall Memory 3",
        action=lambda c: c.recall_memory(3),
    ),
    MM860ButtonDescription(
        key="save_1",
        name="Save Memory 1",
        action=lambda c: c.save_memory(1),
    ),
    MM860ButtonDescription(
        key="save_2",
        name="Save Memory 2",
        action=lambda c: c.save_memory(2),
    ),
    MM860ButtonDescription(
        key="save_3",
        name="Save Memory 3",
        action=lambda c: c.save_memory(3),
    ),
    MM860ButtonDescription(
        key="clear_fault",
        name="Clear Fault",
        action=lambda c: c.clear_fault(),
    ),
    MM860ButtonDescription(
        key="jog_left",
        name="Jog Left",
        action=lambda c: c.jog(3),
    ),
    MM860ButtonDescription(
        key="jog_right",
        name="Jog Right",
        action=lambda c: c.jog(1),
    ),
    MM860ButtonDescription(
        key="jog_up",
        name="Jog Up",
        action=lambda c: c.jog(2),
    ),
    MM860ButtonDescription(
        key="jog_down",
        name="Jog Down",
        action=lambda c: c.jog(4),
    ),
    MM860ButtonDescription(
        key="jog_stop",
        name="Jog Stop",
        action=lambda c: c.jog(0),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: MM860Coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [MM860Button(coordinator, entry.entry_id, desc) for desc in BUTTONS]
    )


class MM860Button(MM860Entity, ButtonEntity):
    """A button entity that triggers a one-shot MM860 command."""

    entity_description: MM860ButtonDescription

    def __init__(
        self,
        coordinator: MM860Coordinator,
        entry_id: str,
        description: MM860ButtonDescription,
    ) -> None:
        super().__init__(coordinator, entry_id, description.key)
        self.entity_description = description

    async def async_press(self) -> None:
        await self.entity_description.action(self.coordinator.client)
        await self.coordinator.async_request_refresh()
