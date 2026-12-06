"""Intégration Analyse Tempo EDF."""
from __future__ import annotations

import logging

from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_track_time_change

from .coordinator import TempoConfigEntry, TempoCoordinator

_LOGGER = logging.getLogger(__name__)
PLATFORMS = ["sensor", "button", "number"]


async def async_setup_entry(hass: HomeAssistant, entry: TempoConfigEntry) -> bool:
    # Migration : les entrées créées avant l'ajout du unique_id n'en ont pas
    if entry.unique_id is None:
        entity_id = entry.data["entity_id"]
        if not any(
            other.unique_id == entity_id
            for other in hass.config_entries.async_entries(entry.domain)
        ):
            hass.config_entries.async_update_entry(entry, unique_id=entity_id)

    coordinator = TempoCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Planification quotidienne à l'heure configurée
    cfg = {**entry.data, **entry.options}
    cron_hour   = cfg.get("cron_hour",   6)
    cron_minute = cfg.get("cron_minute", 0)

    async def _scheduled_refresh(_now) -> None:
        await coordinator.async_request_refresh()

    entry.async_on_unload(
        async_track_time_change(
            hass,
            _scheduled_refresh,
            hour=cron_hour,
            minute=cron_minute,
            second=0,
        )
    )

    async def _async_options_updated(_hass: HomeAssistant, upd_entry: TempoConfigEntry) -> None:
        """Recharge si l'horaire change, sinon relance simplement l'analyse."""
        new = {**upd_entry.data, **upd_entry.options}
        if (new.get("cron_hour", 6), new.get("cron_minute", 0)) != (cron_hour, cron_minute):
            await hass.config_entries.async_reload(upd_entry.entry_id)
        else:
            coordinator.async_update_listeners()
            await coordinator.async_request_refresh()

    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    _LOGGER.info("Analyse Tempo planifiée à %02d:%02d", cron_hour, cron_minute)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: TempoConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    return unload_ok
