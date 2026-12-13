# Architecture de GridCast Maroc

```
                 ┌──────────── sources ────────────┐
                 │ UCI 849 / 1158, Marrakech 2023, │
                 │ Open-Meteo (archive + prévision)│
                 └───────────────┬─────────────────┘
                                 │  dvc repro (dvc.yaml, params.yaml)
   ┌─────────────────────────────▼──────────────────────────────────┐
   │ DVC : clean → weather → prepare → features → train → evaluate  │──► remote DVC local
   │ data/processed/*.parquet, models/, reports/metrics.json        │
   └──────────────┬───────────────────────────────┬─────────────────┘
                  │ runs, modèles pyfunc          │ challengers
          ┌───────▼────────┐              ┌───────▼──────────────────┐
          │ MLflow tracking│◄─────────────│ registre + quality gates │
          │ (docker, :5000)│  @champion   │ promote (alias)          │
          └───────▲────────┘              └───────▲──────────────────┘
                  │ charge @champion              │
   ┌──────────────┴──────────┐        ┌───────────┴───────────────────┐
   │ API FastAPI             │        │ Prefect (:4200)               │
   │ /forecast /models /ready│        │ retrain (hebdo) ; drift_check │
   │ clé SHA-256, rate limit │        │ (quotidien) → retrain si dérive│
   │ docker-compose (:8000)  │        └───────────▲───────────────────┘
   │ kind/Kubernetes (:8095) │                    │ data/live/features.parquet
   └──▲──────────▲───────────┘        ┌───────────┴───────────────────┐
      │          │  data/live/hourly  │ simulateur (simulator/replay) │
      │          └────────────────────│ rejeu 2017 + vague de chaleur │
      │ X-API-Key                     └───────────────────────────────┘
 ┌────┴────────────┬─────────────────┐
 │ App Flutter     │ Node-RED (:1880)│
 │ (émulateur/APK) │ alerte de pic   │
 └─────────────────┴─────────────────┘
```

## Composants

| Composant | Rôle | Code / config | Doc |
|---|---|---|---|
| Ingestion et préparation | données brutes → séries horaires jointes à la météo | `src/gridcast/data/`, `dvc.yaml` | [donnees.md](donnees.md) |
| Variables et modèles | retards, calendrier, météo J+1 ; référence, Ridge, FLAML, H2O ; backtest glissant | `src/gridcast/features/`, `src/gridcast/models/` | [modelisation.md](modelisation.md) |
| Suivi et registre | runs MLflow, versions, alias `@champion` / `@challenger` | `src/gridcast/registry/` | [registre_orchestration.md](registre_orchestration.md) |
| Quality gates | MAPE vs champion, gain vs référence, latence p95 | `src/gridcast/gates/`, `params.yaml > gates` | idem |
| Orchestration | flows `retrain` et `drift_check`, deployments, worker conteneurisé | `flows/` (`flows/deploy.py`) | idem |
| Dérive | MAPE glissante sur les données postérieures à l'entraînement ; seuil `max(1,5 × MAPE backtest, 5 %)` | `src/gridcast/monitoring/drift.py` | idem |
| Service | FastAPI, préchauffage avant `/ready`, en-têtes de version et de pod, drainage keep-alive | `api/`, `src/gridcast/serving/` | [api.md](api.md) |
| Conteneurs | images API / worker / MLflow, docker-compose | `docker/`, `docker-compose.yml` | [api.md](api.md) |
| Kubernetes | kind, Deployment (sondes, `maxUnavailable 0`, `preStop`), Service NodePort, PDB | `k8s/`, `scripts/k8s.py` | [kubernetes.md](kubernetes.md) |
| Simulateur | rejeu de 2017 semaine par semaine, vague de chaleur, `train.cutoff` | `simulator/replay.py`, `params.yaml > simulator` | guide 10 |
| Clients | app Flutter ; flow Node-RED (construit à la main) | `mobile/gridcast_app/`, `nodered/flows.json` | guides 07, 08 |

## Boucle MLOps (démo, guide 10)

1. Les données « arrivent » (simulateur) → `data/live/`.
2. `drift_check` compare la MAPE glissante du champion au seuil → alerte de dérive.
3. `retrain` réentraîne avec les nouvelles données (`train.cutoff` avancé), enregistre les challengers.
4. Les gates décident ; si tout passe, `@champion` bascule.
5. L'API recharge le champion au redémarrage ou au rolling update (Kubernetes), sans erreur côté client.

## Paramètres
Tous les seuils, budgets, séries, coordonnées et ports sont dans `params.yaml` ou dans des variables d'environnement
(`GRIDCAST_*`, `.env`, ConfigMap/Secret Kubernetes). Aucun secret n'est versionné : `.env` et `.secrets/` sont ignorés par Git.
