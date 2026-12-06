"""DataUpdateCoordinator pour l'analyse Tempo."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN
from . import analyser, fetcher

_LOGGER = logging.getLogger(__name__)


TempoConfigEntry = ConfigEntry["TempoCoordinator"]


class TempoCoordinator(DataUpdateCoordinator):
    """Coordonnateur principal — pas de rafraîchissement automatique (géré via scheduler)."""

    def __init__(self, hass: HomeAssistant, entry: TempoConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=None,
        )

    async def _async_update_data(self) -> dict:
        cfg = {**self.config_entry.data, **self.config_entry.options}
        try:
            cal   = await fetcher.async_fetch_tempo_calendar(self.hass)
            stats = await fetcher.async_fetch_ha_statistics(
                self.hass,
                cfg["entity_id"],
                cfg.get("history_days", 365),
            )
            hourly     = analyser.build_hourly(stats, cal)
            monthly    = analyser.build_monthly(hourly)
            comparison = analyser.build_comparison(
                hourly, monthly,
                alt_hp=cfg.get("alt_hp",  0.1827),
                alt_hc=cfg.get("alt_hc",  0.1409),
                alt_abo=cfg.get("alt_abo", 18.66),
            )
            summary = analyser.extract_summary(
                monthly, comparison,
                alt_nom=cfg.get("alt_nom", "HP/HC"),
            )
            _LOGGER.info("Analyse Tempo terminée — %d mois", len(monthly) - 1)
            return summary

        except Exception as exc:
            raise UpdateFailed(f"Erreur analyse Tempo: {exc}") from exc
