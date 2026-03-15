"""Constants for Analyse Tempo EDF."""
from datetime import date

DOMAIN = "tempo_conso"
TEMPO_API_URL = "https://www.api-couleur-tempo.fr/api/joursTempo"

COULEURS = ["bleu", "blanc", "rouge"]
PLAGES   = ["hp", "hc"]

ABONNEMENT_TEMPO = [
    # (date_debut, date_fin, €/mois TTC)
    (date(2025,  3,  1), date(2025,  7, 31), 16.18),
    (date(2025,  8,  1), date(2026,  1, 31), 18.33),
    (date(2026,  2,  1), date(2099, 12, 31), 19.49),
]

TARIFS_TEMPO = [
    {
        "debut": date(2024,  2,  1), "fin": date(2025,  1, 31),
        "Bleu":  {"HP": 0.1609, "HC": 0.1296},
        "Blanc": {"HP": 0.1894, "HC": 0.1486},
        "Rouge": {"HP": 0.7562, "HC": 0.1568},
    },
    {
        "debut": date(2025,  2,  1), "fin": date(2025,  7, 31),
        "Bleu":  {"HP": 0.1552, "HC": 0.1288},
        "Blanc": {"HP": 0.1792, "HC": 0.1447},
        "Rouge": {"HP": 0.6586, "HC": 0.1518},
    },
    {
        "debut": date(2025,  8,  1), "fin": date(2026,  1, 31),
        "Bleu":  {"HP": 0.1494, "HC": 0.1232},
        "Blanc": {"HP": 0.1730, "HC": 0.1391},
        "Rouge": {"HP": 0.6468, "HC": 0.1460},
    },
    {
        "debut": date(2026,  2,  1), "fin": date(2099, 12, 31),
        "Bleu":  {"HP": 0.1612, "HC": 0.1325},
        "Blanc": {"HP": 0.1871, "HC": 0.1499},
        "Rouge": {"HP": 0.7060, "HC": 0.1575},
    },
]
