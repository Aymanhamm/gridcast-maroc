# À faire — état final (Sprint 6 terminé)

## 1. Partie code : terminée
Les 6 sprints sont livrés, testés et commités :
- pytest : 49 tests ;
- `flutter test` : 5 tests ;
- simulateur validé de bout en bout ;
- Kubernetes : 0 erreur mesurée.

Il ne reste **que des tâches manuelles** : outils graphiques, captures, `flows.json`, APK, répétition et rapport.
Elles sont listées ci-dessous dans l'ordre conseillé.

## 2. Ce qui a été exécuté et mesuré (pour le rapport)
| Élément | Résultat | Fichier |
|---|---|---|
| Rolling update v1 → v2 sous charge | 0 erreur / 3652 requêtes (1671 v1, 1981 v2) | `reports/load_test_rolling_update.json` |
| Image cassée + rollback sous charge | 0 erreur / 3946 requêtes, aucune réponse de `broken` | `reports/load_test_broken_rollback.json` |
| Correctif trouvé par la mesure | 1 erreur keep-alive sur 5269 avant le drainage `Connection: close`, 0 après | commit `6eb5b24` |
| Rejeu + vague de chaleur | semaine normale : pas de dérive ; après la vague : dérive quads (8,1 % > 6,7 %) et boussafou (7,9 % > 6,7 %) | `reports/simulation_heatwave.json` |
| Réentraînement après dérive (18 min) | quads et smir promus ; boussafou **refusé** par les gates (4,56 > 4,45) | idem |
| Semaine suivante | boussafou revenu sous le seuil ; quads v5 encore au-dessus (effet d'écho des retards J-7) | idem |
| Prefect (Docker) | `drift-daily` : *Completed, no drift* ; `retrain-weekly` (force) : *Completed* | UI `:4200` |

## 3. Tes tâches, dans l'ordre
| # | Tâche | Guide | Durée | Livrable |
|---|---|---|---|---|
| A | **Orange** : fait. `orange/eda_gridcast.ows` (16 widgets) et `docs/captures/02_orange/` produits par `orange/build_workflow.py` ; ouvre le `.ows` dans Orange pour savoir le montrer | [02](02_orange_eda.md) | 20 min | — |
| B | **MLflow UI** : captures déjà faites (`docs/captures/web/mlflow_*.png`) ; parcours l'UI pour savoir la montrer | [04](04_mlflow_ui.md) | 20 min | — |
| C | **Prefect UI** : captures déjà faites (`docs/captures/web/prefect_*.png`) ; parcours les runs et l'artefact `gates-report` | [05](05_prefect_ui.md) | 15 min | — |
| D | **Kubernetes** : répété 2 fois le 13/12 (rolling update 0 erreur, rollback OK, port **8095**). Refais-le une fois toi-même | [09](09_demo_kubernetes.md) | 30 min | — |
| E | **Node-RED** : fait (`nodered/flows.json`). Lance `.\nodered\start.ps1` et clique sur `inject` une fois pour savoir le montrer | [07](07_nodered.md) | 10 min | — |
| F | **Flutter** : fait (APK + web sur :8081). Configure la clé dans l'app et fais une prévision une fois | [08](08_flutter.md) | 15 min | — |
| G | **Répétition de la démo** : faite 2 fois le 13/12, temps mesurés dans le guide 10 §9. Refais-la **une fois toi-même**, conteneurs des autres projets arrêtés | [10](10_repetition_demo.md) | 1 h | — |
| H | **Lire** [`docs/explication_projet.md`](../explication_projet.md) et les notes de l'orateur de `docs/presentation/GridCast_Maroc_soutenance.pptx` | — | 2 h | — |
| — | (optionnel) KNIME, H2O Flow | [03](03_knime_optionnel.md), [06](06_h2o_flow_optionnel.md) | — | — |

Range les captures dans `docs/captures/NN_nom/`.

## 4. Règles pratiques
- **Docker Desktop** doit être lancé pour MLflow, l'API, Prefect et Kubernetes.
- RAM : ne fais pas tourner en même temps kind, l'émulateur Android et un réentraînement.
- Après un réentraînement dans le worker Docker (sans H2O) ou une répétition du simulateur, remets l'état commité :
  ```powershell
  make sim-reset
  git restore --source=HEAD --staged --worktree -- reports dvc.lock params.yaml
  .venv\Scripts\python.exe -m dvc checkout --force
  ```
  ✅ `.venv\Scripts\python.exe -m dvc status` ne signale que `train` (son code a été durci après le dernier entraînement complet) ; rien d'autre n'est à refaire.
- Commite tes livrables : `git add orange/eda_gridcast.ows nodered/flows.json docs/captures`, puis `git commit -m "..."`.
- Si une erreur n'est pas couverte par un guide, garde la commande, le message complet et le numéro d'étape.
