# Guide 06 — Inspecter H2O AutoML dans H2O Flow (optionnel)

## 1. Objectif
Ouvrir l'interface web **H2O Flow** pour inspecter un run AutoML sur une série de GridCast : le leaderboard,
les détails du meilleur modèle et l'importance des variables. Ces captures illustrent la partie AutoML du rapport.

## 2. Prérequis
- Java 17 (guide 00), `make setup` et `make repro` faits : `data/processed/features.parquet` existe.
- ~3 Go de RAM libres (paramètre `models.h2o.max_mem_size` dans `params.yaml`). Ferme Docker Desktop si besoin.
- Script fourni : `scripts/h2o_flow.py`. Il entraîne sur tous les mois sauf le dernier et classe les modèles
  sur le dernier mois (leaderboard frame), comme le dernier fold du backtest.

## 3. Étapes
1. Dans PowerShell :
   ```powershell
   cd D:\PROJECTS\gridcast-maroc
   .venv\Scripts\python.exe scripts\h2o_flow.py --series tetouan-quads
   ```
   ✅ Tu dois voir : `H2O_cluster_version …`, une barre AutoML, puis un leaderboard (model_id, rmse, mse, mae, …)
   et le message `Press Enter to shut the H2O cluster down...`. **N'appuie pas encore sur Entrée.**
2. Ouvre un navigateur sur `http://localhost:54321`.
   ✅ Tu dois voir : H2O Flow, avec un cahier (*notebook*) vide et un menu en haut (Flow, Cell, Data, Model, Score, Admin, Help).
3. Menu **Data → List All Frames**.
   ✅ Tu dois voir : `tetouan-quads_train` et `tetouan-quads_test` (+ des frames internes d'AutoML).
4. Clique sur `tetouan-quads_train` → **View Data** puis **Summary**.
   ✅ Tu dois voir : les colonnes, leurs types et leurs statistiques.
5. Menu **Model → List All Models**.
   ✅ Tu dois voir : la liste des modèles entraînés par AutoML (GBM, DRF, GLM, XRT… ; pas de XGBoost sous Windows).
6. Dans une nouvelle cellule (touche **B** pour insérer une cellule en dessous), tape :
   ```
   getLeaderboard "gridcast_tetouan_quads"
   ```
   puis **Ctrl+Entrée**.
   ✅ Tu dois voir : le leaderboard, trié par RMSE sur le mois de test.
7. Clique sur le premier `model_id` (le *leader*) → descends jusqu'à **Variable Importances** et
   **Scoring History**.
   ✅ Tu dois voir : un diagramme où `load_lag_24` et `load_roll24_lag24` sont en tête.
8. (Facultatif) **Score → Predict…** → *Model* = leader, *Frame* = `tetouan-quads_test` → **Predict**.
   ✅ Tu dois voir : les métriques (RMSE, MAE…) sur le mois de test.
9. Reviens dans PowerShell et appuie sur **Entrée** pour arrêter le cluster.

## 4. Vérification finale
Le leaderboard s'affiche dans Flow et le leader a des importances de variables cohérentes. Le leaderboard est aussi
stocké par le pipeline dans MLflow (run `<série>/h2o`, artefact `h2o_leaderboard.csv`).

## 5. Captures à prendre pour le rapport
1. Le leaderboard dans Flow (étape 6).
2. Variable Importances du leader (étape 7).
3. Scoring History du leader.
4. (Optionnel) Résultat de Predict sur le mois de test.

## 6. Erreurs fréquentes et solutions
| Erreur | Cause | Solution |
|---|---|---|
| `Cannot find Java` | Java absent du PATH | Guide 00, étape 6 ; rouvrir PowerShell |
| `localhost:54321` ne répond pas | Le script a été arrêté (Entrée pressée) | Relancer le script, ne pas appuyer sur Entrée |
| `OutOfMemoryError` | Mémoire JVM insuffisante | Baisser `max_mem_size` (ex. `2G`) ou fermer d'autres applications |
| Port 54321 déjà utilisé | Un cluster H2O tourne déjà | Fermer l'ancien script, ou `h2o.cluster().shutdown()` |
| `getLeaderboard` : projet inconnu | Nom de projet différent | Le nom est `gridcast_` + série avec `_` au lieu de `-` |

## 7. Ce que tu dois savoir expliquer à la soutenance
1. **Que fait AutoML ?** Il entraîne et règle automatiquement plusieurs familles de modèles dans un budget de temps,
   puis les classe dans un leaderboard selon une métrique.
2. **Pourquoi H2O n'est-il pas servi par l'API ?** Il exige une JVM (serveur Java) : image plus lourde et RAM en plus
   dans Kubernetes. On l'utilise comme référence de benchmark ; le champion servi est un modèle scikit-learn/FLAML.
3. **Pourquoi exclure StackedEnsemble et DeepLearning ?** Pour le temps de calcul sur un laptop sans GPU, et parce
   que le leader doit pouvoir être ré-entraîné à l'identique sur chaque fold du backtest.
4. **FLAML vs H2O ?** FLAML est une bibliothèque Python légère qui optimise les hyperparamètres de façon économe ;
   H2O est une plateforme distribuée plus lourde, avec une interface web (Flow).

## 8. Fichier à sauvegarder
Aucun fichier de projet. Optionnel : **Flow → Save Flow** pour sauvegarder le cahier, puis **Flow → Download this Flow…**
vers `docs/captures/06_h2o/gridcast_flow.flow`.
