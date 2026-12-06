# Analyse Tempo EDF — Intégration Home Assistant

Intégration HACS qui analyse votre consommation électrique sur le tarif **EDF Tempo** et la compare à un tarif HP/HC alternatif.

## Fonctionnalités

- Analyse de 1 an de consommation horaire via le recorder HA
- Application des tarifs Tempo (Bleu/Blanc/Rouge × HP/HC) avec historique des grilles tarifaires
- Synthèse mensuelle avec détail par couleur
- Comparaison avec un tarif HP/HC configurable
- 7 sensors, 3 entités number (tarif alternatif HP, HC, abonnement) et 1 bouton de déclenchement manuel
- Mise à jour quotidienne automatique à l'heure configurée

## Prérequis

- Home Assistant 2024.11 ou supérieur
- Recorder activé (par défaut)
- Entité de consommation avec statistiques long-terme (ex: `sensor.ch1_energy`)
- [HACS](https://hacs.xyz/) installé

## Installation via HACS

1. HACS → Intégrations → Menu ⋮ → **Dépôts personnalisés**
2. Ajouter `https://github.com/rimNeo/tempo-conso-ha` — catégorie **Intégration**
3. Rechercher **Analyse Tempo EDF** → Installer
4. Redémarrer Home Assistant

## Configuration

Paramètres → Appareils et services → **+ Ajouter une intégration** → *Analyse Tempo EDF*

| Champ | Description | Défaut |
|-------|-------------|--------|
| Entité HA | `sensor.*` avec statistiques long-terme (modifiable ensuite via **Reconfigurer**, par ex. après un renommage) | `sensor.ch1_energy` |
| Jours d'historique | Période d'analyse | 365 |
| Tarif alternatif | Nom affiché | HP/HC |
| Prix HP alternatif | €/kWh TTC | 0.1827 |
| Prix HC alternatif | €/kWh TTC | 0.1409 |
| Abonnement alternatif | €/mois TTC (proratisé aux jours couverts pour les mois partiels) | 18.66 |
| Heure analyse | Heure du cron quotidien | 6 |
| Minute analyse | Minute du cron quotidien | 0 |

## Sensors créés

L'entrée s'affiche sous le titre `Analyse Tempo EDF (<entité source>)`. L'appareil s'appelle `Analyse Tempo EDF` : avec une seconde entrée, HA suffixe les identifiants (`_2`). Les identifiants ci-dessous dépendent aussi de la langue de HA (noms traduits) : adapter `dashboard.yaml` si besoin.

| Entité | Description |
|--------|-------------|
| `sensor.analyse_tempo_edf_consommation_annuelle` | kWh total sur la période |
| `sensor.analyse_tempo_edf_cout_annuel_tempo` | Coût Tempo annuel (€) |
| `sensor.analyse_tempo_edf_cout_annuel_alternatif` | Coût tarif alternatif annuel (€) |
| `sensor.analyse_tempo_edf_economies_vs_alternatif` | Économies Tempo vs alternatif (€) |
| `sensor.analyse_tempo_edf_mois_courant` | Coût mois en cours + attributs détaillés |
| `sensor.analyse_tempo_edf_historique` | Attributs JSON pour graphiques ApexCharts |
| `sensor.analyse_tempo_edf_derniere_mise_a_jour` | Timestamp dernière analyse |
| `button.analyse_tempo_edf_analyser_maintenant` | Déclenche une analyse immédiate |

## Entités number (modifiables)

| Entité | Description |
|--------|-------------|
| `number.analyse_tempo_edf_tarif_alternatif_hp` | Prix HP alternatif (€/kWh) |
| `number.analyse_tempo_edf_tarif_alternatif_hc` | Prix HC alternatif (€/kWh) |
| `number.analyse_tempo_edf_abonnement_alternatif` | Abonnement alternatif (€/mois) |


## Tests

Python 3.13 requis (celui de HA récent) :

```bash
uv venv --python 3.13 .venv && uv pip install --python .venv/bin/python -r requirements_test.txt
.venv/bin/python -m pytest
```

## Dashboard Lovelace (ApexCharts)

Voir `dashboard.yaml` pour un exemple de tableau de bord avec graphiques.
