# Guide 01 — Téléchargement manuel des données (secours)

> Sur ton poste, le téléchargement automatique a **réussi** (`make ingest`). Ce guide ne sert que si
> `make ingest` échoue (réseau, proxy, changement de lien sur le site UCI).

## 1. Objectif
Placer les deux jeux de données bruts dans `data/raw/` à la main, puis les versionner avec DVC, pour que
le pipeline `make repro` puisse tourner même si les scripts d'ingestion ne peuvent pas télécharger.

## 2. Prérequis
- Guide 00 terminé (`make setup` OK).
- Un navigateur web.
- Chemins attendus (définis dans `params.yaml > data`) :
  - `D:\PROJECTS\gridcast-maroc\data\raw\tetouan_uci849.csv`
  - `D:\PROJECTS\gridcast-maroc\data\raw\Data Morocco.xlsx` (nom exact, avec l'espace)

## 3. Étapes

### A. Jeu UCI 1158 (Maroc)
1. Ouvre `https://archive.ics.uci.edu/dataset/1158`.
   ✅ Tu dois voir : le titre *High-Resolution Load Dataset from Smart Meters Across Various Cities in Morocco*.
2. Clique sur le bouton **DOWNLOAD** (en haut à droite de la fiche).
   ✅ Tu dois voir : un fichier `high-resolution+load+dataset+from+smart+meters+across+various+cities+in+morocco.zip` (~21,4 Mo).
3. Clic droit sur le zip → **Extraire tout…** → choisis un dossier temporaire → **Extraire**.
   ✅ Tu dois voir : un seul fichier `Data Morocco.xlsx` (~21,4 Mo).
4. Copie `Data Morocco.xlsx` dans `D:\PROJECTS\gridcast-maroc\data\raw\` sans le renommer.

### B. Jeu UCI 849 (Tétouan)
5. Ouvre `https://archive.ics.uci.edu/dataset/849` → bouton **DOWNLOAD**.
6. Extrais le zip ; il contient `Tetuan City power consumption.csv`.
7. Copie ce fichier dans `data\raw\` puis **renomme-le** `tetouan_uci849.csv`.
   ✅ Tu dois voir : la première ligne commence par `DateTime,Temperature,Humidity,Wind Speed,...`.

### C. Versionner avec DVC
8. Dans PowerShell :
   ```powershell
   cd D:\PROJECTS\gridcast-maroc
   .venv\Scripts\Activate.ps1
   dvc add data/raw
   dvc push
   git add data/raw.dvc
   git commit -m "Add raw data downloaded manually"
   ```
   ✅ Tu dois voir : `dvc push` affiche `N files pushed` (ou `Everything is up to date`).

## 4. Vérification finale
```powershell
make repro
```
Les étapes `clean`, `weather`, `prepare` s'exécutent sans erreur et `data\processed\hourly.parquet` existe.
`dvc metrics show` affiche les métriques de qualité pour les 7 séries.

## 5. Captures à prendre pour le rapport
1. La fiche UCI 1158 avec le bouton **DOWNLOAD** visible.
2. L'explorateur Windows montrant `data\raw\` avec les deux fichiers et leur taille.
3. La sortie de `dvc push`.

## 6. Erreurs fréquentes et solutions
| Erreur | Cause | Solution |
|---|---|---|
| `FileNotFoundError: ... Data Morocco.xlsx` | Fichier renommé ou mal placé | Vérifier le nom exact (espace, majuscules) et le dossier `data\raw` |
| `KeyError: 'DateTime'` pour Tétouan | Mauvais CSV ou séparateur différent | Ouvrir le CSV : la 1re colonne doit s'appeler `DateTime`, séparateur virgule |
| `output 'data/raw' is already tracked by SCM` | Les fichiers ont été ajoutés à git | `git rm -r --cached data/raw` puis refaire `dvc add data/raw` |
| Excel affiche un avertissement à l'ouverture | Fichier ouvert dans Excel pendant `make repro` | Fermer Excel avant de lancer le pipeline |

## 7. Ce que tu dois savoir expliquer à la soutenance
1. **Pourquoi les données ne sont-elles pas dans Git ?** Git n'est pas fait pour des fichiers binaires de plusieurs
   dizaines de Mo ; DVC stocke un hash (`data/raw.dvc`) dans Git et le contenu dans un remote (ici un dossier local).
2. **Comment retrouver exactement les données d'une expérience passée ?** `git checkout <commit>` puis `dvc checkout` :
   le fichier `.dvc` du commit pointe vers la bonne version des données.
3. **Quelle est la différence entre `dvc add` et une étape de `dvc.yaml` ?** `dvc add` versionne une donnée d'entrée
   produite hors pipeline ; les étapes de `dvc.yaml` décrivent comment produire les données dérivées (avec dépendances,
   paramètres et sorties), ce qui permet à `dvc repro` de ne relancer que ce qui a changé.
4. **Quels défauts a-t-on trouvés dans les données brutes ?** Changements d'heure, minuit mal daté à Marrakech,
   lectures nulles ; voir `docs/donnees.md`.

## 8. Fichier à sauvegarder
`data/raw.dvc` (commité dans Git). Les fichiers bruts eux-mêmes restent hors Git, dans le cache et le remote DVC.
