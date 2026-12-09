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
| 4 — API | FastAPI, sécurité, tests, Docker | ✅ |
| 5 — Kubernetes | kind, rolling update, rollback | ✅ |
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

## API et conteneurs

Voir [docs/api.md](docs/api.md). FastAPI avec `/forecast`, `/models`, `/health`, `/ready` (503 tant que les champions
ne sont pas chargés), `/metrics` (Prometheus) ; clé `X-API-Key` (empreintes SHA-256), limite 60/min, CORS configurable.

```powershell
copy .env.example .env                       # puis coller l'empreinte donnée par :
python scripts/gen_api_key.py demo           # affiche la clé (à garder) et nom:sha256 (pour .env)
make mlflow-up                               # serveur MLflow en conteneur : http://localhost:5000
make retrain FORCE=1                         # premier entraînement enregistré sur ce serveur
make up                                      # mlflow + api (8000) + prefect-server (4200) + prefect-worker
curl.exe -H "X-API-Key: <clé>" "http://localhost:8000/forecast?city=laayoune&date=2024-05-20"
```

Swagger : http://localhost:8000/docs. Arrêt : `make down`.

## Kubernetes (kind)

Voir [docs/kubernetes.md](docs/kubernetes.md) et le [guide 09](docs/guide_manuel/09_demo_kubernetes.md). L'API tourne en
2 réplicas (rolling update `maxUnavailable 0` / `maxSurge 1`, probes `/health` et `/ready`) et charge les champions depuis
le serveur MLflow de docker-compose.

```powershell
make mlflow-up                               # registre MLflow (les pods y chargent les champions)
make k8s-all                                 # cluster kind + images v1/v2/broken + déploiement -> http://127.0.0.1:8090
make load-test DURATION=300                  # dans une 2e fenêtre : test de charge (0 erreur attendue)
make k8s-release TAG=v2                      # rolling update sans coupure
make k8s-broken                              # release cassée bloquée par la readiness, puis rollback automatique
make k8s-down                                # suppression du cluster
```

## Configuration

Tous les paramètres (séries, coordonnées, seuils de nettoyage, API Open-Meteo) sont dans [params.yaml](params.yaml).
