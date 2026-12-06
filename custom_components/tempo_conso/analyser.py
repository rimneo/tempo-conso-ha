"""Logique d'analyse Tempo (sans dépendance au module config)."""
import calendar
import logging
from collections import defaultdict
from datetime import datetime, timezone, date, timedelta, tzinfo

from .const import TARIFS_TEMPO, ABONNEMENT_TEMPO, COULEURS, PLAGES

_LOGGER = logging.getLogger(__name__)


def _jours_mois(mois: str) -> int:
    return calendar.monthrange(int(mois[:4]), int(mois[5:7]))[1]


def _plage(heure: int) -> str:
    return "HC" if (heure < 6 or heure >= 22) else "HP"


def _couleur_tempo(cal: dict, d: date, heure: int) -> str | None:
    ref = d if heure >= 6 else d - timedelta(days=1)
    return cal.get(ref.isoformat())


def _tarif_tempo(d: date, couleur: str, plage: str) -> float | None:
    for t in TARIFS_TEMPO:
        if t["debut"] <= d <= t["fin"]:
            titre = couleur.capitalize()
            return t.get(titre, {}).get(plage)
    return None


def _abo_tempo(d: date) -> float:
    for debut, fin, eur in ABONNEMENT_TEMPO:
        if debut <= d <= fin:
            return eur
    # Hors table : tarif le plus proche (premier avant la table, dernier après)
    idx = 0 if d < ABONNEMENT_TEMPO[0][0] else -1
    return ABONNEMENT_TEMPO[idx][2]


def build_hourly(stats: list[dict], cal: dict, tz: tzinfo | None = None) -> list[dict]:
    """tz : fuseau de HA (heures locales HP/HC et jour Tempo) ; défaut = fuseau du processus."""
    rows = []
    trous = sans_tarif = 0
    for i, s in enumerate(stats):
        ts    = datetime.fromtimestamp(s["start"] / 1000, tz=timezone.utc).astimezone(tz)
        d     = ts.date()
        h     = ts.hour
        s_val = s.get("sum")

        if i > 0 and s_val is not None and stats[i - 1].get("sum") is not None:
            if s["start"] - stats[i - 1]["start"] != 3_600_000:
                # Trou dans les statistiques : delta non attribuable à une seule heure
                trous += 1
                delta = None
            else:
                delta = round(s_val - stats[i - 1]["sum"], 4)
                delta = None if delta < 0 else delta
        else:
            delta = None

        couleur = _couleur_tempo(cal, d, h)
        plage   = _plage(h)
        tarif   = _tarif_tempo(d, couleur, plage) if couleur else None
        cout    = round(delta * tarif, 5) if (delta is not None and tarif is not None) else None
        if delta is not None and tarif is None:
            sans_tarif += 1

        rows.append({
            "datetime":         ts.strftime("%Y-%m-%d %H:%M"),
            "date":             d.isoformat(),
            "heure":            f"{h:02d}",
            "consommation_kwh": delta,
            "index_kwh":        round(s_val, 4) if s_val is not None else None,
            "couleur_tempo":    couleur or "",
            "plage":            plage,
            "tarif_eur_kwh":    tarif or "",
            "cout_ttc_eur":     cout or "",
        })
    if trous:
        _LOGGER.warning("%d trou(s) dans les statistiques : heures de reprise exclues", trous)
    if sans_tarif:
        _LOGGER.warning("%d heure(s) sans couleur Tempo : exclues du coût Tempo", sans_tarif)
    return rows


def build_monthly(hourly: list[dict]) -> list[dict]:
    agg = defaultdict(lambda: {
        **{f"kwh_{c}_{p}":  0.0 for c in COULEURS for p in PLAGES},
        **{f"cout_{c}_{p}": 0.0 for c in COULEURS for p in PLAGES},
        "kwh_total": 0.0,
        "cout_conso": 0.0,
    })

    heures = defaultdict(int)
    for row in hourly:
        mois    = row["date"][:7]
        heures[mois] += 1
        conso   = row["consommation_kwh"]
        cout    = row["cout_ttc_eur"]
        couleur = row["couleur_tempo"].lower()
        plage   = row["plage"].lower()

        if conso not in (None, "") and float(conso) >= 0:
            v = float(conso)
            agg[mois]["kwh_total"] += v
            k = f"kwh_{couleur}_{plage}"
            if k in agg[mois]:
                agg[mois][k] += v

        if cout not in (None, ""):
            v = float(cout)
            agg[mois]["cout_conso"] += v
            k = f"cout_{couleur}_{plage}"
            if k in agg[mois]:
                agg[mois][k] += v

    result, totals = [], defaultdict(float)

    for mois in sorted(agg.keys()):
        m   = agg[mois]
        d   = date(int(mois[:4]), int(mois[5:7]), 1)
        n_jours = round(heures[mois] / 24, 2)
        # Abonnement proratisé aux heures couvertes (mois partiels en début/fin de fenêtre)
        abo = round(_abo_tempo(d) * n_jours / _jours_mois(mois), 2)
        conso_ttc  = round(m["cout_conso"], 2)
        total_mois = round(conso_ttc + abo, 2)

        row = {"mois": mois, "jours": n_jours, "kwh_total": round(m["kwh_total"], 2)}
        for c in COULEURS:
            for p in PLAGES:
                row[f"kwh_{c}_{p}"]  = round(m[f"kwh_{c}_{p}"], 2)
                row[f"cout_{c}_{p}"] = round(m[f"cout_{c}_{p}"], 2)
        row.update({"cout_conso_ttc": conso_ttc, "abonnement_ttc": abo, "total_ttc": total_mois})
        result.append(row)

        for k, v in row.items():
            if k != "mois" and isinstance(v, (int, float)):
                totals[k] += v

    result.append({"mois": "TOTAL", **{k: round(v, 2) for k, v in totals.items()}})
    return result


def build_comparison(hourly: list[dict], monthly: list[dict],
                     alt_hp: float, alt_hc: float, alt_abo: float) -> list[dict]:
    alt_monthly = defaultdict(float)
    for row in hourly:
        conso = row["consommation_kwh"]
        if conso in (None, "") or float(conso) < 0:
            continue
        if row["tarif_eur_kwh"] in (None, ""):
            continue  # heure sans couleur Tempo : exclue aussi de l'alternatif (comparaison à périmètre égal)
        h    = int(row["heure"])
        prix = alt_hc if (h < 6 or h >= 22) else alt_hp
        alt_monthly[row["date"][:7]] += float(conso) * prix

    result = []
    for r in monthly:
        if r["mois"] == "TOTAL":
            continue
        mois      = r["mois"]
        tempo_ttc = r["total_ttc"]
        alt_conso = round(alt_monthly.get(mois, 0), 2)
        alt_total = round(alt_conso + alt_abo * r["jours"] / _jours_mois(mois), 2)
        gain      = round(alt_total - tempo_ttc, 2)

        result.append({
            "mois":        mois,
            "kwh_total":   r["kwh_total"],
            "tempo_total": tempo_ttc,
            "alt_total":   alt_total,
            "gain_eur":    gain,
            "gain_pct":    round(gain / alt_total * 100, 1) if alt_total else 0,
        })

    def s(k): return round(sum(r[k] for r in result), 2)
    alt_sum  = s("alt_total")
    gain_sum = s("gain_eur")
    result.append({
        "mois":        "TOTAL",
        "kwh_total":   s("kwh_total"),
        "tempo_total": s("tempo_total"),
        "alt_total":   alt_sum,
        "gain_eur":    gain_sum,
        "gain_pct":    round(gain_sum / alt_sum * 100, 1) if alt_sum else 0,
    })
    return result


def extract_summary(monthly: list[dict], comparison: list[dict],
                    alt_nom: str) -> dict:
    """Extrait un dict plat de toutes les valeurs publiées dans les sensors."""
    now_iso = datetime.now().astimezone().isoformat(timespec="seconds")

    total = next((r for r in monthly    if r["mois"] == "TOTAL"), {})
    ctot  = next((r for r in comparison if r["mois"] == "TOTAL"), {})

    mois_data  = [r for r in monthly    if r["mois"] != "TOTAL"]
    comp_data  = [r for r in comparison if r["mois"] != "TOTAL"]
    comp_map   = {r["mois"]: r for r in comp_data}

    cur = mois_data[-1] if mois_data else {}

    hist = {
        "months":       [r["mois"]          for r in mois_data],
        "kwh_total":    [r["kwh_total"]      for r in mois_data],
        "kwh_bleu_hp":  [r.get("kwh_bleu_hp",  0) for r in mois_data],
        "kwh_bleu_hc":  [r.get("kwh_bleu_hc",  0) for r in mois_data],
        "kwh_blanc_hp": [r.get("kwh_blanc_hp", 0) for r in mois_data],
        "kwh_blanc_hc": [r.get("kwh_blanc_hc", 0) for r in mois_data],
        "kwh_rouge_hp": [r.get("kwh_rouge_hp", 0) for r in mois_data],
        "kwh_rouge_hc": [r.get("kwh_rouge_hc", 0) for r in mois_data],
        "cout_tempo":   [r["total_ttc"]      for r in mois_data],
        "cout_alt":     [comp_map.get(r["mois"], {}).get("alt_total", 0) for r in mois_data],
        "gain_eur":     [comp_map.get(r["mois"], {}).get("gain_eur",  0) for r in mois_data],
    }

    return {
        "annuel_kwh":   total.get("kwh_total", 0),
        "annuel_cout":  total.get("total_ttc", 0),
        "alt_cout":     ctot.get("alt_total",  0),
        "economies":    ctot.get("gain_eur",   0),
        "alt_nom":      alt_nom,
        "mois_courant": {
            "mois":       cur.get("mois", ""),
            "kwh_total":  cur.get("kwh_total", 0),
            "cout_ttc":   cur.get("total_ttc", 0),
            "bleu_kwh":   round(cur.get("kwh_bleu_hp", 0) + cur.get("kwh_bleu_hc", 0), 2),
            "blanc_kwh":  round(cur.get("kwh_blanc_hp", 0) + cur.get("kwh_blanc_hc", 0), 2),
            "rouge_kwh":  round(cur.get("kwh_rouge_hp", 0) + cur.get("kwh_rouge_hc", 0), 2),
            "bleu_cout":  round(cur.get("cout_bleu_hp", 0) + cur.get("cout_bleu_hc", 0), 2),
            "blanc_cout": round(cur.get("cout_blanc_hp", 0) + cur.get("cout_blanc_hc", 0), 2),
            "rouge_cout": round(cur.get("cout_rouge_hp", 0) + cur.get("cout_rouge_hc", 0), 2),
        },
        "historique":   hist,
        "derniere_maj": now_iso,
    }
