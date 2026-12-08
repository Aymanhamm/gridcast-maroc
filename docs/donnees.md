# Données — sources, inspection et nettoyage

## 1. Sources

| Source | Accès | Licence |
|---|---|---|
| Power Consumption of Tetouan City (UCI 849) | `ucimlrepo.fetch_ucirepo(id=849)` | CC BY 4.0 |
| High-Resolution Load Dataset from Smart Meters Across Various Cities in Morocco (UCI 1158) | zip `https://archive.ics.uci.edu/static/public/1158/high-resolution+load+dataset+from+smart+meters+across+various+cities+in+morocco.zip` → `Data Morocco.xlsx` | CC BY 4.0 |
| Open-Meteo (archive) | `https://archive-api.open-meteo.com/v1/archive`, sans clé | CC BY 4.0 |

Remarque : le lien de téléchargement UCI 1158 contient « high**-**resolution » (avec tiret) ;
la variante sans tiret renvoie 404.

## 2. Inspection (faite avant d'écrire le parsing)

### Tétouan (UCI 849)
- 52 416 lignes au pas de 10 min, du 01/01/2017 00:00 au **30/12/2017 23:50** (le 31/12 manque).
- Colonnes : `DateTime` (format `M/D/YYYY H:MM`), `Temperature`, `Humidity`, `Wind Speed`,
  `general diffuse flows`, `diffuse flows`, `Zone 1 Power Consumption` (Quads),
  `Zone 2  Power Consumption` (Smir, deux espaces), `Zone 3  Power Consumption` (Boussafou).
- Aucune valeur manquante, aucun zéro. Unité de charge : kW.

### Maroc (UCI 1158) — `Data Morocco.xlsx`

| Feuille | Colonnes | Pas | Période | Unité |
|---|---|---|---|---|
| `Laayoune` | DateTime, zone1…zone5 | 10 min | 14/09/2022 17:10 → 24/05/2024 00:00 | A |
| `Boujdour` | DateTime, zone1…zone3 | 10 min | idem | A |
| `Foum eloued` | DateTime, zone1…zone7 | 10 min | idem | A |
| `Marrakech` | DateTime, zone1, zone2 | 30 min | 09/01/2023 10:00 → 09/01/2024 00:00 | kW |

Défauts constatés :
1. **Changements d'heure** (feuilles du Sud) : 6 horodatages dupliqués les 30/10/2022 et 29/10/2023
   (recul d'une heure) ; une heure absente les 23/04/2023 et 14/04/2024 (avance d'une heure).
2. **Minuit mal daté à Marrakech** : la ligne `00:00` porte la date du jour courant au lieu du lendemain
   (`2023-01-09 23:30` suivi de `2023-01-09 00:00`), soit 365 occurrences.
3. **Zéros** : 100 à 1 163 lectures nulles par zone (coupures ou défauts de compteur), aucune valeur négative ni vide.

## 3. Décisions de modélisation

- **Une série par ville** pour le Sud et Marrakech : somme des zones de la ville (liste configurable
  dans `params.yaml > series.<id>.columns`). Limite : additionner des ampères n'est rigoureux que si
  les départs sont au même niveau de tension ; la somme est utilisée comme indicateur de la charge totale.
- **Périodes différentes** : 2017 pour Tétouan, 2022-2024 pour le Sud, 2023 pour Marrakech.
  Les jours fériés et le Ramadan seront codés pour 2017, 2022, 2023 et 2024 (Sprint 2), le backtesting
  et le simulateur travaillent sur la période propre à chaque série.
- **Unités d'origine conservées** (kW ou A) ; la MAPE rend les erreurs comparables entre séries.

## 4. Règles de nettoyage (`src/gridcast/data/clean.py`)

1. Correction du minuit de Marrakech (+1 jour quand `00:00` suit une heure plus tardive du même jour).
2. Moyenne des horodatages dupliqués.
3. Lectures ≤ 0 → valeurs manquantes (`cleaning.zero_as_missing`).
4. Rééchantillonnage horaire par moyenne, étiquette = début de l'heure (`cleaning.resample_rule`).
5. Somme des zones seulement si toutes les zones sont connues pour l'heure.
6. Interpolation temporelle des trous de **3 h au plus** (`cleaning.max_interp_gap_hours`) ;
   les trous plus longs restent vides et seront exclus à l'étape features.

## 5. Résultat (`reports/data_quality.json`)

| Série | Début | Fin | Heures | Zéros bruts | Heures vides après interpolation |
|---|---|---|---|---|---|
| tetouan-quads / smir / boussafou | 2017-01-01 00:00 | 2017-12-30 23:00 | 8 736 | 0 | 0 |
| laayoune | 2022-09-14 17:00 | 2024-05-24 00:00 | 14 816 | 1 465 | 65 |
| boujdour | 2022-09-14 17:00 | 2024-05-24 00:00 | 14 816 | 1 413 | 76 |
| foum-el-oued | 2022-09-14 17:00 | 2024-05-24 00:00 | 14 816 | 4 323 | 241 |
| marrakech | 2023-01-09 10:00 | 2024-01-09 00:00 | 8 751 | 101 | 48 |

## 6. Météo

- Tétouan : météo fournie dans le jeu de données (température, humidité, vent), moyennée à l'heure.
- Autres villes : archive Open-Meteo (`temperature_2m`, `relative_humidity_2m`, `wind_speed_10m` en m/s),
  fuseau `Africa/Casablanca`, une requête par ville sur la période de sa charge. Aucune valeur manquante.
- Coordonnées : `params.yaml > series.<id>.lat/lon`.
