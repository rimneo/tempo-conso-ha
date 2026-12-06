"""DataUpdateCoordinator pour l'analyse Tempo."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from homeassistant.util import dt as dt_util

from .const import DOMAIN
from . import analyser, fetcher

_LOGGER = logging.getLogger(__name__)

# Délai avant nouvel essai après un échec de l'analyse planifiée
RETRY_DELAY = timedelta(minutes=30)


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
        self._cancel_retry: CALLBACK_TYPE | None = None
        entry.async_on_unload(self._clear_retry)

    def _clear_retry(self) -> None:
        if self._cancel_retry is not None:
            self._cancel_retry()
            self._cancel_retry = None

    async def _async_retry(self, _now: datetime) -> None:
        self._cancel_retry = None
        await self.async_request_refresh()

    async def _async_update_data(self) -> dict:
        self._clear_retry()
        cfg = {**self.config_entry.data, **self.config_entry.options}
        try:
            cal   = await fetcher.async_fetch_tempo_calendar(self.hass)
            stats = await fetcher.async_fetch_ha_statistics(
                self.hass,
                cfg["entity_id"],
                cfg.get("history_days", 365),
            )
            if not stats:
                raise UpdateFailed(
                    f"Aucune statistique long terme pour {cfg['entity_id']} "
                    "(entité renommée ? utiliser Reconfigurer)"
                )
            # Fuseau de HA (et non celui du processus) pour les heures HP/HC et le jour Tempo
            hourly     = analyser.build_hourly(stats, cal, dt_util.get_default_time_zone())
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
            if self.data is not None:
                # Données déjà présentes : nouvel essai au lieu d'attendre le prochain créneau
                self._cancel_retry = async_call_later(self.hass, RETRY_DELAY, self._async_retry)
            raise UpdateFailed(f"Erreur analyse Tempo: {exc}") from exc
