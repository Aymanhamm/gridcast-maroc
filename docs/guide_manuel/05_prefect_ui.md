# Guide 05 — Prefect UI : serveur, deployments, schedules, run manuel, logs

## 1. Objectif
Lancer le serveur Prefect, créer les deployments planifiés des flows `retrain` (hebdomadaire) et `drift_check`
(quotidien), démarrer un worker, déclencher un run à la main et lire ses logs et artefacts. C'est l'orchestration
automatique du réentraînement, montrée en démo.

## 2. Prérequis
- `make setup` et `make repro` faits ; registre initialisé (`make register gates promote` ou un run du flow `retrain`).
- **3 fenêtres PowerShell**, toutes dans `D:\PROJECTS\gridcast-maroc`.
- Port 4200 libre.
- MLflow démarré (`make mlflow-up`), car les flows enregistrent leurs runs sur `http://localhost:5000`.

> **Variante Docker (Sprint 4)** : `make up` lance aussi `prefect-server` et `prefect-worker` en conteneurs ; le worker
> crée le pool et les deployments au démarrage. Dans ce cas, saute les étapes 1, 3, 4 et 5 : ouvre directement
> `http://localhost:4200` (✅ dans **Work Pools**, `gridcast-pool` a un worker *Online*) et continue à l'étape 6.
> Lancement en ligne de commande : `docker compose exec prefect-worker prefect deployment run drift_check/drift-daily`.
> Ne lance pas en même temps le serveur local (`make prefect-server`) : les deux utilisent le port 4200.

## 3. Étapes
1. **Fenêtre 1 — serveur :**
   ```powershell
   make prefect-server
   ```
   ✅ Tu dois voir : `Check out the dashboard at http://127.0.0.1:4200`. Laisse cette fenêtre ouverte.
2. Dans le navigateur, ouvre `http://127.0.0.1:4200`.
   ✅ Tu dois voir : le **Dashboard** Prefect (vide au début).
3. **Fenêtre 2 — pointer le client vers le serveur (une seule fois) :**
   ```powershell
   .venv\Scripts\python.exe -m prefect config set PREFECT_API_URL=http://127.0.0.1:4200/api
   ```
   ✅ Tu dois voir : `Set 'PREFECT_API_URL' to 'http://127.0.0.1:4200/api'.`
4. **Fenêtre 2 — work pool et deployments :**
   ```powershell
   make prefect-deploy
   ```
   ✅ Tu dois voir : `Created work pool 'gridcast-pool'` (ou « already exists ») puis
   `Deployments created: retrain/retrain-weekly, drift_check/drift-daily (pool gridcast-pool)`.
5. **Fenêtre 3 — worker :**
   ```powershell
   make prefect-worker
   ```
   ✅ Tu dois voir : `Worker 'ProcessWorker …' started!`. Laisse-la ouverte : c'est elle qui exécute les flows.
6. Dans l'UI, menu de gauche **Work Pools** → `gridcast-pool`.
   ✅ Tu dois voir : type *Process*, statut **Ready** (point vert), 1 worker en ligne (onglet *Workers*).
7. Menu **Deployments**.
   ✅ Tu dois voir : `retrain-weekly` (flow *retrain*) et `drift-daily` (flow *drift_check*), avec leur planning :
   *Every week on Monday at 3:00 AM* et *Every day at 6:00 AM* (fuseau Africa/Casablanca).
8. Clique sur `drift-daily` → bouton **Run** (en haut à droite) → **Quick run**.
   ✅ Tu dois voir : une notification « Flow run scheduled » ; dans la fenêtre 3, le worker récupère le run.
9. Menu **Runs** → clique sur le run qui vient d'apparaître.
   ✅ Tu dois voir : le graphe des tâches (`rolling-mape`), l'état **Completed** et l'onglet **Logs** avec une ligne par
   série (`ok`, `insufficient_data` ou `DRIFT`).
10. Onglet **Artifacts** du run → `drift-report`.
    ✅ Tu dois voir : un tableau série / champion / MAPE glissante / seuil / état.
11. (Long : ~10 min) Deployment `retrain-weekly` → **Run** → **Custom run** → coche `force` = *true* → **Submit**.
    ✅ Tu dois voir : les tâches `dvc repro prepare`, `dvc repro features`, `dvc repro train`, `dvc repro evaluate`,
    `register-challengers`, `quality-gates`, `promote` passer au vert une à une ; l'artefact `gates-report` avec ✅/❌ par
    série et par critère.
12. Menu **Flows** → `retrain` : historique des runs, durées, états.
13. Pour suspendre une planification : page du deployment → interrupteur **Schedule** (en haut) sur *off*.
14. Pour arrêter un run en cours : page du run → menu **⋮** → **Cancel**. Le run passe en *Cancelling* puis *Cancelled* :
    le worker tue le sous-processus. (Ne pas forcer l'état à *Cancelled* par l'API pendant que le run est *Pending* :
    le run démarre quand même.)

## 4. Vérification finale
- Les deux deployments existent avec leur schedule actif.
- Un run `drift_check` et (si fait) un run `retrain` sont **Completed**, leurs artefacts sont lisibles.
- Après un run `retrain`, MLflow (guide 04) montre de nouvelles versions et les alias mis à jour.

## 5. Captures à prendre pour le rapport
1. Liste des **Deployments** avec les schedules.
2. **Work Pool** `gridcast-pool` avec le worker en ligne.
3. Graphe d'un run `retrain` terminé (toutes les tâches vertes).
4. Onglet **Logs** d'une tâche `dvc repro train`.
5. Artefacts `gates-report` et `drift-report`.
6. Fenêtre du worker montrant la prise en charge du run.

## 6. Erreurs fréquentes et solutions
| Erreur | Cause | Solution |
|---|---|---|
| `make prefect-deploy` : *Cannot connect to Prefect API* | Serveur non lancé ou `PREFECT_API_URL` non défini | Étapes 1 et 3 |
| Run bloqué en **Late** / **Scheduled** | Aucun worker sur le pool | Lancer `make prefect-worker` (fenêtre 3) |
| `No module named gridcast` dans les logs | Worker lancé hors du `.venv` | Toujours passer par `make prefect-worker` |
| Tâche `dvc repro` en échec : `failed to reproduce` | Erreur dans une étape DVC | Lire le log de la tâche (25 dernières lignes de DVC) ; relancer `make repro` à la main |
| `database is locked` (MLflow) | Deux entraînements en même temps | Ne pas lancer `make repro` pendant un run `retrain` |
| Revenir au mode sans serveur | `PREFECT_API_URL` est défini | `prefect config unset PREFECT_API_URL` |

## 7. Ce que tu dois savoir expliquer à la soutenance
1. **Flow, task, deployment, work pool, worker ?** Le flow est la fonction Python orchestrée ; les tasks sont ses étapes
   (retry, logs, état) ; un deployment = flow + paramètres + planning, enregistré sur le serveur ; le work pool est une file
   de travail ; le worker la consomme et exécute les runs (ici en sous-processus local).
2. **Pourquoi Prefect appelle `dvc repro` ?** DVC reste la seule définition du pipeline ML et ne relance que les étapes dont les
   entrées ont changé ; Prefect ajoute la planification, les reprises, l'observabilité et l'enchaînement avec le registre.
3. **Comment `drift_check` déclenche-t-il `retrain` ?** Si la MAPE glissante dépasse `max(1,5 × MAPE de backtest, 5 %)`, il lance le
   deployment `retrain-weekly` avec `force=true` (`run_deployment`) ; sans serveur, il exécute `retrain` comme sous-flow.
4. **Que se passe-t-il si les gates échouent ?** Le run se termine (ce n'est pas une erreur technique), le champion reste en place,
   l'artefact `gates-report` indique quel critère a échoué.
5. **Pourquoi une MAPE glissante calculée seulement après `train_end` ?** Sur des données déjà vues, l'erreur est optimiste ;
   la dérive se mesure sur des données que le champion n'a jamais vues.

## 8. Fichier à sauvegarder
Rien à commiter (les deployments sont créés par `flows/deploy.py`, versionné). Captures dans `docs/captures/05_prefect/`.
