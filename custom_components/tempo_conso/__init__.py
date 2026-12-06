"""Intégration Analyse Tempo EDF."""
from __future__ import annotations

import logging

from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_track_time_change

from .coordinator import TempoConfigEntry, TempoCoordinator

_LOGGER = logging.getLogger(__name__)
PLATFORMS = ["sensor", "button", "number"]


async def async_migrate_entry(hass: HomeAssistant, entry: TempoConfigEntry) -> bool:
    """1.1 : entity_id déplacé des options vers data, unique_id posé."""
    if entry.version > 1:
        return False

    if entry.minor_version < 2:
        # L'entité source était modifiable via l'OptionsFlow (clé dans options)
        entity_id = entry.options.get("entity_id", entry.data.get("entity_id"))
        data = {**entry.data, "entity_id": entity_id}
        options = {k: v for k, v in entry.options.items() if k != "entity_id"}
        # unique_id absent ou désaligné de l'entité réelle : le réaligner si libre
        unique_id = entry.unique_id
        if unique_id != entity_id and not any(
            other.unique_id == entity_id and other.entry_id != entry.entry_id
            for other in hass.config_entries.async_entries(entry.domain)
        ):
            unique_id = entity_id
        title = entry.title
        if title == "Analyse Tempo EDF":
            title = f"Analyse Tempo EDF ({entity_id})"
        hass.config_entries.async_update_entry(
            entry,
            data=data,
            options=options,
            unique_id=unique_id,
            title=title,
            minor_version=2,
        )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: TempoConfigEntry) -> bool:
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
