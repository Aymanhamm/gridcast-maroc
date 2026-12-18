# GridCast Maroc

Plateforme MLOps de prévision de la charge électrique horaire à J+1 (24 heures) pour 7 séries marocaines :
Tétouan (zones Quads, Smir, Boussafou), Laâyoune, Boujdour, Foum El Oued et Marrakech.

Chaîne complète : données versionnées (DVC) → entraînement et suivi (MLflow) → quality gates et registre →
orchestration (Prefect) → API sécurisée (FastAPI, Docker) → Kubernetes sans coupure (kind) → détection de dérive sur un
rejeu de production avec vague de chaleur → clients (Flutter, Node-RED). Architecture : [docs/architecture.md](docs/architecture.md).

## État d'avancement

| Sprint | Contenu | État |
|---|---|---|
| 1 — Données | ingestion UCI 849 et 1158, nettoyage horaire, météo Open-Meteo, DVC | ✅ |
| 2 — Modèles | features, baseline, Ridge, FLAML, H2O, backtesting, MLflow | ✅ |
| 3 — Registre | Model Registry, gates, Prefect | ✅ |
| 4 — API | FastAPI, sécurité, tests, Docker | ✅ |
| 5 — Kubernetes | kind, rolling update, rollback | ✅ |
| 6 — Intégration | simulateur de dérive, app Flutter, Node-RED, script de démo | ✅ |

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
make k8s-all                                 # cluster kind + images v1/v2/broken + déploiement -> http://127.0.0.1:8095
make load-test DURATION=300                  # dans une 2e fenêtre : test de charge (0 erreur attendue)
make k8s-release TAG=v2                      # rolling update sans coupure
make k8s-broken                              # release cassée bloquée par la readiness, puis rollback
make k8s-down                                # suppression du cluster
```

## Simulateur de dérive

`simulator/replay.py` rejoue Tétouan 2017 semaine par semaine comme si les données arrivaient en production
(à partir du 2017-10-01), avec une vague de chaleur optionnelle (+X °C et hausse de charge correspondante).
Les champions sont entraînés sur les données antérieures (`train.cutoff`, avancé à chaque semaine rejouée) ;
l'API sert le « demain » du rejeu et `drift_check` lit les données arrivées (`data/live/`).

```powershell
make sim-init                                # store live au 2017-10-01, train.cutoff = 2017-10-01
make retrain; make sim-bootstrap             # champions entraînés avant le départ -> @champion
make sim-step                                # une semaine normale ; make drift -> pas de dérive
make sim-heatwave                            # 2 semaines dont la vague (+6 °C, +3 %/°C) ; make drift -> dérive
make retrain                                 # réentraînement avec les nouvelles données, gates, promotion
make sim-status; make sim-reset              # état du rejeu ; retour à l'état initial
```

La sensibilité de la charge à la température pendant la vague est une **hypothèse de scénario** (`params.yaml >
simulator.heatwave.pct_per_c`) : en 2017, la charge de Tétouan ne réagit pas à la température d'un jour à l'autre
(diagnostics enregistrés dans `data/live/state.json`).

## Clients et démo

| Élément | Où | Guide |
|---|---|---|
| App Flutter (prévision J+1, version du modèle, alerte de pic) : Android (APK) et web (`make web-build web-up` → http://localhost:8081) | `mobile/gridcast_app/` | [08](docs/guide_manuel/08_flutter.md) |
| Flow Node-RED (alerte horaire de pic, tableau de bord) : `.\nodered\start.ps1` → http://127.0.0.1:1880/ui | `nodered/flows.json` | [07](docs/guide_manuel/07_nodered.md) |
| Présentation de soutenance (25 diapositives, une idée par slide, notes de l'orateur) | `docs/presentation/GridCast_Maroc_soutenance.pptx` | — |
| Explication du projet et des technologies, questions du jury | [docs/explication_projet.md](docs/explication_projet.md) | — |
| Démo en 8 étapes chronométrées | `python scripts/demo.py --list` | [10](docs/guide_manuel/10_repetition_demo.md) |
| Plan du rapport | — | [11](docs/guide_manuel/11_plan_rapport.md) |

## Tâches manuelles

Les outils graphiques (Orange, MLflow UI, Prefect UI, Node-RED, Flutter, captures) sont faits à la main en suivant
[docs/guide_manuel/](docs/guide_manuel/) ; liste à jour : [A_FAIRE_MAINTENANT.md](docs/guide_manuel/A_FAIRE_MAINTENANT.md).

## Tests

```powershell
make test                                    # pytest : données, modèles, gates, dérive, API, simulateur
cd mobile\gridcast_app; flutter test         # app Flutter
```

## Configuration

Tous les paramètres (séries, coordonnées, seuils, budgets, gates, dérive, Kubernetes, simulateur, démo) sont dans
[params.yaml](params.yaml) ; les secrets dans `.env` / `.secrets/` (ignorés par Git) ou dans des variables d'environnement.
