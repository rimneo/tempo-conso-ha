"""Sensors pour Analyse Tempo EDF."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import TempoCoordinator


@dataclass(frozen=True, kw_only=True)
class TempoSensorDescription(SensorEntityDescription):
    value_fn: Callable[[dict], Any] = lambda d: None
    attrs_fn: Callable[[dict], dict] | None = None


SENSORS: list[TempoSensorDescription] = [
    TempoSensorDescription(
        key="annuel_kwh",
        name="Consommation annuelle",
        native_unit_of_measurement="kWh",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:lightning-bolt",
        suggested_display_precision=1,
        value_fn=lambda d: d.get("annuel_kwh"),
    ),
    TempoSensorDescription(
        key="annuel_cout",
        name="Coût annuel Tempo",
        native_unit_of_measurement="EUR",
        icon="mdi:cash",
        suggested_display_precision=2,
        value_fn=lambda d: d.get("annuel_cout"),
    ),
    TempoSensorDescription(
        key="alt_cout",
        name="Coût annuel alternatif",
        native_unit_of_measurement="EUR",
        icon="mdi:cash-minus",
        suggested_display_precision=2,
        value_fn=lambda d: d.get("alt_cout"),
    ),
    TempoSensorDescription(
        key="economies",
        name="Economies vs alternatif",
        native_unit_of_measurement="EUR",
        icon="mdi:piggy-bank",
        suggested_display_precision=2,
        value_fn=lambda d: d.get("economies"),
    ),
    TempoSensorDescription(
        key="mois_courant",
        name="Mois courant",
        native_unit_of_measurement="EUR",
        icon="mdi:calendar-month",
        suggested_display_precision=2,
        value_fn=lambda d: d.get("mois_courant", {}).get("cout_ttc"),
        attrs_fn=lambda d: d.get("mois_courant", {}),
    ),
    TempoSensorDescription(
        key="historique",
        name="Historique",
        icon="mdi:chart-bar",
        value_fn=lambda d: d.get("derniere_maj"),
        attrs_fn=lambda d: d.get("historique", {}),
    ),
    TempoSensorDescription(
        key="derniere_maj",
        name="Derniere mise a jour",
        device_class=SensorDeviceClass.TIMESTAMP,
        icon="mdi:clock-check",
        value_fn=lambda d: d.get("derniere_maj"),
    ),
]


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: TempoCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(TempoSensor(coordinator, desc) for desc in SENSORS)


class TempoSensor(CoordinatorEntity[TempoCoordinator], SensorEntity):
    entity_description: TempoSensorDescription
    _attr_has_entity_name = True

    def __init__(self, coordinator: TempoCoordinator, description: TempoSensorDescription) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.entry.entry_id)},
            name="Analyse Tempo EDF",
            manufacturer="Custom",
            model="tempo-conso",
        )

    @property
    def native_value(self):
        if self.coordinator.data is None:
            return None
        raw = self.entity_description.value_fn(self.coordinator.data)
        # Convertir timestamp ISO en objet datetime pour device_class=timestamp
        if self.entity_description.device_class == SensorDeviceClass.TIMESTAMP and isinstance(raw, str):
            from datetime import datetime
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
