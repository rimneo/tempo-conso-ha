"""Éléments communs aux entités Analyse Tempo EDF."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo

from .const import DOMAIN
from .coordinator import TempoConfigEntry


def build_device_info(entry: TempoConfigEntry) -> DeviceInfo:
    """Device unique par entrée de configuration."""
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name="Analyse Tempo EDF",
        manufacturer="Custom",
        model="tempo-conso",
    )
