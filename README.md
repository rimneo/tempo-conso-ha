# Analyse Tempo EDF — Intégration Home Assistant

Intégration HACS qui analyse votre consommation électrique sur le tarif **EDF Tempo** et la compare à un tarif HP/HC alternatif.

## Fonctionnalités

- Analyse de 1 an de consommation horaire via le recorder HA
- Application des tarifs Tempo (Bleu/Blanc/Rouge × HP/HC) avec historique des grilles tarifaires
- Synthèse mensuelle avec détail par couleur
- Comparaison avec un tarif HP/HC configurable
- 7 sensors + 1 bouton de déclenchement manuel
- Mise à jour quotidienne automatique à l'heure configurée

## Prérequis

- Home Assistant 2023.3 ou supérieur
- Recorder activé (par défaut)
- Entité de consommation avec statistiques long-terme (ex: `sensor.ch1_energy`)
- [HACS](https://hacs.xyz/) installé

## Installation via HACS

1. HACS → Intégrations → Menu ⋮ → **Dépôts personnalisés**
2. Ajouter `https://github.com/VOTRE_REPO/tempo-conso-ha` — catégorie **Intégration**
3. Rechercher **Analyse Tempo EDF** → Installer
4. Redémarrer Home Assistant

## Configuration

Paramètres → Appareils et services → **+ Ajouter une intégration** → *Analyse Tempo EDF*

| Champ | Description | Défaut |
|-------|-------------|--------|
| Entité HA | `sensor.*` avec statistiques long-terme | `sensor.ch1_energy` |
| Jours d'historique | Période d'analyse | 365 |
| Puissance souscrite | kVA | 9 |
| Tarif alternatif | Nom affiché | HP/HC |
| Prix HP alternatif | €/kWh TTC | 0.1827 |
| Prix HC alternatif | €/kWh TTC | 0.1409 |
| Abonnement alternatif | €/mois TTC | 18.66 |
| Heure analyse | Heure du cron quotidien | 6 |
| Minute analyse | Minute du cron quotidien | 0 |

## Sensors créés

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

## Dashboard Lovelace (ApexCharts)

Voir `dashboard_example.yaml` pour un exemple de tableau de bord avec graphiques.
