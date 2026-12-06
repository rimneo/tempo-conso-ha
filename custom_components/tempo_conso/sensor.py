"""Sensors pour Analyse Tempo EDF."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import MATCH_ALL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import TempoConfigEntry, TempoCoordinator
from .entity import build_device_info


@dataclass(frozen=True, kw_only=True)
class TempoSensorDescription(SensorEntityDescription):
    value_fn: Callable[[dict], Any] = lambda d: None
    attrs_fn: Callable[[dict], dict] | None = None


SENSORS: list[TempoSensorDescription] = [
    TempoSensorDescription(
        key="annuel_kwh",
        translation_key="annuel_kwh",
        native_unit_of_measurement="kWh",
        device_class=SensorDeviceClass.ENERGY,
        icon="mdi:lightning-bolt",
        suggested_display_precision=1,
        value_fn=lambda d: d.get("annuel_kwh"),
    ),
    TempoSensorDescription(
        key="annuel_cout",
        translation_key="annuel_cout",
        native_unit_of_measurement="EUR",
        device_class=SensorDeviceClass.MONETARY,
        icon="mdi:cash",
        suggested_display_precision=2,
        value_fn=lambda d: d.get("annuel_cout"),
    ),
    TempoSensorDescription(
        key="alt_cout",
        translation_key="alt_cout",
        native_unit_of_measurement="EUR",
        device_class=SensorDeviceClass.MONETARY,
        icon="mdi:cash-minus",
        suggested_display_precision=2,
        value_fn=lambda d: d.get("alt_cout"),
    ),
    TempoSensorDescription(
        key="economies",
        translation_key="economies",
        native_unit_of_measurement="EUR",
        device_class=SensorDeviceClass.MONETARY,
        icon="mdi:piggy-bank",
        suggested_display_precision=2,
        value_fn=lambda d: d.get("economies"),
    ),
    TempoSensorDescription(
        key="mois_courant",
        translation_key="mois_courant",
        native_unit_of_measurement="EUR",
        device_class=SensorDeviceClass.MONETARY,
        icon="mdi:calendar-month",
        suggested_display_precision=2,
        value_fn=lambda d: d.get("mois_courant", {}).get("cout_ttc"),
        attrs_fn=lambda d: d.get("mois_courant", {}),
    ),
    TempoSensorDescription(
        key="historique",
        translation_key="historique",
        icon="mdi:chart-bar",
        value_fn=lambda d: d.get("derniere_maj"),
        attrs_fn=lambda d: d.get("historique", {}),
    ),
    TempoSensorDescription(
        key="derniere_maj",
        translation_key="derniere_maj",
        device_class=SensorDeviceClass.TIMESTAMP,
        icon="mdi:clock-check",
        value_fn=lambda d: d.get("derniere_maj"),
    ),
]


async def async_setup_entry(
    hass: HomeAssistant, entry: TempoConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: TempoCoordinator = entry.runtime_data
    async_add_entities(
        (TempoHistorySensor if desc.key == "historique" else TempoSensor)(coordinator, desc)
        for desc in SENSORS
    )


class TempoSensor(CoordinatorEntity[TempoCoordinator], SensorEntity):
    entity_description: TempoSensorDescription
    _attr_has_entity_name = True

    def __init__(self, coordinator: TempoCoordinator, description: TempoSensorDescription) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{description.key}"
        self._attr_device_info = build_device_info(coordinator.config_entry)

    @property
    def available(self) -> bool:
        """Garde les dernières données valides pendant une panne passagère."""
        return self.coordinator.data is not None

    @property
    def native_value(self):
        if self.coordinator.data is None:
            return None
        raw = self.entity_description.value_fn(self.coordinator.data)
        # Convertir timestamp ISO en objet datetime pour device_class=timestamp
        if self.entity_description.device_class == SensorDeviceClass.TIMESTAMP and isinstance(raw, str):
            try:
                return datetime.fromisoformat(raw)
            except ValueError:
                return None
        return raw

    @property
    def extra_state_attributes(self) -> dict | None:
        if self.coordinator.data is None or self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(self.coordinator.data)


class TempoHistorySensor(TempoSensor):
    """Attributs volumineux (> 16 Ko possible) : exclus de l'historique du recorder."""

    _unrecorded_attributes = frozenset({MATCH_ALL})
