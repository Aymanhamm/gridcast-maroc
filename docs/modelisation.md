# Modélisation — features, modèles, backtesting, résultats (Sprint 2)

## 1. Features (`src/gridcast/features/build.py`)

Prévision **directe** des 24 heures de J+1, faite à la fin de J : toute feature dérivée de la charge utilise
un décalage **≥ 24 h** (vérifié par un test : modifier la charge de J+1 ne change aucune feature de J+1).

| Feature | Définition |
|---|---|
| `load_lag_24` | charge à la même heure à J (t − 24 h) |
| `load_lag_168` | charge à la même heure à J−6 (t − 168 h, une semaine) |
| `load_roll24_lag24` | moyenne des 24 valeurs horaires finissant à t − 24 h |
| `hour`, `dayofweek`, `month`, `is_weekend` | calendrier |
| `is_holiday`, `is_ramadan` | jours fériés marocains et Ramadan (`calendar_ma.py`, 2017 et 2022-2024, sources en en-tête du fichier) |
| `temperature`, `humidity`, `wind_speed` | météo à l'heure prévue (observée pour l'entraînement, prévision Open-Meteo à l'inférence) |

Lags, fenêtres et décalage sont dans `params.yaml > features`. Les lignes dont une feature ou la cible manque
(première semaine, trous longs) sont exclues : 77 025 lignes sur 79 407.
Export CSV pour Orange/KNIME : `data/processed/features.csv`.

## 2. Modèles (`src/gridcast/models/base.py`)

| Modèle | Détail | Servi par l'API |
|---|---|---|
| `naive_seasonal` | même heure, J−7 (`load_lag_168`) | oui (référence) |
| `ridge` | one-hot de heure/jour/mois + standardisation + Ridge (`alpha`) | oui |
| `flaml` | AutoML FLAML, estimateurs `lgbm`, `xgboost`, `rf`, métrique MAPE, `time_budget` | oui |
| `h2o` | H2O AutoML (GBM, DRF/XRT), `max_runtime_secs`, désactivable (`models.h2o.enabled`) | non (JVM) |

**Coût de calcul.** Les AutoML cherchent leurs hyperparamètres **une seule fois**, sur le premier fold ;
les folds suivants et le modèle final ré-entraînent la meilleure configuration. Sans cela, le backtest coûterait
`budget × folds × séries` (ici 30 s × 6 × 7 = 21 min par AutoML).

**H2O.**
- Version épinglée à **3.46.0.9** : à partir de 3.48, le serveur H2O exige une licence entreprise.
- La sélection du leader se fait sur les **10 % les plus récents** de la fenêtre d'entraînement (`nfolds=0`) et non
  par validation croisée aléatoire, qui mélangerait passé et futur.
- GLM, DeepLearning et StackedEnsemble sont exclus (GLM sur des features brutes était mauvais : 24 % de MAPE ;
  les deux autres sont trop coûteux et non ré-entraînables à l'identique).

## 3. Backtesting walk-forward (`src/gridcast/evaluation/backtest.py`)

Fenêtre d'entraînement **expansive** : entraînement sur les mois 1..k, test sur le mois k+1 ; jamais de split aléatoire.
`min_train_months = 3`, on évalue les **6 derniers folds** (`max_folds`), un mois de test de moins de 20 jours est ignoré.

| Séries | Mois de test |
|---|---|
| Tétouan (3 zones) | 2017-07 → 2017-12 |
| Laâyoune, Boujdour, Foum El Oued | 2023-12 → 2024-05 |
| Marrakech | 2023-07 → 2023-12 |

## 4. Métriques (`src/gridcast/evaluation/metrics.py`)

- **MAPE** (principale, sans unité : compare A et kW) ;
- **RMSE** (dans l'unité de la série) ;
- **erreur sur le pic journalier** : `peak_mape` (écart relatif entre pic prévu et pic réel, moyenné par jour) et
  `peak_hour_shift` (décalage moyen, en heures, de l'heure du pic) ;
- `gain_vs_baseline_pct` = 1 − MAPE / MAPE de la baseline (utilisé par les quality gates du Sprint 3).

## 5. Résultats (dernier entraînement, `reports/metrics.json`)

MAPE (%) sur les 6 folds :

| Série | Baseline J−7 | Ridge | FLAML | H2O | Meilleur | Gain vs baseline |
|---|---|---|---|---|---|---|
| tetouan-quads | 4.51 | 4.08 | 3.90 | **3.50** | H2O | 22 % |
| tetouan-smir | 6.43 | 5.28 | 5.60 | **5.13** | H2O | 20 % |
| tetouan-boussafou | 9.84 | **5.32** | 7.21 | 6.77 | Ridge | 46 % |
| laayoune | 6.33 | 4.52 | 4.35 | **4.28** | H2O | 32 % |
| boujdour | 11.02 | 7.29 | 7.23 | **7.20** | H2O | 35 % |
| foum-el-oued | 25.80 | **14.94** | 15.72 | 16.70 | Ridge | 42 % |
| marrakech | 11.92 | 9.48 | **8.75** | 8.88 | FLAML | 27 % |

Graphiques : `reports/plots/mape_by_series.png`, `reports/plots/backtest_<série>.png`
(et dans MLflow, artefacts `plots/` de chaque run).

**Lecture :**
- tous les modèles battent la baseline sur toutes les séries (gain de 20 à 46 %) ;
- l'écart entre Ridge, FLAML et H2O est faible (souvent < 0,5 point) : l'information est surtout dans les lags,
  ce qui favorise la simplicité (Ridge est rapide et très bon) ;
- **Foum El Oued** reste difficile (≈ 15 %) : profil journalier peu régulier, changements de niveau d'un jour à l'autre
  (profil industriel ?), et davantage de coupures ; les modèles reproduisent la forme de J avec un jour de retard ;
- H2O gagne souvent mais n'est pas servable sans JVM : le champion servi sera choisi parmi `ridge` / `flaml`
- FLAML cherche sous **budget de temps** : d'un entraînement à l'autre, sa MAPE peut varier légèrement (Laâyoune 4,43 → 4,35 ;
  Marrakech 8,57 → 8,75) selon la charge de la machine. Les quality gates (Sprint 3) absorbent cette variabilité.
  (Sprint 3), au prix d'un écart de MAPE de 0,1 à 0,5 point.

## 6. Traçabilité MLflow

- Tracking : `sqlite:///mlflow.db` (surchargeable par `MLFLOW_TRACKING_URI`), expérience `gridcast-backtest`.
- Un run parent `train-<date>` (paramètres globaux, `data_md5` des features, MAPE du meilleur modèle par série,
  graphique récapitulatif) et un run enfant par (série, modèle) : tags `series_id`, `model`, `unit`, `servable` ;
  paramètres (dont la meilleure configuration AutoML) ; métriques globales et par fold (`fold_mape` par pas) ;
  modèle pyfunc (séries servables) ; leaderboard H2O en CSV.
- Interface : `.venv\Scripts\mlflow.exe ui --backend-store-uri sqlite:///mlflow.db` puis `http://127.0.0.1:5000`.
