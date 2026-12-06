"""Tests unitaires de la logique d'analyse (sans Home Assistant)."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from custom_components.tempo_conso import analyser

PARIS = ZoneInfo("Europe/Paris")


def _stats(start: datetime, n: int, step_h: int = 1):
    return [
        {"start": int((start + timedelta(hours=i * step_h)).timestamp() * 1000), "sum": 100 + i * 0.5}
        for i in range(n)
    ]


def test_build_hourly_utilise_le_fuseau_fourni():
    # 2026-03-02 00:00 UTC = 01:00 à Paris (hiver) ; hors fuseau fourni, le processus ne compte pas
    rows = analyser.build_hourly(_stats(datetime(2026, 3, 2, tzinfo=timezone.utc), 3), {}, PARIS)
    assert [r["heure"] for r in rows] == ["01", "02", "03"]
    rows = analyser.build_hourly(_stats(datetime(2026, 3, 2, tzinfo=timezone.utc), 3), {}, ZoneInfo("US/Pacific"))
    assert rows[0]["heure"] == "16" and rows[0]["date"] == "2026-03-01"


def test_trou_dans_les_statistiques_exclu():
    start = datetime(2026, 3, 2, tzinfo=timezone.utc)
    stats = _stats(start, 4)
    del stats[2]  # trou d'une heure entre les lignes 1 et 3
    rows = analyser.build_hourly(stats, {}, PARIS)
    assert rows[1]["consommation_kwh"] == 0.5
    assert rows[2]["consommation_kwh"] is None  # reprise après le trou : non attribuée


def test_abonnement_proratise_et_alt_aussi():
    # 10 jours de données en mars 2026 (31 jours)
    start = datetime(2026, 3, 1, 0, tzinfo=timezone.utc)
    cal = {f"2026-03-{d:02d}": "BLEU" for d in range(1, 12)}
    hourly = analyser.build_hourly(_stats(start, 240), cal, timezone.utc)
    monthly = analyser.build_monthly(hourly)
    mars = monthly[0]
    assert mars["jours"] == 10
    assert mars["abonnement_ttc"] == round(analyser._abo_tempo(datetime(2026, 3, 1).date()) * 10 / 31, 2)
    comp = analyser.build_comparison(hourly, monthly, alt_hp=0.2, alt_hc=0.1, alt_abo=31.0)
    alt = comp[0]
    # deltas de 0,5 kWh : heure creuse (< 6h ou >= 22h) à 0,1, sinon heure pleine à 0,2 ; + 31 € x 10/31
    avec_delta = [r for r in hourly if r["consommation_kwh"] and r["tarif_eur_kwh"] != ""]
    hc = sum(1 for r in avec_delta if int(r["heure"]) < 6 or int(r["heure"]) >= 22)
    hp = len(avec_delta) - hc
    assert alt["alt_total"] == round(0.5 * (hc * 0.1 + hp * 0.2) + 10.0, 2)


def test_heure_sans_couleur_exclue_du_comparatif():
    start = datetime(2026, 3, 1, 0, tzinfo=timezone.utc)
    cal = {"2026-03-01": "BLEU"}  # le 2 mars n'a pas de couleur
    hourly = analyser.build_hourly(_stats(start, 48), cal, timezone.utc)
    monthly = analyser.build_monthly(hourly)
    comp = analyser.build_comparison(hourly, monthly, alt_hp=0.2, alt_hc=0.1, alt_abo=0.0)
    couverts = [r for r in hourly if r["tarif_eur_kwh"] not in (None, "") and r["consommation_kwh"]]
    attendu = sum(
        r["consommation_kwh"] * (0.1 if int(r["heure"]) < 6 or int(r["heure"]) >= 22 else 0.2)
        for r in couverts
    )
    assert comp[0]["alt_total"] == round(attendu, 2)


def test_mois_complet_abonnement_entier():
    start = datetime(2026, 3, 1, 0, tzinfo=timezone.utc)
    cal = {f"2026-03-{d:02d}": "BLEU" for d in range(1, 32)}
    hourly = analyser.build_hourly(_stats(start, 31 * 24), cal, timezone.utc)
    mars = analyser.build_monthly(hourly)[0]
    assert mars["jours"] == 31
    assert mars["abonnement_ttc"] == analyser._abo_tempo(datetime(2026, 3, 1).date())
