"""Entités number éditables pour les paramètres du tarif alternatif."""
from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.number import (
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import TempoCoordinator


@dataclass(frozen=True, kw_only=True)
class TempoNumberDescription(NumberEntityDescription):
    config_key: str
    default: float = 0.0


NUMBER_TYPES: list[TempoNumberDescription] = [
    TempoNumberDescription(
        key="alt_hp",
        config_key="alt_hp",
        name="Tarif alternatif HP",
        native_unit_of_measurement="€/kWh",
        native_min_value=0.01,
        native_max_value=1.0,
        native_step=0.0001,
        mode=NumberMode.BOX,
        icon="mdi:currency-eur",
        default=0.1827,
    ),
    TempoNumberDescription(
        key="alt_hc",
        config_key="alt_hc",
        name="Tarif alternatif HC",
        native_unit_of_measurement="€/kWh",
        native_min_value=0.01,
        native_max_value=1.0,
        native_step=0.0001,
        mode=NumberMode.BOX,
        icon="mdi:currency-eur",
        default=0.1409,
    ),
    TempoNumberDescription(
        key="alt_abo",
        config_key="alt_abo",
        name="Abonnement alternatif",
        native_unit_of_measurement="€/mois",
        native_min_value=0.0,
        native_max_value=100.0,
        native_step=0.01,
        mode=NumberMode.BOX,
        icon="mdi:calendar-month",
        default=18.66,
    ),
]


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: TempoCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(TempoNumber(coordinator, desc) for desc in NUMBER_TYPES)


class TempoNumber(NumberEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, coordinator: TempoCoordinator, description: TempoNumberDescription) -> None:
        self._coordinator = coordinator
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.entry.entry_id)},
            name="Analyse Tempo EDF",
            manufacturer="Custom",
            model="tempo-conso",
        )

    @property
    def native_value(self) -> float:
        cfg = {**self._coordinator.entry.data, **self._coordinator.entry.options}
        return cfg.get(self.entity_description.config_key, self.entity_description.default)

    async def async_added_to_hass(self) -> None:
        """Suit le coordinator pour refléter aussi les options modifiées via l'OptionsFlow."""
        self.async_on_remove(
            self._coordinator.async_add_listener(self.async_write_ha_state)
        )

    async def async_set_native_value(self, value: float) -> None:
        """Sauvegarde la nouvelle valeur ; le listener d'options relance l'analyse."""
        new_options = {
            **self._coordinator.entry.data,
            **self._coordinator.entry.options,
            self.entity_description.config_key: value,
        }
        self.hass.config_entries.async_update_entry(
            self._coordinator.entry, options=new_options
        )
        self.async_write_ha_state()
