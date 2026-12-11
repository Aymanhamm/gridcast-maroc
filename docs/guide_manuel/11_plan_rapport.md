# Guide 11 — Plan détaillé du rapport

## 1. Objectif
Rédiger le rapport du projet GridCast Maroc (≈ 35 à 45 pages hors annexes) à partir des résultats et des captures
déjà produits. Ce guide donne le plan, ce que chaque section doit contenir, et **où trouver chaque chiffre et chaque capture**
dans le dépôt. Tu rédiges les analyses ; ne recopie pas les guides.

## 2. Prérequis
- Guides 02, 04, 05, 07, 08, 09 et 10 faits ; captures rangées dans `docs/captures/NN_nom/`.
- Le dépôt à jour : `git pull` ; `.venv\Scripts\python.exe -m dvc pull`.
- Les fichiers de résultats : `reports/metrics.json`, `reports/gates_report.json`, `reports/drift_report.json`,
  `reports/load_test_rolling_update.json`, `reports/load_test_broken_rollback.json`, `reports/plots/`,
  `data/live/state.json` (après le rejeu du guide 10).

## 3. Étapes : le plan, section par section
Pour chaque section : le contenu attendu, puis ✅ ce que la section doit montrer et les sources.

### 0. Pages liminaires (2 p.)
Page de titre (EMSI, filière, encadrant, année), remerciements, résumé FR + abstract EN (≈ 200 mots chacun : problème,
méthode, résultats chiffrés, apport MLOps), table des matières, liste des figures et des sigles (MAPE, DVC, CI, K8s…).

### 1. Introduction (2 p.)
Contexte : l'équilibre offre/demande du réseau électrique marocain et la prévision J+1 de la charge horaire. Problématique : passer d'un
notebook à un système qui s'entraîne, se valide, se déploie et se surveille seul. Objectifs, périmètre (7 séries,
contraintes : un PC sans GPU), plan du rapport.
✅ Une phrase-objectif mesurable : « prévoir les 24 h de J+1 avec une MAPE inférieure à la référence naïve d'au moins 10 % ».

### 2. Données (5 p.)
- Sources : UCI 849 (Tétouan 2017, 3 zones), UCI 1158 (Laâyoune, Boujdour, Foum El Oued 2022-2024), Marrakech 2023,
  météo Open-Meteo. Licences, unités (kW, A), pas de temps.
- Préparation : rééchantillonnage horaire, trous, valeurs aberrantes, jointure météo (`src/gridcast/data/`).
- Exploration : saisonnalité journalière et hebdomadaire, Ramadan, effet température. **Captures Orange** (guide 02).
- Versionnement DVC : `dvc.yaml`, `dvc.lock`, remote local ; figure du DAG (`dvc dag`).
✅ Un tableau des 7 séries (période, unité, nb d'heures, % manquant) ; les sources sont `params.yaml` et `data/processed/`.

### 3. Modélisation (6 p.)
- Variables (`src/gridcast/features/`) : retards J-1/J-7, moyennes glissantes, calendrier, météo de J+1.
- Validation : backtest à origine glissante, sans fuite (les variables de J+1 n'utilisent que J et avant).
- Modèles : référence naïve saisonnière, Ridge, LightGBM/FLAML, H2O AutoML ; budgets de temps (`params.yaml > train`).
- Résultats : tableau MAPE / RMSE par série et par modèle (`reports/metrics.json`), figures `reports/plots/`.
- Discussion : pourquoi Foum El Oued est la plus difficile, et l'intérêt réel d'H2O par rapport au coût.
✅ Le gain du meilleur modèle sur la référence, série par série, est chiffré.

### 4. Suivi des expériences et registre (4 p.)
MLflow : runs, paramètres, artefacts, signature ; registre avec alias `@champion` / `@challenger`.
**Captures MLflow** (guide 04) : comparaison des runs, registre, historique d'alias.
✅ La traçabilité complète d'une prévision : en-tête de réponse → version du modèle → run → commit Git et données DVC.

### 5. Validation automatique : quality gates (3 p.)
Règles (`params.yaml > gates`) : MAPE meilleure que le champion, gain sur la référence ≥ 10 %, latence p95 < 100 ms.
Promotion automatique ou refus. Extrait de `reports/gates_report.json` (refus de challengers de même qualité, puis
promotion après la vague de chaleur du guide 10).
✅ Un tableau « challenger vs champion » avec la décision.

### 6. Orchestration (3 p.)
Prefect : flows `retrain` et `drift_check`, deployments, work pool, planification hebdomadaire et quotidienne,
exécution en conteneur. **Captures Prefect** (guide 05).
✅ Le chronogramme d'un run `retrain` (durée de chaque tâche).

### 7. Service de prévision (4 p.)
FastAPI : endpoints (`docs/api.md`), authentification par clé hachée, limitation de débit, `/ready` après chargement et
préchauffage, métriques. Docker : images, docker-compose, limites mémoire.
✅ Les codes d'erreur (401 / 404 / 422 / 429 / 503) et la latence mesurée.

### 8. Déploiement Kubernetes (4 p.)
kind, Deployment (sondes, `maxUnavailable 0`, `preStop`, système de fichiers en lecture seule), Service, PDB.
Les deux démonstrations sous charge (`reports/load_test_*.json`) : rolling update sans erreur ; image cassée bloquée par
la readiness, puis rollback. Le correctif de drainage keep-alive (`Connection: close` pendant le `preStop`) est un bon exemple
de problème trouvé par la mesure. **Captures Kubernetes** (guide 09).
✅ Un tableau requêtes / erreurs / latences p50-p95-p99 / réponses par version, pour chaque démo.

### 9. Surveillance et dérive (4 p.)
Définition de la dérive (MAPE glissante sur les données postérieures à l'entraînement ; seuil
`max(1,5 × MAPE de backtest, 5 %)`). Simulateur : rejeu de 2017 semaine par semaine, vague de chaleur paramétrable.
Résultats du guide 10 : courbe de la MAPE glissante, alerte, réentraînement, décision des gates (`data/live/state.json`,
`reports/drift_report.json`).
Analyse honnête : à Tétouan en 2017, la charge **ne réagit pas** à la température d'un jour à l'autre (pente des
anomalies ≈ 0 %/°C). Le +3 %/°C de la vague est donc une **hypothèse de scénario** (climatisation), pas une mesure ; la pente
« estivale » observée (1 à 7 %/°C) mélange saison et tourisme.
✅ La figure « MAPE glissante vs seuil », avec la date de l'alerte.

### 10. Intégrations métier (2 p.)
Node-RED : flow d'alerte de pic et tableau de bord (guide 07). Application Flutter (guide 08). **Captures.**

### 11. Bilan (3 p.)
Ce qui marche, limites (données 2017, un seul PC, polling, pas de TLS, H2O absent du worker conteneurisé), coûts en
temps machine, pistes : prévision probabiliste, réentraînement déclenché par la dérive, GitOps (Argo CD), monitoring
Prometheus/Grafana sur `/metrics`.

### Annexes
Arborescence du dépôt, `params.yaml` commenté, extraits de code clés (gates, drift, warm-up), commandes de la démo
(guide 10), glossaire.

## 4. Vérification finale
- Chaque chiffre du rapport renvoie à un fichier de `reports/` ou à une capture.
- Chaque figure a un numéro, un titre et une phrase d'interprétation dans le texte.
- Les 4 outils « manuels » (Orange, MLflow UI, Node-RED, Flutter) apparaissent avec au moins une capture.

## 5. Captures à prendre
Aucune nouvelle : utiliser `docs/captures/`. Ajouter `dvc dag` et l'architecture (`docs/architecture.md`).

## 6. Erreurs fréquentes et solutions
| Erreur | Solution |
|---|---|
| Chiffres différents entre le rapport et `reports/` | Toujours relire `reports/*.json` du commit rendu ; ne pas recopier des valeurs d'un run conteneurisé (sans H2O) |
| Rapport qui raconte les outils au lieu des décisions | Pour chaque outil : quel problème il résout ici, et la preuve (chiffre, capture) |
| Sur-promesse sur la vague de chaleur | Dire clairement que la sensibilité est une hypothèse de scénario (section 9) |

## 7. Questions de soutenance auxquelles le rapport doit préparer
1. Pourquoi MAPE et pas RMSE comme critère de promotion ?
2. Comment évitez-vous la fuite de données dans le backtest ?
3. Que se passe-t-il si un challenger est meilleur en MAPE mais plus lent que 100 ms ?
4. Comment prouvez-vous le zéro erreur pendant un déploiement ?
5. La dérive simulée est-elle réaliste ? Comment la détecteriez-vous sur de vraies données ?

## 8. Fichier à sauvegarder
`docs/rapport/rapport_gridcast.docx` (ou `.pdf`), plus les sources des figures dans `docs/rapport/figures/`.
