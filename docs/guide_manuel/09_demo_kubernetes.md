# Guide 09 — Démo Kubernetes (kind) : déploiement, rolling update sans coupure, rollback

## 1. Objectif
Déployer l'API GridCast sur un cluster Kubernetes local (kind) avec 2 réplicas, puis montrer devant le jury :
1. une **mise à jour progressive** (v1 → v2) pendant un test de charge, **sans aucune requête en erreur** ;
2. une **release cassée** (`api:broken`) bloquée automatiquement par la *readiness probe*, puis un **rollback**.

## 2. Prérequis
- Guides 00 (kind, kubectl, Docker Desktop) et 04 faits ; Docker Desktop démarré, **8 Go de RAM** au moins pour Docker
  (*Settings → Resources*).
- MLflow démarré avec des champions dans le registre : `make mlflow-up`, puis `http://localhost:5000` → **Models**
  montre 7 modèles `load-…` avec l'alias `@champion` (sinon : `make retrain FORCE=1`).
- `.env` contient `GRIDCAST_API_KEY_HASHES` et `.secrets\demo_api_key.txt` la clé correspondante (guide de l'API,
  `docs/api.md`).
- Libère de la RAM : `docker compose stop api prefect-worker prefect-server` (garde seulement `mlflow`).
- Port **8095** libre (le 8080 est souvent pris par un service Windows) :
  `Get-NetTCPConnection -LocalPort 8095 -State Listen` ne doit rien afficher.
- **Deux fenêtres PowerShell** dans `D:\PROJECTS\gridcast-maroc`. Prévoir **20 min** pour la préparation (étapes 1-3)
  et **8 min** pour la démo (étapes 4-9).

## 3. Étapes
### Préparation (avant la soutenance)
1. **Fenêtre 2 — cluster, images, déploiement :**
   ```powershell
   make k8s-all
   ```
   Durées mesurées : création du cluster ~2 min (≈ 4 min la première fois : téléchargement de `kindest/node`),
   construction des 3 images ~1 min, **chargement dans kind ~6-8 min**, déploiement ~2 min.
   ✅ Tu dois voir à la fin : `deployment "gridcast-api" successfully rolled out`, puis 2 pods `1/1 Running`
   avec l'image `gridcast/api:v1`, et `API: http://127.0.0.1:8095`.
2. Vérifie l'API à travers Kubernetes :
   ```powershell
   curl.exe http://127.0.0.1:8095/health
   curl.exe http://127.0.0.1:8095/ready
   ```
   ✅ Tu dois voir : `"image":"v1"` et un nom de pod `gridcast-api-…` ; puis `{"ready":true,"loaded":7,"expected":7,…}`.
3. Ouvre `http://127.0.0.1:8095/docs` → **Authorize** → colle la clé de `.secrets\demo_api_key.txt` → `GET /forecast`
   avec `city=laayoune`, `date=2024-05-20` → **Execute**.
   ✅ Tu dois voir : 24 valeurs, `"model": {"name": "load-laayoune", "version": …}` et, dans les en-têtes de réponse,
   `x-gridcast-image: v1` et `x-served-by: gridcast-api-…`.

### Démo 1 — rolling update sans coupure (~4 min)
4. **Fenêtre 1 — test de charge** (laisse-le tourner) :
   ```powershell
   make load-test DURATION=300
   ```
   ✅ Tu dois voir toutes les 5 s une ligne `~10 req/s errors=0 status: 200=… | release: v1=… | pods: 2`.
5. **Fenêtre 2 — nouvelle version :**
   ```powershell
   make k8s-release TAG=v2
   ```
   ✅ Tu dois voir : `deployment "gridcast-api" successfully rolled out` (2 à 4 min), l'image `gridcast/api:v2`, et dans
   l'historique `release gridcast/api:v2`.
   ✅ Dans la fenêtre 1 : `release: v1=…, v2=…` pendant la mise à jour, puis seulement `v2`, **toujours `errors=0`**.
   À dire : *maxSurge 1 crée un 3e pod ; il ne reçoit du trafic qu'après `/ready` = 200 (modèles chargés et préchauffés) ;
   maxUnavailable 0 garantit qu'on ne descend jamais sous 2 pods prêts ; le `preStop` laisse 5 s au Service pour retirer
   l'ancien pod avant son arrêt.*

### Démo 2 — release cassée et rollback (~3 min)
6. Si le test de charge de l'étape 4 est terminé, relance-le (fenêtre 1) : `make load-test DURATION=300`.
7. **Fenêtre 2 :**
   ```powershell
   make k8s-broken
   ```
   ✅ Tu dois voir pendant 75 s : un pod `gridcast/api:broken` avec `false` (jamais prêt) et les 2 pods `v2` avec `true` ;
   puis `rollout finished: False (expected: False…)`, `rollout undo`, `successfully rolled out`, image `gridcast/api:v2`.
   ✅ Dans la fenêtre 1 : **aucune ligne avec `release: broken`**, `errors=0`.
   À dire : *l'image cassée démarre (`/health` = 200) mais ne charge jamais ses modèles (`/ready` = 503) ; Kubernetes ne
   lui envoie donc aucun trafic et ne supprime aucun ancien pod ; `kubectl rollout undo` revient à la révision précédente.
   Sans action, `progressDeadlineSeconds: 180` marque la release en échec (`ProgressDeadlineExceeded`).*
8. Montre l'historique des révisions :
   ```powershell
   kubectl -n gridcast rollout history deployment/gridcast-api
   ```
   ✅ Tu dois voir : les révisions `release gridcast/api:broken` puis `release gridcast/api:v2`.
9. Fin du test de charge (fenêtre 1).
   ✅ Tu dois voir : `RESULT: PASS - 0 failed request(s) out of …`.

### Après la démo
10. Arrêt du cluster (libère ~2 Go) : `make k8s-down`. ✅ `Deleted nodes: ["gridcast-control-plane"]`.

## 4. Vérification finale
- `make k8s-status` : `deployment.apps/gridcast-api 2/2`, image `gridcast/api:v2`, 2 pods `Running`.
- Les deux tests de charge se terminent par `RESULT: PASS` (0 erreur).
- `curl.exe http://127.0.0.1:8095/health` renvoie `"image":"v2"`.

## 5. Captures à prendre pour le rapport
1. `make k8s-status` après le déploiement initial (2 pods v1, Service NodePort 30080).
2. Fenêtre du test de charge pendant le rolling update (lignes `release: v1=…, v2=…`, `errors=0`).
3. Sortie de `make k8s-broken` montrant le pod `broken` à `false` et les pods `v2` à `true`.
4. `kubectl -n gridcast rollout history deployment/gridcast-api`.
5. Résumé JSON du test de charge (`by_release`, `by_pod`, `latency_ms`, `RESULT: PASS`).
6. Swagger sur `http://127.0.0.1:8095/docs` avec l'en-tête `x-served-by`.

## 6. Erreurs fréquentes et solutions
| Erreur | Cause | Solution |
|---|---|---|
| `ports are not available: … 8095` | Port pris | Changer `hostPort` dans `k8s/kind-config.yaml` **et** `kubernetes.base_url` dans `params.yaml`, puis `make k8s-down` et `make k8s-all` |
| Pods `0/1` qui restent non prêts, `/ready` : `"loaded":0` | MLflow arrêté ou registre vide | `make mlflow-up` ; vérifier les 7 champions sur `http://localhost:5000` ; `kubectl -n gridcast logs deploy/gridcast-api` |
| `ErrImageNeverPull` / `ErrImagePull` | Images non chargées dans kind | `.venv\Scripts\python.exe scripts\k8s.py load` |
| `401` sur `/forecast` | Secret absent ou clé différente de `.env` | `.venv\Scripts\python.exe scripts\k8s.py secret` puis `kubectl -n gridcast rollout restart deployment/gridcast-api` |
| `OOMKilled` / pods `Pending` | Pas assez de RAM pour Docker | Arrêter les autres conteneurs ; Docker Desktop → 8 Go |
| Test de charge : `error:ConnectError` partout | Cluster arrêté ou mauvais port | `make k8s-status` ; vérifier `http://127.0.0.1:8095/health` |
| `429` dans le test de charge | Limite de débit | `GRIDCAST_RATE_LIMIT` dans `k8s/configmap.yaml` (600/min par pod) puis `kubectl apply -k k8s/` |
| La release v2 reste bloquée | Pod v2 jamais prêt | `kubectl -n gridcast describe pod <pod>` (Events) et `logs` ; `make k8s-rollback` |

## 7. Ce que tu dois savoir expliquer à la soutenance
1. **Liveness, readiness, startup ?** *Startup* : le processus répond (`/health`) ; *liveness* : s'il ne répond plus, le pod est
   redémarré ; *readiness* : tant que `/ready` = 503 (modèles non chargés ou préchauffage en cours), le pod est retiré du Service.
2. **Pourquoi `maxUnavailable: 0` et `maxSurge: 1` ?** On garde toujours 2 pods prêts et on n'ajoute qu'un pod à la fois
   (économie de RAM sur un laptop) : capacité constante pendant la mise à jour.
3. **Pourquoi aucune erreur pendant l'arrêt d'un ancien pod ?** Le `preStop` (5 s) laisse le Service retirer l'endpoint avant
   que uvicorn s'arrête proprement ; les requêtes en cours se terminent (grace period 30 s).
4. **Comment la release cassée est-elle détectée ?** Par la readiness probe, pas par un humain : le pod n'est jamais prêt, donc
   le déploiement ne progresse pas et l'ancienne version continue de servir ; on revient en arrière avec `rollout undo`.
5. **Où sont les secrets ?** Le Secret `gridcast-api-keys` contient seulement les empreintes SHA-256 des clés ; il est créé
   depuis `.env` (jamais commité) par `scripts/k8s.py secret`. La configuration non secrète est dans la ConfigMap.
6. **Comment les pods obtiennent-ils les modèles ?** Au démarrage, depuis le registre MLflow (`models:/load-<série>@champion`),
   via le Service `mlflow` (ExternalName vers le serveur MLflow de docker-compose) ; l'image ne contient aucun modèle, donc
   une promotion de champion ne demande pas de reconstruire l'image (`kubectl rollout restart` suffit).
7. **Ressources ?** Requests 250m CPU / 384 Mi, limits 1 CPU / 768 Mi par pod ; mesuré : ~280 Mi avec 7 modèles.

## 8. Fichier à sauvegarder
Les manifests sont versionnés (`k8s/`). Sauvegarde les résumés JSON des tests de charge :
```powershell
.venv\Scripts\python.exe scripts\load_test.py --duration 300 --out reports\load_test_rolling_update.json
```
Captures dans `docs/captures/09_kubernetes/`.
