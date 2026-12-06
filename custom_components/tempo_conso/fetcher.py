"""Récupération des données via APIs HA internes et Tempo."""
from __future__ import annotations

import logging
from datetime import timedelta

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util.dt import utcnow

from .const import TEMPO_API_URL

_LOGGER = logging.getLogger(__name__)


async def async_fetch_tempo_calendar(hass: HomeAssistant) -> dict[str, str]:
    """Retourne {date_iso: couleur} depuis l'API Tempo."""
    session = async_get_clientsession(hass)
    async with session.get(TEMPO_API_URL, timeout=aiohttp.ClientTimeout(total=15)) as resp:
        resp.raise_for_status()
        data = await resp.json()
    cal = {e["dateJour"]: e["libCouleur"] for e in data}
    _LOGGER.debug("Tempo: %d jours chargés", len(cal))
    return cal


async def async_fetch_ha_statistics(
    hass: HomeAssistant, entity_id: str, history_days: int
) -> list[dict]:
    """Retourne les statistiques horaires HA via le recorder interne."""
    from homeassistant.components.recorder import get_instance
    from homeassistant.components.recorder.statistics import statistics_during_period

    end   = utcnow()
    start = end - timedelta(days=history_days)

    stats_raw = await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        start,
        end,
        {entity_id},
        "hour",
        None,
        {"sum"},
    )

    rows = []
    for row in stats_raw.get(entity_id, []):
        # HA 2024+ retourne des dicts, versions antérieures des StatisticsRow
        if isinstance(row, dict):
            start_ts = row["start"]
            if hasattr(start_ts, "timestamp"):
                start_ms = int(start_ts.timestamp() * 1000)
            else:
                start_ms = int(start_ts * 1000)
            rows.append({
                "start": start_ms,
                "sum":   row.get("sum"),
            })
        else:
            rows.append({
                "start": int(row.start.timestamp() * 1000),
                "sum":   row.sum,
            })
    rows.sort(key=lambda x: x["start"])
    _LOGGER.debug("HA recorder: %d enregistrements", len(rows))
    return rows
