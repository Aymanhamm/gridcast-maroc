# Guide 02 — Exploration des données et comparaison de modèles avec Orange

> **Déjà fait** : `orange/build_workflow.py` construit ce workflow avec les vrais widgets d'Orange (même enchaînement
> que ci-dessous), l'exécute sur les données du projet, enregistre `orange/eda_gridcast.ows` et les captures de
> `docs/captures/02_orange/`. Relancer : `C:\Users\<toi>\AppData\Local\Programs\Orange\python.exe orange\build_workflow.py`.
> Résultat Test and Score (Tétouan Quads, test oct.-déc.) : régression linéaire 3,16 %, Random Forest ≈ 3,4 %,
> kNN 3,59 % de MAPE. Ce guide reste valable pour refaire ou montrer l'exploration à la main.

## 1. Objectif
Construire dans Orange un workflow d'exploration (EDA) du jeu de features de GridCast, puis comparer trois modèles
simples (régression linéaire, Random Forest, kNN) sur un découpage **temporel**. Le workflow produit les graphiques
d'analyse du rapport et une comparaison « no-code » qui recoupe les résultats du pipeline Python (MLflow).

## 2. Prérequis
- Orange 3 installé (version ≥ 3.34) : `pip install orange3` dans un environnement **séparé** du projet,
  ou l'installeur Windows de `https://orangedatamining.com/download/`. Lancer avec `orange-canvas` ou l'icône Orange.
- `make repro` exécuté (Sprint 2) : le fichier d'entrée existe :
  `D:\PROJECTS\gridcast-maroc\data\processed\features.csv` (~8 Mo, 77 025 lignes, 15 colonnes).
- Colonnes du CSV :

| Colonne | Rôle dans Orange | Description |
|---|---|---|
| `timestamp` | meta | début de l'heure prévue |
| `series_id` | meta (ou feature catégorielle pour filtrer) | série : `tetouan-quads`, `laayoune`, … |
| `load_lag_24`, `load_lag_168` | feature | charge à J-1 et J-7, même heure |
| `load_roll24_lag24` | feature | moyenne des 24 h finissant à t-24 h |
| `hour`, `dayofweek`, `month` | feature | calendrier (0-23, 0 = lundi, 1-12) |
| `is_weekend`, `is_holiday`, `is_ramadan` | feature | indicateurs 0/1 |
| `temperature`, `humidity`, `wind_speed` | feature | météo à l'heure prévue |
| `load` | **target** | charge à prévoir (kW ou A selon la série) |

> Astuce Orange : pour ajouter un widget, clique dans le canevas vide et **tape son nom** (recherche),
> ou prends-le dans la barre de gauche. Pour relier deux widgets, fais glisser le demi-cercle de droite
> du premier vers le demi-cercle de gauche du second.

## 3. Étapes

### A. Charger les données
1. Lance Orange → **File → New** (workflow vide).
2. Ajoute le widget **File** (catégorie *Data*). Double-clique dessus.
3. Clique sur l'icône dossier `…` → sélectionne `data\processed\features.csv` → **Ouvrir**.
   ✅ Tu dois voir : *77025 instance(s), 13 feature(s)…* dans la zone d'information.
4. Dans le tableau des colonnes du widget File, modifie la colonne **Role** :
   - `timestamp` → **meta** (type *datetime*) ;
   - `series_id` → **meta** (type *categorical*) ;
   - `load` → **target** ;
   - tout le reste → **feature** (type *numeric*).
   Clique **Apply**.
   ✅ Tu dois voir : *Target: numeric* et 2 meta attributes.

### B. Filtrer une série (les unités diffèrent entre séries)
5. Ajoute **Select Rows** (catégorie *Transform* ou *Data*). Relie **File → Select Rows**.
6. Ouvre-le → **Add Condition** → `series_id` **is** `tetouan-quads`. Coche **Send automatically**.
   ✅ Tu dois voir : *Out: 8568 instances*.
   Renomme le widget (F2) en `Select Rows - tetouan-quads`.

### C. Exploration
7. **Data Table** : relie *Select Rows → Data Table*. Ouvre-le.
   ✅ Tu dois voir : 8 568 lignes, colonnes colorées par rôle (target en dernier).
8. **Column Statistics** (nom dans les versions récentes d'Orange ; s'appelait **Feature Statistics** avant) :
   relie *Select Rows → Column Statistics*.
   ✅ Tu dois voir : une ligne par variable avec moyenne, dispersion, min, max et % de valeurs manquantes (0 %).
9. **Distributions** : relie *Select Rows → Distributions*. Choisis **Variable : load**, **Split by : is_weekend**,
   coche **Stack columns**. Fais une 2ᵉ capture avec **Split by : is_ramadan**.
   ✅ Tu dois voir : deux histogrammes superposés (jours ouvrés vs week-end).
10. **Scatter Plot** : relie *Select Rows → Scatter Plot*. **Axis x : temperature**, **Axis y : load**,
    **Color : hour**. Puis un second réglage : **Axis x : load_lag_24**, **Axis y : load**.
    ✅ Tu dois voir : un nuage en « U » ou croissant (charge vs température) et un nuage très proche de la diagonale (lag J-1).
11. **Line Plot (charge par heure)** — profil journalier moyen :
    a. Ajoute **Pivot Table** (catégorie *Data/Transform*). Relie *Select Rows → Pivot Table*.
    b. Règle **Rows : dayofweek**, **Columns : hour**, **Values : load**, **Aggregations : Mean** (décoche *Count*).
    c. Ajoute **Line Plot** (catégorie *Visualize*). Relie *Pivot Table → Line Plot* en choisissant la sortie
       **Pivot Table** (double-clique sur le lien pour choisir le signal).
    d. Dans Line Plot : sélectionne les 24 colonnes d'heures, **Group by : dayofweek**, coche **Lines** et **Mean**.
    ✅ Tu dois voir : 7 courbes (une par jour de la semaine) sur 24 heures, avec un creux la nuit et un pic le soir.
12. **Correlations** : relie *Select Rows → Correlations*. Choisis **Pearson correlation**.
    ✅ Tu dois voir : la liste des paires triées ; en tête `load_lag_24 – load` (≈ 0,9+).

### D. Comparaison de modèles (découpage temporel)
13. Ajoute deux **Select Rows** après `Select Rows - tetouan-quads` :
    - `Train` : condition `month` **is at most** `9` → ✅ *6384 instances* ;
    - `Test`  : condition `month` **is at least** `10` → ✅ *2184 instances*.
14. Ajoute les learners (catégorie *Model*) : **Linear Regression**, **Random Forest** (Number of trees : 100),
    **kNN** (Number of neighbors : 10, Metric : Euclidean, Weight : Distance). Garde les autres réglages par défaut.
15. Ajoute **Test and Score** (catégorie *Evaluate*). Relie :
    - `Train` → Test and Score (signal **Data**) ;
    - `Test` → Test and Score (signal **Test Data**, double-clique sur le lien pour le choisir) ;
    - chaque learner → Test and Score (signal **Learner**).
16. Ouvre Test and Score → coche **Test on test data**. Clic droit sur l'en-tête du tableau des scores →
    coche **MAPE** si elle n'apparaît pas (garde aussi RMSE, MAE, R2).
    ✅ Tu dois voir : 3 lignes (une par modèle) avec MSE, RMSE, MAE, MAPE, R2.
17. (Facultatif) Ajoute **Predictions** (*Evaluate*) relié à `Test` et aux 3 learners, puis **Line Plot** ou
    **Scatter Plot** `load` vs prédiction pour visualiser les erreurs.
18. Refais les étapes 6 et 13-16 pour une série du Sud (ex. `laayoune`) : comme elle couvre 2022-2024,
    utilise pour le test une condition sur **timestamp** (*is after* `2024-01-01`) au lieu de `month`.

### E. Sauvegarde
19. **File → Save As…** → `D:\PROJECTS\gridcast-maroc\orange\eda_gridcast.ows`.

## 4. Vérification finale
- Le fichier `orange\eda_gridcast.ows` existe ; le rouvrir dans Orange recharge le workflow et les widgets affichent
  des données sans avertissement jaune.
- Test and Score montre trois modèles avec une MAPE plausible (quelques %) ; la régression linéaire et la
  Random Forest doivent battre kNN.
- Compare la MAPE d'Orange à celle du pipeline (`reports/metrics.json`, MLflow) : même ordre de grandeur.

## 5. Captures à prendre pour le rapport (et ce qu'il faut en dire)
| # | Capture | À interpréter dans le rapport |
|---|---|---|
| 1 | Le workflow complet dans le canevas | Architecture de l'analyse, séparation EDA / modélisation |
| 2 | Column Statistics (ex-Feature Statistics) | Ordres de grandeur, absence de valeurs manquantes après nettoyage |
| 3 | Distributions de `load` split par `is_weekend` | Charge plus faible le week-end ? Écart en % |
| 4 | Distributions split par `is_ramadan` | Effet du Ramadan (décalage des usages vers la nuit) |
| 5 | Scatter `temperature` vs `load` | Relation non linéaire (chauffage / climatisation) ; justifie des modèles non linéaires |
| 6 | Scatter `load_lag_24` vs `load` | Forte autocorrélation journalière ; justifie la baseline et les lags |
| 7 | Line Plot profil horaire par jour de semaine | Pic du soir, creux de nuit, différence vendredi/week-end |
| 8 | Correlations (Pearson) | Variables les plus informatives ; corrélation entre lags (colinéarité → Ridge) |
| 9 | Test and Score (Tétouan Quads) | Comparaison des 3 modèles, MAPE ; pourquoi un split temporel |
| 10 | Test and Score (Laâyoune) | Les conclusions tiennent-elles pour une série en ampères ? |

## 6. Erreurs fréquentes et solutions
| Erreur | Cause | Solution |
|---|---|---|
| Test and Score : *No target variable* | `load` n'est pas marquée target | Widget File → Role de `load` = target → Apply |
| `timestamp` traité comme texte | Type mal détecté | Widget File → Type = datetime, Role = meta |
| Échelle illisible dans les graphiques | Séries en kW et en A mélangées | Toujours filtrer une seule série (Select Rows) |
| Test and Score fait une validation croisée | Option par défaut | Cocher **Test on test data** et relier `Test` au signal *Test Data* |
| Line Plot vide | Mauvais signal relié depuis Pivot Table | Double-clic sur le lien → sortie *Pivot Table* |
| Orange très lent | 77 000 lignes × 3 learners | Travailler sur une seule série ; Random Forest à 100 arbres maximum |

## 7. Ce que tu dois savoir expliquer à la soutenance
1. **Pourquoi pas de validation croisée aléatoire ?** Les lignes sont des heures consécutives : un split aléatoire mélange
   passé et futur, les lags « voient » le futur et la MAPE est trop optimiste. On entraîne sur le passé, on teste sur le futur
   (dans le pipeline : backtesting walk-forward mensuel).
2. **Pourquoi des lags d'au moins 24 h ?** La prévision de J+1 est faite à la fin de J : la charge des heures de J+1 n'est pas
   connue. Avec des lags ≥ 24 h, un seul modèle prévoit les 24 heures sans récursion (pas d'accumulation d'erreurs).
3. **Que montrent les corrélations ?** `load_lag_24` et `load_roll24_lag24` sont très corrélés à la cible, mais aussi entre eux
   (colinéarité) : d'où la régularisation Ridge plutôt qu'une régression linéaire simple dans le pipeline.
4. **Pourquoi la MAPE comme métrique principale ?** Elle est sans unité : elle compare des séries en kW et en ampères.
   Limite : elle explose quand la charge réelle est proche de 0 (d'où le traitement des zéros au nettoyage).
5. **Orange vs pipeline Python ?** Orange sert à explorer et à prototyper vite ; le pipeline Python est versionné (DVC),
   traçable (MLflow), automatisable (Prefect) et déployable : c'est lui qui va en production.

## 8. Fichier à sauvegarder
`orange/eda_gridcast.ows` (commité dans Git : c'est un petit fichier XML). Captures dans `docs/captures/02_orange/`.

Noms attendus par la présentation (diapositives Orange) : `01_workflow.png`, `05_scatter_temperature.png`,
`06_scatter_lag24.png`, `07_profil_horaire.png`, `08_correlations.png`, `09_test_and_score.png`. Une fois ces fichiers
en place, la présentation peut être régénérée (`docs/presentation/source/`), ou les captures collées dans PowerPoint
à la place des cadres « Capture Orange à insérer ».
