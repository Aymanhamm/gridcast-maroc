# GridCast Maroc

Plateforme MLOps de prévision de la charge électrique horaire à J+1 (24 heures) pour 7 séries marocaines :
Tétouan (zones Quads, Smir, Boussafou), Laâyoune, Boujdour, Foum El Oued et Marrakech.

> README provisoire : il sera complété à la fin de chaque sprint (version finale au Sprint 6).

## État d'avancement

| Sprint | Contenu | État |
|---|---|---|
| 1 — Données | ingestion UCI 849 et 1158, nettoyage horaire, météo Open-Meteo, DVC | ✅ |
| 2 — Modèles | features, baseline, Ridge, FLAML, H2O, backtesting, MLflow | ✅ |
| 3 — Registre | Model Registry, gates, Prefect | ✅ |
| 4 — API | FastAPI, sécurité, tests, Docker | ⏳ |
| 5 — Kubernetes | kind, rolling update, rollback | ⏳ |
| 6 — Intégration | simulateur, Flutter, démo | ⏳ |

## Démarrage rapide (Windows, PowerShell)

Prérequis : voir [docs/guide_manuel/00_installation.md](docs/guide_manuel/00_installation.md).

```powershell
make setup     # .venv Python 3.12 + dépendances
make ingest    # télécharge les données brutes (si data/raw est vide) et les ajoute à DVC
make repro     # pipeline DVC : clean -> weather -> prepare -> features -> train -> evaluate (~10 min)
make test      # tests pytest
```

Pour lancer `dvc` à la main, activer d'abord l'environnement : `.venv\Scripts\Activate.ps1`
(les étapes DVC appellent `python`, qui doit être celui du `.venv`).

Si les données sont déjà sur le remote DVC local : `make pull`.

## Données

Voir [docs/donnees.md](docs/donnees.md) : sources, périodes, unités, défauts constatés et règles de nettoyage.

| Fichier | Contenu |
|---|---|
| `data/raw/` | données brutes (versionnées par `dvc add`) |
| `data/interim/load_hourly.parquet` | charge horaire nettoyée, format long |
| `data/external/weather/*.parquet` | météo horaire Open-Meteo (archive) |
| `data/processed/hourly.parquet` | charge + météo, une ligne par (série, heure) |
| `reports/data_quality.json` | métriques DVC de qualité par série |

## Pipeline DVC

```
data/raw ──> clean ──> weather ──> prepare ──> features ──> train ──> evaluate
```

Remote DVC local : `D:/PROJECTS/dvc-storage/gridcast-maroc` (configuré dans `.dvc/config`).

## Modèles et résultats

Voir [docs/modelisation.md](docs/modelisation.md). Résumé (MAPE du backtest walk-forward, 6 mois) : tous les modèles
battent la baseline J−7 ; meilleure MAPE de 3,5 % (Tétouan Quads) à 14,9 % (Foum El Oued).

```powershell
.venv\Scripts\python.exe -m dvc metrics show                                   # métriques
.venv\Scripts\mlflow.exe ui --backend-store-uri sqlite:///mlflow.db             # http://127.0.0.1:5000
```

## Registre, quality gates et orchestration

Voir [docs/registre_orchestration.md](docs/registre_orchestration.md). Un modèle par série dans le MLflow Model Registry
(`load-<série>`, alias `champion` / `challenger`) ; promotion seulement si MAPE < champion, gain ≥ 10 % sur la baseline
et latence p95 < 100 ms.

```powershell
make register; make gates; make promote     # étapes du registre, à la main
make retrain FORCE=1                         # flow Prefect retrain complet, en local
make drift                                   # flow Prefect drift_check, en local
make prefect-server                          # UI Prefect http://127.0.0.1:4200 (puis prefect-deploy, prefect-worker)
```

## Configuration

Tous les paramètres (séries, coordonnées, seuils de nettoyage, API Open-Meteo) sont dans [params.yaml](params.yaml).
