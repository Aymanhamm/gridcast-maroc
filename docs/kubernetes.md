# Déploiement Kubernetes (Sprint 5)

Cluster local **kind** (un nœud), API GridCast en 2 réplicas, registre MLflow resté dans docker-compose.
Démo pas à pas : [guide 09](guide_manuel/09_demo_kubernetes.md).

## 1. Architecture

```
navigateur / load_test.py ──► 127.0.0.1:8095 ──► NodePort 30080 ──► Service gridcast-api ──► pods gridcast-api (×2)
                                                                                                   │ models:/load-*@champion
                                                     Service mlflow (ExternalName) ──► host.docker.internal:5000 (MLflow, docker-compose)
```

| Fichier (`k8s/`) | Objet | Points clés |
|---|---|---|
| `kind-config.yaml` | cluster `gridcast` | 1 nœud ; port 30080 publié sur `127.0.0.1:8095` |
| `namespace.yaml` | Namespace `gridcast` | |
| `configmap.yaml` | ConfigMap `gridcast-api-config` | URI MLflow, alias, limite de débit, CORS |
| `secret.example.yaml` | modèle du Secret `gridcast-api-keys` | **non appliqué** : le vrai Secret est créé depuis `.env` par `scripts/k8s.py secret` |
| `mlflow-service.yaml` | Service `mlflow` (ExternalName) | les pods utilisent `http://mlflow:5000` comme dans docker-compose |
| `deployment.yaml` | Deployment `gridcast-api` | 2 réplicas, `maxUnavailable: 0`, `maxSurge: 1`, 3 probes, ressources, `preStop`, sécurité |
| `service.yaml` | Service NodePort + PodDisruptionBudget | `minAvailable: 1` |
| `kustomization.yaml` | `kubectl apply -k k8s/` | |

Paramètres des scripts (cluster, tags, URL, délais, requêtes du test de charge) : `params.yaml` → `kubernetes`, `load_test`.

## 2. Choix

- **Probes** : `startupProbe` et `livenessProbe` sur `/health` (le processus répond) ; `readinessProbe` sur `/ready`, qui
  ne passe à 200 qu'après le chargement des 7 champions **et** un préchauffage (une prévision par série sur les données
  stockées, sans réseau). Mesuré : sans préchauffage, les premières requêtes d'un nouveau pod prenaient 1 à 5 s.
- **Rolling update** : `maxUnavailable: 0` + `maxSurge: 1` = toujours 2 pods prêts, un seul pod de plus pendant la mise à
  jour ; `minReadySeconds: 5` ; `preStop: sleep 5` + `terminationGracePeriodSeconds: 30` pour que le Service retire
  l'endpoint avant l'arrêt d'uvicorn.
- **Release cassée** : l'image `gridcast/api:broken` (`--build-arg SIMULATE_BROKEN=true`) démarre mais ne charge jamais ses
  modèles. La readiness bloque la release, les anciens pods continuent de servir ; `progressDeadlineSeconds: 180` marque
  l'échec ; `kubectl rollout undo` revient en arrière.
- **Version visible** : chaque image porte son tag (`--build-arg IMAGE_TAG=v2`), renvoyé par `/health` et par les en-têtes
  `X-Gridcast-Image` et `X-Served-By` (nom du pod) : le test de charge montre quelle release et quel pod ont répondu.
- **Sécurité** : utilisateur non root (10001), système de fichiers racine en lecture seule (`/tmp` en `emptyDir` pour
  les artefacts MLflow), aucune capability, seccomp `RuntimeDefault`. Le Secret ne contient que des empreintes SHA-256.
- **Ressources** : requests 250m / 384 Mi, limits 1 CPU / 768 Mi par pod (mesuré : ~280 Mi).

## 3. Résultats mesurés (i5 10e gén., 16 Go, Docker 8 Go)

| Scénario | Requêtes | Erreurs | Débit | Latence p50 / p95 | Répartition |
|---|---|---|---|---|---|
| Rolling update v1 → v2 sous charge (200 s, 4 clients) | 2 067 | **0** | 10,3 req/s | 349 / 703 ms | v1 1 735, v2 332 |
| Release `broken` + rollback sous charge (300 s, 4 clients) | 2 984 | **0** | 9,9 req/s | 323 / 1 011 ms | v2 2 984, **0 réponse `broken`** |

Résumés JSON : `reports/load_test_rolling_update.json`, `reports/load_test_broken_rollback.json`.

Durées : création du cluster ~2 min, chargement des 3 images dans kind ~6-8 min, déploiement ~2 min, rolling update
2-4 min, rollback immédiat (les pods v2 n'ont jamais été arrêtés).

La latence de l'API (~150 ms en requête isolée, ~350 ms sous charge) est dominée par la reconstruction des features
(pandas) sur le CPU partagé du nœud kind ; la prédiction elle-même prend ~7 ms (gate de latence, Sprint 3).
