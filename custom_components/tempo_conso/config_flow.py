"""Config flow pour Analyse Tempo EDF."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback

from .const import DOMAIN

STEP_USER_SCHEMA = vol.Schema({
    vol.Required("entity_id",    default="sensor.ch1_energy"): str,
    vol.Required("history_days", default=365): vol.All(int, vol.Range(min=30, max=730)),
    vol.Required("puissance_kva",default=9):   vol.All(int, vol.Range(min=3, max=36)),
    vol.Required("alt_nom",      default="HP/HC"): str,
    vol.Required("alt_hp",       default=0.1827): vol.Coerce(float),
    vol.Required("alt_hc",       default=0.1409): vol.Coerce(float),
    vol.Required("alt_abo",      default=18.66):  vol.Coerce(float),
    vol.Required("cron_hour",    default=6):  vol.All(int, vol.Range(min=0, max=23)),
    vol.Required("cron_minute",  default=0):  vol.All(int, vol.Range(min=0, max=59)),
})


class TempoConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Flux de configuration initial."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            return self.async_create_entry(
                title="Analyse Tempo EDF",
                data=user_input,
            )
        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_SCHEMA,
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return TempoOptionsFlow(config_entry)


class TempoOptionsFlow(config_entries.OptionsFlow):
    """Modification des options après installation."""

    def __init__(self, config_entry):
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = self.config_entry.data
        schema = vol.Schema({
            vol.Required("entity_id",    default=current.get("entity_id",    "sensor.ch1_energy")): str,
            vol.Required("history_days", default=current.get("history_days", 365)): vol.All(int, vol.Range(min=30, max=730)),
            vol.Required("puissance_kva",default=current.get("puissance_kva",9)):   vol.All(int, vol.Range(min=3, max=36)),
            vol.Required("alt_nom",      default=current.get("alt_nom",      "HP/HC")): str,
            vol.Required("alt_hp",       default=current.get("alt_hp",       0.1827)): vol.Coerce(float),
            vol.Required("alt_hc",       default=current.get("alt_hc",       0.1409)): vol.Coerce(float),
            vol.Required("alt_abo",      default=current.get("alt_abo",      18.66)):  vol.Coerce(float),
            vol.Required("cron_hour",    default=current.get("cron_hour",    6)):  vol.All(int, vol.Range(min=0, max=23)),
            vol.Required("cron_minute",  default=current.get("cron_minute",  0)):  vol.All(int, vol.Range(min=0, max=59)),
        })
        return self.async_show_form(step_id="init", data_schema=schema)
