# Guide 03 — Préparation et exploration avec KNIME (optionnel)

## 1. Objectif
Reproduire dans KNIME Analytics Platform une partie de la préparation et de l'exploration (profil horaire,
statistiques, corrélations, régression sur un split temporel). Cela montre que les résultats du pipeline Python
peuvent être retrouvés avec un outil visuel différent d'Orange.

## 2. Prérequis
- KNIME Analytics Platform 5.x (installeur Windows : `https://www.knime.com/downloads`), ~2 Go de disque.
- Fichier d'entrée : `D:\PROJECTS\gridcast-maroc\data\processed\features.csv` (produit par `make repro`).
- Optionnel : `D:\PROJECTS\gridcast-maroc\data\processed\hourly.parquet` n'est pas lisible sans extension ; utilise le CSV.

> Astuce : dans KNIME, cherche les nœuds par leur nom dans le **Node Repository** (en bas à gauche) et
> fais-les glisser dans l'éditeur. On relie un nœud en tirant son port de sortie (triangle noir) vers l'entrée du suivant.
> Chaque nœud se configure par double-clic, puis s'exécute avec **F7** (ou clic droit → *Execute*).

## 3. Étapes
1. **File → New… → New KNIME Workflow** → nom `gridcast_eda` → **Finish**.
2. Nœud **CSV Reader** → configure : *Input location* = le chemin de `features.csv` ; *Column delimiter* = `,` ;
   coche *Has column header*. Onglet **Transformation** : type de `timestamp` = *Local Date Time* (sinon String).
   Exécute.
   ✅ Tu dois voir : port de sortie vert ; clic droit → *File Table* → 77 025 lignes, 15 colonnes.
3. Nœud **Row Filter** → *Column* = `series_id`, *Matching criteria* = `tetouan-quads`, *Include matching rows*.
   ✅ Tu dois voir : 8 568 lignes en sortie.
4. Nœud **Statistics** (relié au Row Filter) → inclure toutes les colonnes numériques → exécuter → clic droit
   *Statistics View*.
   ✅ Tu dois voir : min, max, moyenne, écart type, valeurs manquantes (0) et histogrammes.
5. Nœud **GroupBy** → onglet *Groups* : `hour` ; onglet *Manual Aggregation* : `load` → *Mean*.
   ✅ Tu dois voir : 24 lignes (hour, Mean(load)).
6. Nœud **Line Plot** (relié au GroupBy) → *X axis* = `hour`, *Y axis* = `Mean(load)` → exécuter → *Open view*.
   ✅ Tu dois voir : le profil journalier moyen (creux vers 5-6 h, pic vers 20-21 h).
7. Nœud **Linear Correlation** (relié au Row Filter) → inclure les colonnes numériques → *Open view*.
   ✅ Tu dois voir : la matrice de corrélation ; forte corrélation `load` / `load_lag_24`.
8. Nœud **Partitioning** (relié au Row Filter) → *Relative* 75 % → **Take from top** (et non *Draw randomly*).
   Les lignes sont triées par date : les 25 % finaux servent de test.
9. Nœud **Linear Regression Learner** (entrée = sortie haute du Partitioning) → *Target* = `load` ;
   exclure `timestamp` et `series_id`.
10. Nœud **Regression Predictor** : entrée modèle = Learner, entrée données = sortie basse du Partitioning.
11. Nœud **Numeric Scorer** → *Reference column* = `load`, *Predicted column* = `Prediction (load)`.
    ✅ Tu dois voir : R², MAE, MSE, RMSE, **MAPE** (*mean absolute percentage error*).
12. (Facultatif) Ajoute **Random Forest Learner (Regression)** + **Random Forest Predictor (Regression)** + un second
    **Numeric Scorer** sur les mêmes partitions pour comparer.
13. **File → Export KNIME Workflow…** → `D:\PROJECTS\gridcast-maroc\knime\gridcast_eda.knwf`.

## 4. Vérification finale
Tous les nœuds sont verts ; le Numeric Scorer affiche une MAPE du même ordre que celle d'Orange et du pipeline.

## 5. Captures à prendre pour le rapport
1. Le workflow complet (tous les nœuds verts).
2. *Statistics View*.
3. Line Plot du profil horaire.
4. Matrice de corrélation.
5. Numeric Scorer (régression linéaire et Random Forest).

## 6. Erreurs fréquentes et solutions
| Erreur | Cause | Solution |
|---|---|---|
| Nœud jaune, impossible d'exécuter | Pas configuré | Double-clic → configurer → OK |
| `timestamp` en String | Type non converti | Onglet *Transformation* du CSV Reader, ou nœud **String to Date&Time** |
| MAPE très faible et suspecte | Partition aléatoire | Partitioning → **Take from top** |
| `Prediction (load)` absente | Predictor relié à la mauvaise partition | Données de test = sortie basse du Partitioning |

## 7. Ce que tu dois savoir expliquer à la soutenance
1. **Pourquoi « Take from top » ?** Respecter l'ordre temporel : on teste sur des données postérieures à l'entraînement.
2. **Différence KNIME / Orange ?** Les deux sont visuels ; KNIME est plus orienté ETL et industrialisation de flux,
   Orange plus orienté exploration et enseignement.
3. **Pourquoi industrialiser en Python plutôt qu'en KNIME ?** Versionnement Git/DVC, tests, conteneurs, API, Kubernetes.

## 8. Fichier à sauvegarder
`knime/gridcast_eda.knwf` (export du workflow). Captures dans `docs/captures/03_knime/`.
