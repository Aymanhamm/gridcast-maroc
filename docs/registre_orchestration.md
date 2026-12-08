# Registre, quality gates et orchestration (Sprint 3)

## 1. Cycle de vie d'un modèle

```
train (DVC) ──> register ──> @challenger ──> gates.py ──┬─ PASS ─> promote ─> @champion (ancien : tag retired_at)
                                                         └─ FAIL ─> champion inchangé (rapport JSON, code de sortie 1)
```

| Élément | Où | Détail |
|---|---|---|
| Modèles enregistrés | MLflow Model Registry (`mlflow.db`) | un par série : `load-<series_id>` (`load-tetouan-quads`, …, `load-marrakech`) |
| Candidats au registre | `params.yaml > registry.candidate_models` | `ridge`, `flaml` (servables sans JVM ; H2O reste un benchmark) |
| Challenger | `src/gridcast/registry/register.py` | meilleur candidat (MAPE de backtest) du dernier entraînement → nouvelle version + alias `challenger` |
| Tags de version | idem | `model`, `run_id`, `mape`, `rmse`, `peak_mape`, `gain_vs_baseline_pct`, `train_end`, `data_md5` |
| Quality gates | `src/gridcast/gates/gates.py` | voir §2 ; rapport `reports/gates_report.json` |
| Promotion | `src/gridcast/registry/promote.py` | alias `champion` → challenger qui a passé les gates ; `--rollback <série>` |

## 2. Quality gates

Pour chaque série, la promotion n'a lieu que si :

1. **MAPE(challenger) < MAPE(champion)** — MAPE du backtest walk-forward (tags des versions). Sans champion
   (premier déploiement) le critère passe et est marqué `bootstrap`.
2. **Gain sur la baseline J−7 ≥ X %** — `gates.min_gain_vs_baseline_pct` (10 %).
3. **Latence p95 < 100 ms** — `gates.max_latency_p95_ms`, mesurée sur 50 prédictions d'une journée (24 lignes)
   avec le modèle pyfunc chargé depuis le registre.

Sortie : code 0 si toutes les séries passent, 1 si au moins une échoue, 2 s'il n'y a aucun challenger.

**Observé :**
- Premier passage : 6 séries promues ; Marrakech **refusée pour la latence** (p95 = 142 ms). Cause : la Random Forest
  FLAML prédisait avec `n_jobs=-1` (démarrage d'un pool de threads à chaque appel). Correctif d'inférence : `n_jobs=1`
  à l'export → p95 ≈ 53 ms, promue au réentraînement suivant.
- Réentraînement sur les mêmes données : MAPE identiques à 4 décimales (entraînement reproductible) → critère 1
  refusé pour les 6 séries, champions conservés. C'est le comportement voulu : pas de changement sans amélioration.
- Réentraînement suivant (exécuté par le worker Prefect) : la recherche FLAML est bornée **en temps**, donc le nombre de
  configurations essayées dépend de la charge de la machine. Laâyoune a trouvé une meilleure configuration
  (4,35 % < 4,43 %) → **promue (v3)** ; Marrakech une moins bonne (8,75 % > 8,58 %) → **refusée**. Les gates laissent passer
  une amélioration et bloquent une régression.
- Piste d'amélioration : exiger un gain minimal (ex. 2 % relatifs) pour éviter de promouvoir des écarts de l'ordre du bruit.

**Limite (à discuter dans le rapport)** : les MAPE comparées viennent chacune du backtest de leur propre entraînement ;
si les données ont changé, les fenêtres de test diffèrent. Une évaluation sur une fenêtre commune de données récentes
non vues par les deux modèles serait plus stricte.

## 3. Détection de dérive (`src/gridcast/monitoring/drift.py`)

- Observations après `train_end` du champion uniquement (données jamais vues), fenêtre glissante de 7 jours.
- Dérive si `MAPE glissante > max(1,5 × MAPE de backtest du champion, 5 %)` (`params.yaml > drift`).
- Rapport `reports/drift_report.json` (aussi lu par l'API pour `/metrics`).
- Test isolé (Tétouan Quads entraîné jusqu'au 30/11/2017) : décembre normal → MAPE glissante 3,31 % (seuil 5,05 %),
  pas de dérive ; décembre avec vague de chaleur simulée (+15 % de charge, +5 °C à partir du 20/12) → 11,26 % → **DRIFT**.

## 4. Orchestration Prefect (`flows/`)

| Flow | Deployment | Planning | Étapes |
|---|---|---|---|
| `retrain` | `retrain/retrain-weekly` | lundi 03:00 (Africa/Casablanca) | `dvc repro prepare` → `features` → `train` (`-f -s` si `force`) → `evaluate` → register → gates → promote |
| `drift_check` | `drift_check/drift-daily` | tous les jours 06:00 | MAPE glissante → si dérive : `run_deployment(retrain-weekly, force=True)` (sinon sous-flow) |

- Work pool `gridcast-pool` de type *process* ; worker : `make prefect-worker`.
- Artefacts Prefect : tableau `gates-report` (✅/❌ par critère) et `drift-report`.
- Vérifié : deployments créés avec leur cron et fuseau ; `drift-daily` exécuté par le worker (*Completed*) ;
  `retrain-weekly` déclenché par `run_deployment` et exécuté par le worker.
