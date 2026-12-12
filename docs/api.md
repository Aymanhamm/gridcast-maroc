# API de prévision et conteneurs (Sprint 4)

## 1. Endpoints

| Méthode et chemin | Auth | Rôle |
|---|---|---|
| `GET /forecast?city=&zone=&date=` | `X-API-Key` | 24 valeurs horaires du jour `date` (J+1), version du modèle, pic, source météo |
| `GET /models` | `X-API-Key` | champion chargé pour chaque série (nom, version, type, MAPE de backtest, `train_end`) et dates prévisibles `first_date` → `last_date` (8 jours d'historique avant, jusqu'à J+1) |
| `GET /health` | — | *liveness* : le processus répond ; renvoie aussi le tag de l’image et le nom du pod |
| `GET /ready` | — | *readiness* : **503** tant que les champions ne sont pas chargés depuis le registre et préchauffés, puis 200 |
| `GET /metrics` | — | format Prometheus |
| `GET /docs` | — | Swagger UI (bouton **Authorize** pour saisir la clé) |

Exemples : `city=tetouan&zone=quads`, `city=laayoune` (la zone est facultative pour une ville à une seule série).
Codes d'erreur : 401 (clé absente ou invalide), 404 (ville ou zone inconnue), 422 (date invalide ou historique
insuffisant : il faut 8 jours de charge avant la date), 429 (limite de débit), 503 (modèle non chargé, météo indisponible).

**Inférence** (`src/gridcast/serving/inference.py`) : les features du jour demandé sont reconstruites à partir de
l'historique horaire ; la charge de ce jour est **effacée** avant le calcul (testé), donc seuls les lags ≥ 24 h servent,
comme à l'entraînement. Météo : observations stockées si elles existent (rejeu des jeux historiques), sinon Open-Meteo :
API *forecast* pour les jours récents ou futurs, API *archive* pour les jours de plus de
`open_meteo.forecast_max_past_days` (60) jours, par exemple le J+1 d'un jeu de données terminé
(`weather_source` : `history`, `open-meteo-forecast` ou `open-meteo-archive`). Sans `date`, `/forecast` prévoit le
lendemain de la dernière charge mesurée.

## 2. Sécurité

| Mesure | Mise en œuvre | Configuration |
|---|---|---|
| Clé API | en-tête `X-API-Key`, hachée en SHA-256 et comparée en temps constant (`hmac.compare_digest`) aux empreintes configurées ; aucune clé en clair côté serveur | `GRIDCAST_API_KEY_HASHES=nom:sha256,…` ; générer : `python scripts/gen_api_key.py <nom>` |
| Limite de débit | slowapi, un compteur **par clé** (par IP sans clé) sur `/forecast` et `/models` | `GRIDCAST_RATE_LIMIT` (défaut `60/minute`) |
| CORS | seulement les origines listées, méthode GET | `GRIDCAST_CORS_ORIGINS` (vide = aucune) |
| Secrets | `.env` (ignoré par Git), Secret Kubernetes au Sprint 5 | `.env.example` comme modèle |
| Conteneurs | utilisateur non root (uid 10001) | Dockerfiles |

La clé de démonstration est dans `.secrets/demo_api_key.txt` (ignoré par Git) ; son empreinte est dans `.env`.

## 3. Métriques Prometheus

| Métrique | Type | Contenu |
|---|---|---|
| `gridcast_requests_total{endpoint,status}` | counter | nombre de requêtes |
| `gridcast_request_latency_seconds{endpoint}` | histogram | latence (p95 calculable par `histogram_quantile`) |
| `gridcast_forecast_latency_p95_seconds` | gauge | p95 de `/forecast` sur les 500 dernières requêtes |
| `gridcast_forecasts_total{series_id}` | counter | prévisions servies |
| `gridcast_rolling_mape_percent{series_id}` | gauge | MAPE glissante du champion (rapport `drift_check`) |
| `gridcast_model_version{series_id}` | gauge | version du champion servi |
| `gridcast_models_ready` | gauge | 1 quand tous les champions sont chargés |

## 4. Images Docker et docker-compose

| Image | Dockerfile | Contenu |
|---|---|---|
| `gridcast/api` | `docker/Dockerfile.api` | FastAPI + uvicorn, dépendances d'inférence **épinglées** sur l'environnement d'entraînement (`requirements/serving.txt`, `xgboost-cpu`) |
| `gridcast/mlflow` | `docker/Dockerfile.mlflow` | serveur MLflow 3.18 : SQLite + artefacts dans le volume `/mlflow`, servis en HTTP (`--serve-artifacts`) |
| `gridcast/prefect-worker` | `docker/Dockerfile.worker` | Prefect + DVC + FLAML (sans H2O : pas de JVM) ; sert aussi d'image au serveur Prefect |

`docker compose up -d --build` (ou `make up`) lance `mlflow` (5000), `api` (8000), `prefect-server` (4200) et
`prefect-worker` (crée le work pool et les deployments avec le chemin `/app`, puis démarre le worker ; le repo est monté
sur `/app`). Les limites mémoire sont fixées pour un laptop de 16 Go.

Mesures (i5 10e gén., 16 Go) : `/ready` passe à 200 environ 40 s après le démarrage de l'API (7 modèles téléchargés
depuis le registre) ; MLflow ~370 Mo après désactivation du *job runner* GenAI (`MLFLOW_SERVER_ENABLE_JOB_EXECUTION=false`,
sinon 8 processus huey et plus de 1 Go) ; flow `retrain` complet dans le worker : ~12 min, sans H2O ;
latence p95 du modèle : ~7 ms.

**H2O et worker Docker** : le worker n'a pas de JVM, donc un `retrain` lancé dans Docker entraîne baseline, Ridge et
FLAML seulement, et `reports/metrics.json` n'a alors plus de colonne `h2o`. Les candidats au registre étant Ridge et FLAML,
le registre n'est pas affecté. Pour les résultats complets du rapport (avec H2O), utiliser `make repro` en local.

**Pourquoi un serveur MLflow ?** Aux Sprints 2-3, les artefacts étaient des chemins Windows (`D:\…\mlruns`) illisibles
depuis un conteneur Linux. Avec `--serve-artifacts`, les modèles sont téléchargés par HTTP (`mlflow-artifacts:/…`) :
l'API (Docker puis Kubernetes) les charge depuis `models:/load-<série>@champion`.
