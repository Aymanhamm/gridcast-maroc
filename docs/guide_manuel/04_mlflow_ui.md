# Guide 04 — MLflow UI : comparer les runs, lire le registre, promouvoir à la main

## 1. Objectif
Utiliser l'interface web MLflow pour comparer les runs de backtest, lire les métriques par série, vérifier les alias
`champion` / `challenger` du Model Registry et faire une promotion manuelle. C'est la partie « traçabilité et
gouvernance des modèles » de la démo et du rapport.

## 2. Prérequis
- Docker Desktop démarré. Depuis le Sprint 4, MLflow tourne comme **serveur** dans un conteneur
  (base SQLite et artefacts dans le volume Docker `gridcast_mlflow-data`), pour que l'API et le worker puissent
  charger les modèles :
  ```powershell
  cd D:\PROJECTS\gridcast-maroc
  make mlflow-up
  ```
  ✅ Tu dois voir : `Container gridcast-mlflow-1 Started` puis `MLflow: http://localhost:5000`. Ouvre cette adresse.
- Le flow `retrain` (ou `make repro` puis `make register gates promote`) a été exécuté au moins une fois avec ce serveur.
- Les runs des Sprints 2-3 (base locale `mlflow.db`) restent consultables : `make mlflow-ui-archive` → `http://127.0.0.1:5001`.

## 3. Étapes

### A. Comparer les runs
1. Onglet **Experiments** → clique sur **gridcast-backtest**.
   ✅ Tu dois voir : des runs parents `train-AAAAMMJJ-HHMMSS`, chacun avec une flèche ▸ qui déplie 28 runs enfants
   `<série>/<modèle>` (7 séries × 4 modèles).
2. Déplie le run `train-…` le plus récent. Clique sur **Columns** (en haut du tableau) → coche dans *Metrics* :
   `mape`, `rmse`, `peak_mape`, `gain_vs_baseline_pct` ; dans *Tags* : `series_id`, `model`.
   ✅ Tu dois voir : une colonne par métrique dans le tableau.
3. Dans la barre de recherche, tape : `tags.series_id = "laayoune"` puis **Entrée**.
   ✅ Tu dois voir : les 4 runs de Laâyoune (naive_seasonal, ridge, flaml, h2o).
4. Coche les 4 runs → bouton **Compare**.
   ✅ Tu dois voir : la page de comparaison (paramètres côte à côte, métriques, graphiques *Parallel Coordinates* /
   *Scatter Plot* / *Box Plot*).
5. Dans *Scatter Plot* : X = `mape`, Y = `peak_mape`. Dans *Parallel Coordinates* : choisis `mape`, `rmse`, `peak_mape`.

### B. Lire un run en détail
6. Reviens à la liste, efface le filtre, ouvre le run `laayoune/flaml`.
   - Onglet **Overview** : *Parameters* (`best_estimator`, `best_n_estimators`…), *Metrics*, *Tags* (`train_end`, `unit`…).
   - Clique sur la métrique **fold_mape** → graphique de la MAPE par fold (axe X = *Step* = mois de test).
   - Onglet **Artifacts** → `plots/backtest_laayoune.png`.
   ✅ Tu dois voir : la courbe réel vs prévisions des 14 derniers jours.
7. Ouvre le run `laayoune/h2o` → **Artifacts** → `h2o_leaderboard.csv`.
8. Ouvre le run parent `train-…` → **Artifacts** → `plots/mape_by_series.png` ; *Metrics* : `best_mape_<série>`.

### C. Model Registry et alias
9. Onglet **Models** (en haut).
   ✅ Tu dois voir : 7 modèles enregistrés `load-tetouan-quads`, `load-tetouan-smir`, `load-tetouan-boussafou`,
   `load-laayoune`, `load-boujdour`, `load-foum-el-oued`, `load-marrakech`, avec leurs alias.
10. Clique sur `load-laayoune`.
    ✅ Tu dois voir : la liste des versions ; une version porte l'alias **@champion** ; la plus récente porte
    **@challenger** si elle n'a pas été promue (gates échouées ou promotion pas encore faite).
11. Clique sur une version → lis les **Tags** : `model`, `mape`, `gain_vs_baseline_pct`, `train_end`, `run_id`,
    `promoted_at` / `retired_at`. Le lien *Source run* ramène au run d'entraînement.

### D. Promotion manuelle (démonstration)
12. Ouvre le fichier `reports\gates_report.json` dans VS Code : vérifie qu'un challenger a passé les gates (`"passed": true`),
    ou choisis une version à promouvoir pour la démo.
13. Dans MLflow, page de la version à promouvoir → section **Aliases** → **Add** (ou l'icône crayon) → tape `champion`
    → **Save**.
    ✅ Tu dois voir : un avertissement indiquant que l'alias est déplacé depuis l'ancienne version ; après validation,
    **@champion** est sur la nouvelle version.
14. Retire l'alias `challenger` de cette version (crayon → croix sur `challenger` → **Save**).
15. Pour annuler (rollback) : remets `champion` sur l'ancienne version de la même façon, ou en ligne de commande :
    ```powershell
    .venv\Scripts\python.exe -m gridcast.registry.promote --rollback laayoune
    ```
    L'API (Sprint 4) recharge le modèle `@champion` au démarrage : la promotion est donc effective au prochain déploiement.

## 4. Vérification finale
- Chaque modèle `load-*` a exactement une version **@champion** (sauf si ses gates n'ont jamais passé).
- La version @champion de chaque série a des tags `mape` et `gain_vs_baseline_pct` cohérents avec `reports/metrics.json`.

## 5. Captures à prendre pour le rapport
1. Liste des runs déployée avec les colonnes de métriques (étape 2).
2. Page **Compare** des 4 modèles de Laâyoune (étape 4), avec le graphique Parallel Coordinates.
3. Graphique `fold_mape` d'un run (étape 6).
4. Artefact PNG de backtest dans MLflow.
5. Page **Models** avec les 7 modèles et leurs alias.
6. Page d'une version avec ses tags et l'alias `@champion`.
7. Avant / après de la promotion manuelle (étape 13).

## 6. Erreurs fréquentes et solutions
| Erreur | Cause | Solution |
|---|---|---|
| Page inaccessible | Conteneur MLflow arrêté | `make mlflow-up`, puis `docker compose ps` (état *healthy*) |
| Aucune expérience | Aucun entraînement n'a encore été fait avec le serveur | `make retrain FORCE=1` |
| `database is locked` | Entraînement en cours qui écrit dans `mlflow.db` | Attendre la fin du run, rafraîchir |
| Port 5000 occupé | Une autre UI MLflow tourne en local | La fermer (Ctrl+C) puis `make mlflow-up` |
| Pas d'onglet *Aliases* | Ancienne version de MLflow | Vérifier `mlflow --version` (≥ 2.9 ; installé : 3.x) |

## 7. Ce que tu dois savoir expliquer à la soutenance
1. **Run vs modèle enregistré ?** Un run trace une expérience (paramètres, métriques, artefacts). Le Model Registry versionne
   les modèles retenus et leur cycle de vie ; chaque version pointe vers le run qui l'a produite (lignée complète).
2. **Pourquoi des alias plutôt que des stages (Staging/Production) ?** Les stages sont dépréciés depuis MLflow 2.9 ; un alias
   est un pointeur mobile nommé (`champion`, `challenger`). L'API charge `models:/load-laayoune@champion` : promouvoir = déplacer
   l'alias, sans changer le code ni redéployer une image.
3. **Comment un modèle devient-il champion ?** Le flow `retrain` enregistre le meilleur modèle servable comme `challenger`,
   `gates.py` vérifie MAPE < champion, gain ≥ X % sur la baseline et latence p95 < 100 ms, puis la promotion déplace l'alias.
4. **Comment revenir en arrière ?** Remettre l'alias `champion` sur la version précédente (tag `retired_at`) : immédiat, traçable.
5. **Pourquoi H2O n'est jamais champion ?** Il faut une JVM pour le servir ; on ne met au registre que des modèles servables.

## 8. Fichier à sauvegarder
Aucun fichier à commiter (le registre est dans le volume Docker `gridcast_mlflow-data`). Captures dans `docs/captures/04_mlflow/`.
