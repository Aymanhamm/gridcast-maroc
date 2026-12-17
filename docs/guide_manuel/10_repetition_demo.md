# Guide 10 — Répétition de la démo (8 étapes chronométrées)

## 1. Objectif
Répéter la démonstration complète de la soutenance, de la donnée à l'alerte métier, en **≈ 15 minutes à l'écran** (le réentraînement de l'étape 5 tourne en fond, ≈ 20 min), avec un
chronomètre par étape. `scripts/demo.py` exécute les commandes de chaque étape et affiche ce qu'il faut montrer ; toi,
tu commentes et tu montres les interfaces. Fais au moins **deux répétitions complètes** avant la soutenance.

| # | Étape | Budget | Commande |
|---|---|---|---|
| 1 | `dvc status` + DAG : pipeline reproductible | 2 min | `python scripts/demo.py 1` |
| 2 | Orchestration Prefect et runs MLflow | 3 min | `python scripts/demo.py 2` |
| 3 | `/forecast` dans Swagger puis dans Flutter | 3 min | `python scripts/demo.py 3` |
| 4 | Vague de chaleur simulée, alerte de dérive | 3 min | `python scripts/demo.py 4` |
| 5 | Réentraînement et quality gates | 4 min | `python scripts/demo.py 5` |
| 6 | Rolling update sans erreur | 4 min | `python scripts/demo.py 6` |
| 7 | Image cassée et rollback | 4 min | `python scripts/demo.py 7` |
| 8 | Alerte de pic Node-RED | 2 min | à la main (guide 07) |

Les budgets sont dans `params.yaml > demo.budget_min`. `python scripts/demo.py --list` affiche le déroulé complet.

## 2. Prérequis
- Guides 00 à 09 faits ; guide 07 (flow Node-RED) et guide 08 (app Flutter) au moins une fois.
- 16 Go de RAM : ferme navigateur superflu, IDE, Teams… Docker Desktop lancé. **Arrête les conteneurs des autres
  projets** (`docker ps` : Spark, Kafka, Jupyter, MinIO…) : à la répétition, avec eux + kind + H2O, la JVM d'H2O a manqué
  de mémoire (`hs_err_pid*.log`). Depuis, un candidat de benchmark qui plante est ignoré et le réentraînement continue.
- **Préparation la veille (≈ 45 min, hors chrono)**, dans une fenêtre PowerShell à la racine du projet :
  ```powershell
  cd D:\PROJECTS\gridcast-maroc
  .venv\Scripts\Activate.ps1
  make up                         # mlflow + api + prefect (≈ 1 min) ; /ready = 200 après ≈ 40 s
  python -m prefect config set PREFECT_API_URL=http://127.0.0.1:4200/api   # runs locaux visibles dans l'UI (guide 05)
  make sim-reset; make sim-init   # rejeu remis au 2017-10-01
  make retrain                    # champions entraînés avant le 2017-10-01 (≈ 20 min)
  make sim-bootstrap              # @champion = ces modèles (jour 1 de production)
  make sim-step                   # une semaine normale (pour montrer « pas de dérive »)
  docker compose restart api      # l'API charge les champions au démarrage : recharge ceux du bootstrap
  ```
  ✅ Tu dois voir : `sim-bootstrap` → `load-tetouan-quads@champion -> vN (trained until 2017-09-30 23:00:00)` ;
  `sim-step` → `clock = 2017-10-08`.
- **Juste avant la démo (≈ 10 min)** : `make k8s-all` dans une 2ᵉ fenêtre (cluster kind en v1) ; l'émulateur Android
  lancé avec l'app (guide 08) ; Node-RED lancé (guide 07, étape 2) ; onglets ouverts : MLflow `:5000`, Prefect `:4200`,
  Swagger `:8000/docs`, Node-RED `:1880` et `:1880/ui`.

## 3. Étapes
1. **DVC** — `python scripts/demo.py 1` (`dvc status` puis `dvc dag`, ≈ 40 s)
   ✅ Tu dois voir : `train: changed params` (le rejeu a avancé `train.cutoff` : de nouvelles données sont arrivées), les
   autres étapes absentes de `dvc status` (données et features à jour), puis le DAG
   `clean → weather → prepare → features → train → evaluate`. Dis : « chaque sortie est liée au code, aux paramètres et aux
   données qui l'ont produite ; DVC sait exactement quoi recalculer, et seulement ça. » Ne lance pas `make repro` ici :
   il réentraînerait (≈ 20 min).
2. **Prefect et MLflow** — `python scripts/demo.py 2`
   ✅ Tu dois voir : le flow `drift_check` en `Completed` avec `No drift detected` (semaine normale). Montre dans Prefect
   le run `retrain` de la préparation (≈ 20 min ; tâches `dvc repro train`, `register-challengers`, `quality-gates`,
   `promote`), puis dans MLflow les runs par série et le registre avec `@champion` (tag `promoted_by: simulator-bootstrap`).
3. **Prévision** — `python scripts/demo.py 3`
   ✅ Tu dois voir : `{"ready":true,...}` puis le JSON de 24 valeurs pour `tetouan / quads`, avec `"date":"2017-10-08"`
   (le « demain » du rejeu) et la version du modèle. Même requête dans Swagger (**Authorize** avec la clé), puis dans l'app
   Flutter : mêmes valeurs.
4. **Vague de chaleur et dérive** — `python scripts/demo.py 4`
   ✅ Tu dois voir : `Heatwave scheduled: 2017-10-16 -> 2017-10-21, +6.0 degC, load +18.0 %`, `clock = 2017-10-22`, puis
   `Drift detected for ['tetouan-quads', 'tetouan-boussafou']` (MAPE glissante ≈ 8 % > seuil ≈ 6,7 %), tandis que
   `tetouan-smir` reste sous son seuil (≈ 7,2 % < 9,2 %). Montre `reports/drift_report.json`.
   Dis : « +3 %/°C est une **hypothèse de scénario** ; dans les données 2017, la charge ne réagit pas à la température d'un
   jour à l'autre. »
5. **Réentraînement et gates** — `python scripts/demo.py 5`
   ⚠ Le réentraînement complet dure **≈ 20 min** sur ce PC. En démo : lance-le, montre le run Prefect en cours, puis
   passe à l'étape 6 et reviens commenter le tableau des gates (artefact `gates-report` dans Prefect) à la fin. Si le temps
   manque : montre le résultat de la répétition (`reports/simulation_heatwave.json`).
   ✅ Tu dois voir : pour chaque série, challenger vs champion (MAPE, gain sur la référence, latence p95) et `PASS`/`FAIL` ;
   `Promoted: {...}` pour les séries qui passent. Dans MLflow : `@champion` a changé pour ces séries.
   L'API Docker charge les champions au démarrage : `docker compose restart api` pour servir le nouveau (sur Kubernetes,
   c'est le rolling update de l'étape 6 qui le fait, sans coupure).
6. **Rolling update** — `python scripts/demo.py 6` (dans une 2ᵉ fenêtre : `kubectl -n gridcast get pods -w`)
   ✅ Tu dois voir : de nouveaux pods v2 créés un par un, les anciens arrêtés seulement quand les nouveaux sont prêts, et
   `RESULT: PASS - 0 failed request(s)` avec des réponses `v1` puis `v2`.
7. **Image cassée et rollback** — `python scripts/demo.py 7`
   ✅ Tu dois voir : un pod `broken` `0/1` (readiness jamais OK), les pods v2 toujours `1/1` et servant le trafic, puis
   le rollback vers la révision précédente (`rollout history`).
8. **Node-RED** — dans l'éditeur Node-RED, clique sur le nœud `inject`.
   ✅ Tu dois voir : `ALERTE pic` ou `Pas d'alerte` dans Debug, la courbe sur `/ui` ; pour forcer l'alerte, seuil à 5 %
   (guide 07, étape 12, à préparer avant).

**Après chaque répétition** (remise à zéro du rejeu) :
```powershell
make sim-reset                    # supprime data/live, vide train.cutoff
git restore --source=HEAD --staged --worktree -- reports dvc.lock params.yaml
.venv\Scripts\python.exe -m dvc checkout --force
make k8s-down
```
✅ `git status` ne montre plus de fichier modifié dans `reports/` ni `params.yaml`. Le registre MLflow garde
l'historique (c'est voulu : il trace les promotions de la démo).

## 4. Vérification finale
- Les 8 étapes passent sans erreur, chacune dans son budget (`⏱ … (OK)` affiché par `scripts/demo.py`).
- Tu sais quoi dire pendant les ≈ 20 min de réentraînement (étape 5) sans attendre l'écran.

## 5. Captures à prendre pour le rapport
1. Sortie de l'étape 4 (vague de chaleur + `Drift detected`).
2. Tableau des gates de l'étape 5 (artefact Prefect).
3. Historique d'alias MLflow après la promotion.
4. Sortie du test de charge de l'étape 6 (`RESULT: PASS`).

## 6. Erreurs fréquentes et solutions
| Erreur | Cause | Solution |
|---|---|---|
| `no challenger trained before 2017-10-01` (bootstrap) | `make retrain` pas fait après `sim-init` | `make retrain` puis `make sim-bootstrap` |
| `heatwave starts before the replay clock` | Rejeu déjà après le 16/10 | `make sim-reset`, puis refaire la préparation |
| Pas de dérive à l'étape 4 | Étape 4 déjà jouée (le champion a été réentraîné) | Remise à zéro, puis préparation |
| `database is locked` (MLflow) | Deux entraînements en même temps | Un seul `retrain` à la fois |
| `/forecast` renvoie 2017-12-31 | `data/live` absent (le rejeu n'a pas été initialisé) | `make sim-init` |
| Étape 6 : `RESULT: FAIL` | Cluster déjà en v2 ou pods pas prêts | `make k8s-status` ; refaire `make k8s-all` |
| Machine lente / swap | RAM saturée (kind + Docker + émulateur + H2O) | Ne pas lancer l'émulateur pendant le réentraînement ; `params.yaml > models.h2o.enabled: false` pour la démo |

## 7. Ce que tu dois savoir expliquer à la soutenance
1. **Pourquoi rejouer 2017 ?** On n'a pas de flux temps réel : le rejeu fait « arriver » les semaines une à une, et le
   champion ne voit que le passé (`train.cutoff`).
2. **Comment la dérive est-elle mesurée ?** MAPE glissante (7 jours) du champion sur les données postérieures à son
   entraînement, comparée à `max(1,5 × MAPE de backtest, 5 %)`.
3. **Pourquoi smir ne dérive pas ?** Sa MAPE de backtest est plus haute, donc son seuil aussi (9,2 %) : la même vague
   ne le dépasse pas. Le seuil est relatif à la qualité attendue de chaque modèle.
4. **Et si le challenger est moins bon ?** Les gates le refusent : le champion reste en place (`FAIL`), traçable dans
   `gates_report.json` et dans Prefect.
5. **Comment le déploiement reste-t-il sans erreur ?** `maxUnavailable 0`, readiness après préchauffage, `preStop` avec
   drainage des connexions keep-alive (`Connection: close`) : le correctif a été trouvé grâce au test de charge
   (1 erreur sur 5269 avant, 0 après).

## 8. Fichier à sauvegarder
Rien de nouveau à commiter. Note tes temps réels par étape dans le tableau du §1 (pour le rapport, section Bilan).

## 9. Répétition complète du 13/12/2026 — temps mesurés
Faite de bout en bout sur ce PC (i5, 16 Go), Docker + kind, avec d'autres conteneurs Docker actifs.

| Étape | Temps mesuré | Résultat |
|---|---|---|
| Préparation : reset + `sim-init` | 1 min | `clock = 2017-10-01` |
| Préparation : `make retrain` | **23 min** | champions entraînés jusqu'au 2017-09-30 |
| Préparation : `sim-bootstrap`, `sim-step`, restart API | 2 min | `@champion -> v8 (trained until 2017-09-30 23:00:00)` |
| Préparation : `make k8s-all` (build des 3 images + cluster) | **12 min** | 2 pods v1 prêts |
| 1. DVC (`dvc status` + DAG) | 0,6 min | `train` seul à refaire |
| 2. Prefect / MLflow, `drift_check` | 1,2 min | `No drift detected` |
| 3. Prévision API | 0,1 min | 24 valeurs pour le 2017-10-08, modèle v8 |
| 4. Vague de chaleur + dérive | 1,3 min | `Drift detected for ['tetouan-quads', 'tetouan-boussafou']` |
| 5. Réentraînement + gates | **17 à 38 min** | 1ʳᵉ répétition : gates passées, `Promoted: {'tetouan-quads': '7'}` |
| 6. Rolling update sous charge | 3,3 à 3,7 min | `RESULT: PASS - 0 failed request(s)`, réponses v1 puis v2 |
| 7. Image cassée + rollback | 1,7 min | pod `broken` jamais prêt, retour en v2 |
| 8. Node-RED | 0,5 min | inject + tableau de bord `/ui` |

Total à l'écran (hors réentraînement) : **≈ 10 min**. Problèmes trouvés par la répétition et corrigés dans le code :
port 8090 pris par un autre projet (kind passe sur **8095**) ; `k8s-rollback` après `k8s-broken` annulait le rollback
(rollback désormais idempotent) ; connexion MLflow coupée pendant un long entraînement (création de run réessayée) ;
JVM H2O à court de RAM (candidat de benchmark ignoré au lieu d'arrêter tout le réentraînement) ; étape 1 qui
réentraînait (remplacée par `dvc status`).
