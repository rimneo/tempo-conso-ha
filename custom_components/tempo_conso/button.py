"""Bouton de déclenchement manuel de l'analyse."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import TempoConfigEntry, TempoCoordinator
from .entity import build_device_info


async def async_setup_entry(
    hass: HomeAssistant, entry: TempoConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: TempoCoordinator = entry.runtime_data
    async_add_entities([TempoButton(coordinator)])


class TempoButton(ButtonEntity):
    _attr_has_entity_name = True
    _attr_translation_key = "analyser"
    _attr_icon = "mdi:refresh"

    def __init__(self, coordinator: TempoCoordinator) -> None:
        self._coordinator = coordinator
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_analyser"
        self._attr_device_info = build_device_info(coordinator.config_entry)

    async def async_press(self) -> None:
        await self._coordinator.async_refresh()
