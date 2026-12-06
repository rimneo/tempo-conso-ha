"""Intégration Analyse Tempo EDF."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_track_time_change

from .const import DOMAIN
from .coordinator import TempoCoordinator

_LOGGER = logging.getLogger(__name__)
PLATFORMS = ["sensor", "button", "number"]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    coordinator = TempoCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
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

    async def _async_options_updated(_hass: HomeAssistant, upd_entry: ConfigEntry) -> None:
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


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok
