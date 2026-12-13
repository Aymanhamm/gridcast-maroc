# GridCast Maroc — explication complète du projet et des technologies

Ce document est fait pour **comprendre et défendre** le projet à l'oral. Pour chaque brique : ce que c'est, pourquoi on
l'utilise ici, comment elle est utilisée dans le dépôt, les chiffres obtenus et les questions probables du jury.

---

## 1. Le problème en une minute

L'opérateur du réseau électrique doit savoir **la veille** combien d'électricité sera consommée **heure par heure** le
lendemain (J+1). Il doit produire ou acheter exactement ce qui sera consommé : trop, c'est du gaspillage ; pas assez,
c'est le délestage. On parle de **prévision de charge J+1**.

GridCast Maroc prévoit les 24 valeurs horaires du lendemain pour **7 séries marocaines** :

| Série | Source | Période | Unité |
|---|---|---|---|
| Tétouan — Quads, Smir, Boussafou (3 zones) | UCI 849 | 2017 | kW |
| Laâyoune, Boujdour, Foum El Oued | UCI 1158 | 2022-2024 | A (courant) |
| Marrakech | jeu 2023 | 2023 | — |

À cela s'ajoute la **météo** horaire (température, humidité, vent) d'Open-Meteo, car la consommation dépend du temps
(climatisation, chauffage).

**Le vrai sujet n'est pas le modèle, c'est le MLOps** : passer d'un notebook qui marche une fois à un système qui
s'entraîne, se valide, se déploie, se surveille et se corrige **tout seul**, de façon **reproductible et traçable**.

---

## 2. Vue d'ensemble : le cycle de vie

```
données ──DVC──► features ──► entraînement (MLflow) ──► registre + quality gates ──► API (Docker / Kubernetes)
   ▲                                                                                          │
   │                                   Prefect (orchestration)                                ▼
   └──── simulateur de production ──► surveillance de dérive ──► réentraînement ──► clients (Flutter, Node-RED)
```

1. **DVC** versionne les données et décrit le pipeline (qui produit quoi, à partir de quoi).
2. **MLflow** enregistre chaque entraînement (paramètres, métriques, modèle) et gère le **registre** des modèles.
3. Les **quality gates** décident automatiquement si un nouveau modèle remplace l'ancien.
4. **Prefect** orchestre : réentraînement hebdomadaire, contrôle de dérive quotidien.
5. **FastAPI** sert les prévisions ; **Docker** l'emballe ; **Kubernetes** la déploie sans coupure.
6. Le **simulateur** rejoue 2017 comme si les données arrivaient en direct, avec une **vague de chaleur** pour provoquer
   une dérive.
7. **Flutter** (Android + web) et **Node-RED** consomment l'API.

---

## 3. Les données (`src/gridcast/data/`, `docs/donnees.md`)

- **Nettoyage** : tout est remis au pas horaire, les trous courts sont interpolés, les valeurs aberrantes écartées, les
  heures manquantes signalées (`reports/data_quality.json`).
- **Météo** : l'API *archive* d'Open-Meteo pour l'historique ; à l'inférence, la météo du jour prévu vient de
  l'historique si elle existe, sinon de l'API *forecast* (jours récents ou futurs) ou *archive* (jours anciens).
- **Variables (features)** — une ligne par heure :
  - **retards** : charge à la même heure la veille (J-1, 24 h) et la semaine précédente (J-7, 168 h) ;
  - **moyenne glissante** des 24 heures précédentes, décalée de 24 h ;
  - **calendrier** : heure, jour de la semaine, mois, week-end, jours fériés, **Ramadan** ;
  - **météo** du jour prévu.

**Règle d'or : pas de fuite de données.** Au moment de prévoir J+1, on ne connaît pas la charge de J+1. Tous les
retards font donc ≥ 24 h, et à l'inférence la charge du jour prévu est **effacée** avant le calcul (c'est testé).

> Question probable : « Pourquoi pas un retard de 1 heure ? » → Parce qu'on prévoit tout le lendemain d'un coup, la
> veille : la valeur d'il y a 1 heure n'existe pas encore pour 23 des 24 heures.

---

## 4. DVC — Data Version Control

**Ce que c'est** : Git pour les données et les pipelines. Git versionne le code ; DVC versionne les gros fichiers en
stockant leur empreinte (md5) dans Git et le contenu dans un *remote* (ici un dossier local
`D:/PROJECTS/dvc-storage/gridcast-maroc`).

**Comment c'est utilisé** : `dvc.yaml` décrit 6 étapes :

```
clean → weather → prepare → features → train → evaluate
```

Chaque étape déclare ses entrées (code, données, **paramètres** de `params.yaml`) et ses sorties. `dvc repro` ne relance
que ce qui a changé ; `dvc.lock` enregistre l'empreinte exacte de tout ce qui a produit chaque sortie.

**Pourquoi c'est important** : n'importe qui peut refaire exactement le même modèle avec `git checkout <commit>` puis
`dvc pull` et `dvc repro`. C'est la **reproductibilité**.

> Question probable : « Différence entre Git et DVC ? » → Git stocke le code et les petites métadonnées ; DVC stocke les
> fichiers lourds hors de Git et sait quelles étapes recalculer.

---

## 5. Les modèles et le backtest (`src/gridcast/models/`)

Quatre candidats par série :

| Modèle | Idée | Rôle |
|---|---|---|
| **Référence naïve J-7** | « demain à 18 h = la semaine dernière à 18 h » | le minimum à battre |
| **Ridge** | régression linéaire régularisée | simple, rapide, robuste |
| **FLAML** | AutoML léger : cherche le meilleur parmi LightGBM, XGBoost et Random Forest en 30 s | bon compromis |
| **H2O AutoML** | AutoML plus lourd (machine Java) | comparaison seulement, non servi par l'API |

**Backtest glissant (walk-forward)** : on entraîne sur les mois 1..k et on teste sur le mois k+1, puis on avance d'un
mois (6 plis). C'est l'évaluation honnête d'une série temporelle : on ne teste jamais sur du passé déjà vu.

**Métrique principale : MAPE** (erreur absolue moyenne en %), lisible par un métier (« on se trompe de 4 % »)
et comparable entre séries d'unités différentes (kW, A).

**Résultats (MAPE du backtest, `reports/metrics.json`)** :

| Série | Naïf J-7 | Ridge | FLAML | H2O | Meilleur gain vs naïf |
|---|---|---|---|---|---|
| Tétouan Quads | 4,51 | 4,08 | 3,90 | **3,50** | 22 % |
| Tétouan Smir | 6,43 | 5,28 | 5,60 | **5,13** | 20 % |
| Tétouan Boussafou | 9,84 | **5,32** | 7,21 | 6,77 | 46 % |
| Laâyoune | 6,33 | 4,52 | 4,65 | **4,28** | 32 % |
| Boujdour | 11,02 | 7,29 | 7,23 | **7,20** | 35 % |
| Foum El Oued | 25,80 | **14,94** | 15,72 | 16,70 | 42 % |
| Marrakech | 11,92 | 9,48 | **8,75** | 8,88 | 27 % |

Tous les modèles battent la référence. Foum El Oued est la plus difficile (petit réseau, charge très irrégulière).
Ridge gagne parfois : un modèle simple bien nourri en variables peut battre l'AutoML.

> Question probable : « Pourquoi H2O n'est-il pas servi ? » → Il demande une machine Java (2-3 Go de RAM) dans chaque
> pod ; le gain est faible par rapport à FLAML/Ridge. On le garde comme étalon de comparaison.

---

## 6. MLflow — suivi et registre (`src/gridcast/registry/`)

**Suivi (tracking)** : chaque entraînement crée un *run* avec ses paramètres, ses métriques (MAPE, RMSE, erreur sur le
pic, gain vs référence), ses graphiques et le modèle sérialisé (format `pyfunc`). On compare les runs dans l'interface
`http://localhost:5000`.

**Registre (Model Registry)** : un modèle enregistré par série (`load-<série>`), avec des **versions** et des **alias** :
- `@champion` = la version servie en production ;
- `@challenger` = la dernière version candidate.

Chaque version porte des tags : `train_end` (dernière heure vue à l'entraînement), `data_md5`, `run_id`, métriques,
`promoted_at`, `promoted_by`. **Traçabilité complète** : une prévision de l'API indique la version → le run → le commit
Git et l'empreinte des données.

> Question probable : « Pourquoi des alias plutôt que les stages Staging/Production ? » → Les stages sont dépréciés dans
> MLflow ; les alias sont plus souples (plusieurs alias, n'importe quel nom).

---

## 7. Quality gates (`src/gridcast/gates/`)

Un challenger ne devient champion que s'il passe **trois contrôles** (`params.yaml > gates`) :

1. **MAPE meilleure que celle du champion actuel** ;
2. **gain ≥ 10 % sur la référence naïve** (sinon le modèle n'apporte rien) ;
3. **latence p95 < 100 ms** pour une prévision de 24 h (mesurée sur 50 appels).

Résultat écrit dans `reports/gates_report.json` et en tableau dans Prefect. Si un contrôle échoue, le champion reste en
place : **aucune régression ne part en production sans décision explicite**.

Exemple réel (simulation) : après la vague de chaleur, quads et smir ont été promus, **boussafou refusé**
(4,56 % contre 4,45 % pour le champion).

---

## 8. Prefect — orchestration (`flows/`)

**Ce que c'est** : un orchestrateur de workflows Python (comme Airflow, en plus léger). On écrit des `@flow` et des
`@task`, Prefect gère la planification, les reprises, les logs et une interface (`http://localhost:4200`).

**Deux flows** :
- `retrain` (déploiement `retrain-weekly`, chaque semaine) : `dvc repro` (prepare → features → train → evaluate),
  enregistrement des challengers, gates, promotion ;
- `drift_check` (déploiement `drift-daily`, chaque jour) : calcule la dérive et **déclenche `retrain` si besoin**.

Un **worker** dans un conteneur (work pool `gridcast-pool`) exécute les runs.

> Question probable : « Pourquoi Prefect et pas un cron ? » → Un cron lance un script ; Prefect donne l'historique de
> chaque exécution, l'état de chaque tâche, les reprises en cas d'erreur, les paramètres et le déclenchement d'un flow
> par un autre.

---

## 9. L'API — FastAPI (`api/`, `docs/api.md`)

| Endpoint | Rôle |
|---|---|
| `GET /forecast?city=&zone=&date=` | 24 valeurs horaires, pic, version du modèle, source météo (sans `date` : J+1) |
| `GET /models` | champions chargés, leurs versions et les dates prévisibles de chaque série |
| `GET /health` | le processus vit (sonde *liveness*) |
| `GET /ready` | les 7 modèles sont chargés **et préchauffés** (sonde *readiness*) |
| `GET /metrics` | métriques Prometheus |
| `/docs` | Swagger, documentation interactive |

**Sécurité** :
- clé `X-API-Key`, dont seule l'**empreinte SHA-256** est stockée dans la configuration ;
- limite de débit par clé (60 requêtes/min) ;
- CORS restreint aux clients connus (Node-RED, app web) ;
- conteneur en utilisateur non-root et système de fichiers en lecture seule (Kubernetes).

**Codes d'erreur** :

| Code | Signification |
|---|---|
| 401 | clé absente ou invalide |
| 404 | série inconnue |
| 422 | date invalide ou historique insuffisant |
| 429 | limite de débit dépassée |
| 503 | modèle pas encore chargé, ou météo indisponible |

**Préchauffage** : au démarrage, l'API fait une prévision par série avant de se déclarer prête. Sans lui, les premières
requêtes d'un nouveau pod prenaient 1 à 5 s.

---

## 10. Docker et docker-compose (`docker/`, `docker-compose.yml`)

**Docker** emballe une application et ses dépendances dans une **image** ; un **conteneur** est une image en marche.
Même comportement sur toutes les machines.

**docker-compose** lance la pile complète :

| Service | Rôle | Port |
|---|---|---|
| `mlflow` | serveur de suivi et registre | 5000 |
| `api` | API FastAPI | 8000 |
| `prefect-server` | serveur et interface Prefect | 4200 |
| `prefect-worker` | worker Prefect | — |
| `web` | app Flutter web (nginx) | 8081 |

Chaque service a une **limite mémoire** et un **healthcheck**.

---

## 11. Kubernetes avec kind (`k8s/`, `docs/kubernetes.md`)

**Kubernetes** orchestre des conteneurs : il garde le nombre voulu de copies (réplicas), redémarre ce qui tombe et met à
jour sans coupure. **kind** (Kubernetes in Docker) crée un vrai cluster sur le PC.

**Objets utilisés** :
- **Deployment** : 2 réplicas de l'API ;
- **Service NodePort** : un seul point d'entrée (`127.0.0.1:8095`) qui répartit les requêtes ;
- **ConfigMap** (paramètres) et **Secret** (empreintes des clés) ;
- **PodDisruptionBudget** : au moins un pod toujours disponible.

**Déploiement sans coupure (rolling update)** :
- `maxUnavailable: 0`, `maxSurge: 1` : on ajoute un nouveau pod avant d'en retirer un ancien ;
- **readiness probe** sur `/ready` : un pod ne reçoit du trafic qu'une fois les modèles chargés et préchauffés ;
- **preStop** : avant l'arrêt, le pod répond `Connection: close` pendant 10 s ; les clients se reconnectent ailleurs.

**Résultats mesurés sous charge** (`reports/load_test_*.json`) :

| Scénario | Requêtes | Erreurs | Réponses par version |
|---|---|---|---|
| Rolling update v1 → v2 | 3652 | **0** | 1671 v1, puis 1981 v2 |
| Image cassée puis rollback | 3946 | **0** | 3946 v2, aucune réponse de `broken` |

**Correctif trouvé grâce à la mesure** : la première mesure donnait 1 erreur sur 5269. Un client réutilisait une
connexion *keep-alive* qu'un pod en arrêt fermait. Le drainage `Connection: close` a corrigé le problème (0 erreur).
C'est un bon exemple à raconter : **on ne prouve pas l'absence de coupure, on la mesure**.

**Image cassée** : son pod ne devient jamais *ready*, donc Kubernetes ne lui envoie aucun trafic et n'arrête pas les
anciens pods. On revient en arrière avec `kubectl rollout undo`.

---

## 12. Surveillance de la dérive et simulateur (`src/gridcast/monitoring/`, `simulator/`)

**Dérive (drift)** : le monde change (canicule, nouveaux usages) et le modèle se trompe de plus en plus. On mesure la
**MAPE glissante sur 7 jours** du champion sur les données **arrivées après son entraînement** (`train_end`), et on la
compare à un seuil :

```
seuil = max(1,5 × MAPE du champion en backtest, 5 %)
```

Le seuil est relatif à la qualité attendue de chaque modèle (smir est naturellement moins précis, son seuil est plus
haut), avec un plancher de 5 % pour éviter les fausses alertes.

**Le simulateur** (`simulator/replay.py`) rejoue Tétouan 2017 **semaine par semaine** à partir du 1ᵉʳ octobre, comme si les
compteurs envoyaient les données en direct :
- `init` : prépare le « magasin live » (`data/live/`) et limite l'entraînement aux données antérieures (`train.cutoff`) ;
- `step` : fait « arriver » une semaine ; l'API prévoit alors le « demain » du rejeu ;
- `--heatwave` : ajoute **+6 °C** du 16 au 21 octobre et **+3 % de charge par °C** (+18 %).

**Résultats réels** (`reports/simulation_heatwave.json`) :

| Moment | Quads | Smir | Boussafou |
|---|---|---|---|
| Semaine normale (champions v4) | 3,3 % / seuil 6,7 → OK | 3,7 % / 9,2 → OK | 3,1 % / 6,7 → OK |
| Après la vague de chaleur | **8,1 % / 6,7 → DÉRIVE** | 7,2 % / 9,2 → OK | **7,9 % / 6,7 → DÉRIVE** |
| Réentraînement + gates | promu v5 | promu v5 | **refusé**, reste en v4 |
| Semaine suivante | 7,6 % / 6,3 → encore au-dessus | 5,2 % → OK | 5,8 % → OK |

**Deux points d'honnêteté scientifique à dire au jury :**
1. Dans les données 2017, la charge de Tétouan **ne réagit pas** à la température d'un jour à l'autre (pente ≈ 0 %/°C).
   Le +3 %/°C est une **hypothèse de scénario** (climatisation), pas une mesure. La pente « été vs hiver » (1 à 7 %/°C)
   mélange chaleur et saison touristique.
2. Une semaine après la vague, quads dérive encore : ses variables **J-7** pointent sur les jours de canicule
   (**effet d'écho**). Un modèle avec des retards hebdomadaires « se souvient » d'un choc pendant une semaine.

---

## 13. Les clients

### Application Flutter (`mobile/gridcast_app/`) — Android **et** web
**Flutter** (Google, langage Dart) produit une application Android, iOS, web ou desktop à partir du **même code**.
- **Écran principal** : choix de la série et du jour (J+1 par défaut, ou un jour choisi dans un calendrier limité aux
  dates valides, que l'application lit sur `GET /models`), bouton « Prévoir ». L'écran affiche ensuite :
  - quatre indicateurs : pic (et son heure), moyenne, creux, écart pic / moyenne ;
  - la courbe des 24 h avec le pic marqué, puis le détail des 24 valeurs ;
  - la version du modèle, la source météo et le pod qui a répondu ;
  - une **alerte de pic** si le pic dépasse la moyenne du jour de plus de X %.
- **Dates valides** : il faut les 8 jours de mesures qui précèdent le jour prévu. Tétouan : 09/01/2017 → 31/12/2017 ;
  Laâyoune, Boujdour, Foum El Oued : 23/09/2022 → 24/05/2024 ; Marrakech : 18/01/2023 → 09/01/2024. En production,
  la borne de fin avance chaque jour avec les nouvelles mesures.
- **Erreurs expliquées** : clé invalide, API éteinte, date sans historique… chacune avec ce qu'il faut faire.
- **Réglages** : URL de l'API, clé et seuil, stockés sur l'appareil.
- **Android** : APK, émulateur (`10.0.2.2` = le PC vu depuis l'émulateur).
- **Web** : `http://localhost:8081` (service `web` de docker-compose).
- Tests : `flutter test` (client HTTP simulé).

### Node-RED (`nodered/flows.json`)
Outil d'intégration visuel (IBM, Node.js), très utilisé dans l'industrie et l'IoT. Le flow :

```
inject (toutes les heures) → change (URL + clé) → http request GET /forecast → function (pic)
   → switch (pic > seuil ?) → debug « ALERTE pic » + notification ; → tableau de bord (courbe + texte)
```

La clé et le seuil viennent de **variables d'environnement**, jamais du flow. Lancement : `.\nodered\start.ps1`,
tableau de bord : `http://127.0.0.1:1880/ui`.

---

## 14. Paramètres et secrets

- **Tout paramètre est dans `params.yaml`** : séries et coordonnées, seuils de nettoyage, plis du backtest, budgets des
  modèles, gates, dérive, Kubernetes, simulateur, démo.
- **Secrets** : `.env` et `.secrets/` (ignorés par Git), Secret Kubernetes. Le dépôt ne contient que des exemples
  (`.env.example`, `k8s/secret.example.yaml`).

---

## 15. Tests et qualité

- **47 tests pytest**, sur ces thèmes :
  - nettoyage et variables (dont l'absence de fuite) ;
  - modèles et gates ;
  - dérive ;
  - API (codes d'erreur, préchauffage sans réseau, drainage, météo archive ou forecast) ;
  - simulateur.
- **5 tests Flutter** (client, dates valides, message d'erreur, alerte de pic).
- **Tests de charge** pendant les déploiements Kubernetes.

---

## 16. Limites et améliorations possibles

| Limite actuelle | Amélioration possible |
|---|---|
| Données anciennes (2017, 2022-2024), pas de flux temps réel | — (le simulateur compense pour la démo) |
| Un seul PC : kind et non un vrai cluster ; pas de TLS ; MLflow en SQLite | — |
| H2O absent du worker conteneurisé (RAM) | — |
| Prévision ponctuelle | Prévision **probabiliste** (intervalles), utile au gestionnaire de réseau |
| Alerte par interrogation horaire | Webhook ou file de messages |
| Déploiement lancé à la main | **GitOps** (Argo CD) |
| `/metrics` exposé mais pas exploité | Tableaux Prometheus/Grafana |

---

## 17. Questions probables du jury (avec réponses courtes)

0. **Est-ce utilisable dans la vraie vie, au jour le jour ?** Oui. Chaque jour, les mesures de la veille arrivent
   (compteurs / SCADA du gestionnaire de réseau), l'API les lit automatiquement, prévoit demain avec la **prévision
   météo** Open-Meteo, Prefect contrôle la dérive chaque jour et réentraîne chaque semaine, et un nouveau modèle n'est
   servi que s'il est meilleur, sans coupure. Le simulateur prouve ce fonctionnement en rejouant 2017 comme un flux réel
   (canicule → dérive détectée → réentraînement → promotion). Pour la mise en service, on remplace le simulateur par un
   connecteur vers les compteurs ; le reste ne change pas.

1. **Pourquoi MAPE ?** Lisible en %, comparable entre séries d'unités différentes. Limite : instable si la charge est
   proche de 0 ; on suit aussi RMSE et l'erreur sur le pic.
2. **Comment éviter la fuite de données ?** Retards ≥ 24 h, charge du jour prévu effacée à l'inférence (testé), backtest
   glissant sans mélange temporel.
3. **Que se passe-t-il si le nouveau modèle est moins bon ?** Les gates le refusent, le champion reste ; c'est arrivé
   (boussafou).
4. **Comment prouvez-vous le zéro coupure ?** Par un test de charge pendant le déploiement : 0 erreur sur 3652 requêtes.
5. **Comment détecter une dérive sans les vraies valeurs ?** On ne peut pas mesurer l'erreur avant de connaître la
   charge réelle. On peut surveiller la dérive des **entrées** (température hors norme), puis confirmer avec la MAPE
   quand les mesures arrivent (le lendemain).
6. **Pourquoi deux réplicas ?** Pour qu'un pod puisse être remplacé pendant que l'autre sert, et tolérer une panne.
7. **Comment une prévision est-elle traçable ?** Réponse API → version du modèle → run MLflow → commit Git et
   empreinte des données DVC.
