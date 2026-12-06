from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.tempo_conso.const import DOMAIN

ENTITY = "sensor.ch1_energy"
DATA = {
    "entity_id": ENTITY, "history_days": 365, "alt_nom": "HP/HC",
    "alt_hp": 0.1827, "alt_hc": 0.1409, "alt_abo": 18.66,
    "cron_hour": 6, "cron_minute": 0,
}


def _stats():
    start = datetime(2026, 3, 2, 0, tzinfo=timezone.utc)
    return [
        {"start": int((start + timedelta(hours=i)).timestamp() * 1000), "sum": 100 + i * 0.5}
        for i in range(72)
    ]


def _cal():
    return {f"2026-03-{d:02d}": "BLEU" for d in range(1, 6)}


@pytest.fixture
def fetch():
    with patch("custom_components.tempo_conso.fetcher.async_fetch_tempo_calendar",
               AsyncMock(return_value=_cal())) as c, \
         patch("custom_components.tempo_conso.fetcher.async_fetch_ha_statistics",
               AsyncMock(return_value=_stats())) as s, \
         patch("custom_components.tempo_conso.config_flow._has_statistics",
               AsyncMock(return_value=True)) as h:
        yield c, s, h


async def _setup(hass, **kw):
    entry = MockConfigEntry(domain=DOMAIN, data=DATA, title="Analyse Tempo EDF (sensor.ch1_energy)",
                            unique_id=ENTITY, version=1, minor_version=2, **kw)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_config_flow_and_duplicate(hass: HomeAssistant, fetch):
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert r["type"] == FlowResultType.FORM
    r = await hass.config_entries.flow.async_configure(r["flow_id"], DATA)
    assert r["type"] == FlowResultType.CREATE_ENTRY
    assert r["title"] == f"Analyse Tempo EDF ({ENTITY})"
    entry = r["result"]
    assert entry.unique_id == ENTITY and entry.minor_version == 2
    await hass.async_block_till_done()
    r2 = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    r2 = await hass.config_entries.flow.async_configure(r2["flow_id"], DATA)
    assert r2["type"] == FlowResultType.ABORT and r2["reason"] == "already_configured"


async def test_setup_entities(hass: HomeAssistant, fetch):
    entry = await _setup(hass)
    states = hass.states.async_all()
    ids = sorted(s.entity_id for s in states if s.entity_id.split(".")[1].startswith("analyse_tempo_edf"))
    print("\nENTITIES:", *ids, sep="\n  ")
    assert len([i for i in ids if i.startswith("sensor.")]) == 7
    assert len([i for i in ids if i.startswith("number.")]) == 3
    assert len([i for i in ids if i.startswith("button.")]) == 1
    for s in states:
        if s.entity_id.startswith("sensor.analyse_tempo"):
            print(s.entity_id, s.state, s.attributes.get("device_class"), s.attributes.get("unit_of_measurement"))
            assert s.state not in ("unavailable", "unknown")
    from homeassistant.helpers import device_registry as dr
    dev = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, entry.entry_id)})
    assert dev.name == "Analyse Tempo EDF"


async def test_number_set_triggers_refresh(hass: HomeAssistant, fetch):
    entry = await _setup(hass)
    _, stats, _ = fetch
    n = stats.await_count
    nid = next(s.entity_id for s in hass.states.async_all() if s.entity_id.startswith("number.") and s.entity_id.endswith("_peak_price") and "off_peak" not in s.entity_id)
    await hass.services.async_call("number", "set_value", {"entity_id": nid, "value": 0.2}, blocking=True)
    await hass.async_block_till_done()
    assert entry.options["alt_hp"] == 0.2
    assert float(hass.states.get(nid).state) == 0.2
    assert stats.await_count == n + 1


async def test_button_refresh(hass: HomeAssistant, fetch):
    await _setup(hass)
    _, stats, _ = fetch
    n = stats.await_count
    bid = next(s.entity_id for s in hass.states.async_all() if s.entity_id.startswith("button."))
    await hass.services.async_call("button", "press", {"entity_id": bid}, blocking=True)
    assert stats.await_count == n + 1


async def test_options_flow(hass: HomeAssistant, fetch):
    entry = await _setup(hass)
    r = await hass.config_entries.options.async_init(entry.entry_id)
    assert r["type"] == FlowResultType.FORM
    assert "entity_id" not in [str(k) for k in r["data_schema"].schema]
    new = {k: v for k, v in DATA.items() if k != "entity_id"} | {"alt_hp": 0.25}
    r = await hass.config_entries.options.async_configure(r["flow_id"], new)
    assert r["type"] == FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options["alt_hp"] == 0.25
    assert entry.data["entity_id"] == ENTITY


async def test_options_cron_change_reloads(hass: HomeAssistant, fetch):
    entry = await _setup(hass)
    hass.config_entries.async_update_entry(entry, options={"cron_hour": 7})
    await hass.async_block_till_done()
    assert entry.state is config_entries.ConfigEntryState.LOADED


async def test_migration_from_old_entry(hass: HomeAssistant, fetch):
    entry = MockConfigEntry(
        domain=DOMAIN, data=DATA, title="Analyse Tempo EDF", unique_id=None,
        options={"entity_id": "sensor.autre", "alt_hp": 0.2}, version=1, minor_version=1)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.minor_version == 2
    assert entry.data["entity_id"] == "sensor.autre"
    assert "entity_id" not in entry.options and entry.options["alt_hp"] == 0.2
    assert entry.unique_id == "sensor.autre"
    assert entry.title == "Analyse Tempo EDF (sensor.autre)"
    assert entry.state is config_entries.ConfigEntryState.LOADED


async def test_migration_duplicate_keeps_unique_id_free(hass: HomeAssistant, fetch):
    a = MockConfigEntry(domain=DOMAIN, data=DATA, unique_id=ENTITY, version=1, minor_version=2, title="A")
    a.add_to_hass(hass)
    b = MockConfigEntry(domain=DOMAIN, data=DATA, unique_id=None, version=1, minor_version=1, title="B")
    b.add_to_hass(hass)
    assert await hass.config_entries.async_setup(a.entry_id)
    await hass.async_block_till_done()
    await hass.async_block_till_done()
    assert b.unique_id is None and b.minor_version == 2


async def test_unload(hass: HomeAssistant, fetch):
    entry = await _setup(hass)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is config_entries.ConfigEntryState.NOT_LOADED


async def test_reconfigure_changes_entity(hass: HomeAssistant, fetch):
    entry = await _setup(hass)
    r = await entry.start_reconfigure_flow(hass)
    assert r["type"] == FlowResultType.FORM and r["step_id"] == "reconfigure"
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"entity_id": "sensor.nouveau"})
    assert r["type"] == FlowResultType.ABORT and r["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert entry.unique_id == "sensor.nouveau"
    assert entry.data["entity_id"] == "sensor.nouveau"
    fetch[1].assert_awaited_with(hass, "sensor.nouveau", 365)


async def test_empty_statistics_fail_setup(hass: HomeAssistant, fetch):
    fetch[1].return_value = []
    entry = MockConfigEntry(domain=DOMAIN, data=DATA, unique_id=ENTITY, version=1, minor_version=2)
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is config_entries.ConfigEntryState.SETUP_RETRY


async def test_failure_after_success_retries(hass: HomeAssistant, fetch):
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    entry = await _setup(hass)
    coordinator = entry.runtime_data
    fetch[1].side_effect = RuntimeError("recorder indisponible")
    await coordinator.async_refresh()
    assert not coordinator.last_update_success
    fetch[1].side_effect = None
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=31))
    await hass.async_block_till_done()
    assert coordinator.last_update_success


async def test_config_flow_no_statistics(hass: HomeAssistant, fetch):
    fetch[2].return_value = False
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    r = await hass.config_entries.flow.async_configure(r["flow_id"], DATA)
    assert r["type"] == FlowResultType.FORM and r["errors"] == {"entity_id": "no_statistics"}


async def test_reconfigure_from_setup_retry_reloads(hass: HomeAssistant, fetch):
    fetch[1].return_value = []
    entry = MockConfigEntry(domain=DOMAIN, data=DATA, unique_id=ENTITY, version=1, minor_version=2)
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is config_entries.ConfigEntryState.SETUP_RETRY
    fetch[1].return_value = _stats()
    r = await entry.start_reconfigure_flow(hass)
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"entity_id": "sensor.nouveau"})
    assert r["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert entry.state is config_entries.ConfigEntryState.LOADED


async def test_reconfigure_no_statistics(hass: HomeAssistant, fetch):
    entry = await _setup(hass)
    fetch[2].return_value = False
    r = await entry.start_reconfigure_flow(hass)
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"entity_id": "sensor.vide"})
    assert r["type"] == FlowResultType.FORM and r["errors"] == {"entity_id": "no_statistics"}
    assert entry.unique_id == ENTITY


async def test_sensors_keep_data_after_failed_refresh(hass: HomeAssistant, fetch):
    entry = await _setup(hass)
    fetch[1].side_effect = RuntimeError("panne")
    await entry.runtime_data.async_refresh()
    assert not entry.runtime_data.last_update_success
    state = hass.states.get("sensor.analyse_tempo_edf_annual_consumption")
    assert state is not None and state.state != "unavailable"


async def test_retry_cancelled_on_unload(hass: HomeAssistant, fetch):
    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed

    entry = await _setup(hass)
    fetch[1].side_effect = RuntimeError("panne")
    await entry.runtime_data.async_refresh()
    calls = fetch[1].await_count
    assert await hass.config_entries.async_unload(entry.entry_id)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=31))
    await hass.async_block_till_done()
    assert fetch[1].await_count == calls
