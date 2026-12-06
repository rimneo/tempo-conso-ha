"""Config flow pour Analyse Tempo EDF."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import DOMAIN


def _clamp(value, lo: float, hi: float) -> float:
    """Ramène une valeur existante dans les bornes du schéma."""
    return min(max(float(value), lo), hi)


ENTITY_SELECTOR = selector.EntitySelector(
    selector.EntitySelectorConfig(domain="sensor")
)

STEP_USER_SCHEMA = vol.Schema({
    vol.Required("entity_id",    default="sensor.ch1_energy"): ENTITY_SELECTOR,
    vol.Required("history_days", default=365): vol.All(int, vol.Range(min=30, max=730)),
    vol.Required("alt_nom",      default="HP/HC"): str,
    vol.Required("alt_hp",       default=0.1827): vol.All(vol.Coerce(float), vol.Range(min=0.01, max=1.0)),
    vol.Required("alt_hc",       default=0.1409): vol.All(vol.Coerce(float), vol.Range(min=0.01, max=1.0)),
    vol.Required("alt_abo",      default=18.66):  vol.All(vol.Coerce(float), vol.Range(min=0.0, max=100.0)),
    vol.Required("cron_hour",    default=6):  vol.All(int, vol.Range(min=0, max=23)),
    vol.Required("cron_minute",  default=0):  vol.All(int, vol.Range(min=0, max=59)),
})


class TempoConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Flux de configuration initial."""

    VERSION = 1
    MINOR_VERSION = 2

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            await self.async_set_unique_id(user_input["entity_id"])
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=f"Analyse Tempo EDF ({user_input['entity_id']})",
                data=user_input,
            )
        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_SCHEMA,
        )

    async def async_step_reconfigure(self, user_input=None):
        """Change l'entité source (ex. après un renommage) ; le unique_id suit."""
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            new = user_input["entity_id"]
            if any(
                e.unique_id == new and e.entry_id != entry.entry_id
                for e in self._async_current_entries()
            ):
                return self.async_abort(reason="already_configured")
            self.hass.config_entries.async_update_entry(
                entry,
                unique_id=new,
                data={**entry.data, "entity_id": new},
                title=f"Analyse Tempo EDF ({new})",
            )
            # L'update listener relance l'analyse avec la nouvelle entité
            return self.async_abort(reason="reconfigure_successful")
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema({
                vol.Required("entity_id", default=entry.data["entity_id"]): ENTITY_SELECTOR,
            }),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return TempoOptionsFlow()


class TempoOptionsFlow(config_entries.OptionsFlow):
    """Modification des options (l'entité source reste figée : elle porte le unique_id)."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = {**self.config_entry.data, **self.config_entry.options}
        schema = vol.Schema({
            vol.Required("history_days", default=current.get("history_days", 365)): vol.All(int, vol.Range(min=30, max=730)),
            vol.Required("alt_nom",      default=current.get("alt_nom",      "HP/HC")): str,
            vol.Required("alt_hp",       default=_clamp(current.get("alt_hp", 0.1827), 0.01, 1.0)): vol.All(vol.Coerce(float), vol.Range(min=0.01, max=1.0)),
            vol.Required("alt_hc",       default=_clamp(current.get("alt_hc", 0.1409), 0.01, 1.0)): vol.All(vol.Coerce(float), vol.Range(min=0.01, max=1.0)),
            vol.Required("alt_abo",      default=_clamp(current.get("alt_abo", 18.66), 0.0, 100.0)): vol.All(vol.Coerce(float), vol.Range(min=0.0, max=100.0)),
            vol.Required("cron_hour",    default=current.get("cron_hour",    6)):  vol.All(int, vol.Range(min=0, max=23)),
            vol.Required("cron_minute",  default=current.get("cron_minute",  0)):  vol.All(int, vol.Range(min=0, max=59)),
        })
        return self.async_show_form(step_id="init", data_schema=schema)
