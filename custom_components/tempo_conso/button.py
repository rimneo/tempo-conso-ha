"""Bouton de déclenchement manuel de l'analyse."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import TempoCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: TempoCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([TempoButton(coordinator)])


class TempoButton(ButtonEntity):
    _attr_has_entity_name = True
    _attr_name = "Analyser maintenant"
    _attr_icon = "mdi:refresh"

    def __init__(self, coordinator: TempoCoordinator) -> None:
        self._coordinator = coordinator
        self._attr_unique_id = f"{coordinator.entry.entry_id}_analyser"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.entry.entry_id)},
            name="Analyse Tempo EDF",
            manufacturer="Custom",
            model="tempo-conso",
        )

    async def async_press(self) -> None:
        await self._coordinator.async_refresh()
