# Guide 00 — Installation de l'environnement (Windows 11)

## 1. Objectif
Installer et vérifier tous les outils nécessaires à GridCast Maroc : Python, Git, Docker Desktop, kind, kubectl,
Java (H2O), Flutter avec un émulateur Android, Node-RED et GNU make. Sans eux, les sprints suivants
(entraînement, conteneurs, Kubernetes, app mobile, alertes) ne peuvent pas tourner en local.

## 2. Prérequis
- Windows 11 64 bits, 16 Go de RAM, ~40 Go libres (C:) et ~20 Go libres (D:).
- Droits administrateur (pour Docker Desktop et WSL 2).
- `winget` disponible (fourni avec Windows 11) : `winget --version`.
- Ouvrir **PowerShell** (pas l'invite cmd) pour toutes les commandes ci-dessous.

> État constaté sur ton poste au démarrage du projet : tout était déjà installé sauf `make`,
> et `ANDROID_HOME` / `adb` n'étaient pas dans le PATH. Les étapes correspondantes sont 9 et 10.

## 3. Étapes

1. **Python 3.12 via uv** (Python 3.12 est requis : FLAML, h2o et Prefect sont plus sûrs qu'en 3.13).
   ```powershell
   winget install --id astral-sh.uv -e
   uv python install 3.12
   ```
   ✅ Tu dois voir : `uv python list` affiche une ligne `cpython-3.12.x` installée.

2. **Git**
   ```powershell
   winget install --id Git.Git -e
   ```
   ✅ Tu dois voir : `git --version` → `git version 2.x`.

3. **Docker Desktop** (WSL 2)
   ```powershell
   winget install --id Docker.DockerDesktop -e
   ```
   Redémarre Windows, lance **Docker Desktop**, accepte les conditions, puis dans
   **Settings → Resources → WSL integration** laisse la distribution par défaut activée.
   Dans **Settings → Resources → Advanced** (si disponible) : mémoire ≥ 6 Go, CPU ≥ 4.
   ✅ Tu dois voir : `docker info` affiche `Server Version: 28.x` sans erreur.

4. **kubectl** : fourni par Docker Desktop. Vérifie :
   ```powershell
   kubectl version --client
   ```
   ✅ Tu dois voir : `Client Version: v1.3x`.

5. **kind**
   ```powershell
   winget install --id Kubernetes.kind -e
   ```
   ✅ Tu dois voir : `kind version` → `kind v0.2x+`.

6. **Java 17 (pour H2O)**
   ```powershell
   winget install --id EclipseAdoptium.Temurin.17.JDK -e
   ```
   ✅ Tu dois voir : `java -version` → `openjdk version "17..."`.

7. **Node.js et Node-RED**
   ```powershell
   winget install --id OpenJS.NodeJS.LTS -e
   npm install -g --unsafe-perm node-red
   ```
   ✅ Tu dois voir : `node --version` → `v20.x` ou plus ; `npm ls -g node-red` → `node-red@4.x`.

8. **Flutter et Android Studio**
   - Télécharge le SDK Flutter (zip stable Windows) depuis `https://docs.flutter.dev/get-started/install/windows`,
     décompresse-le dans `C:\dev\flutter`, ajoute `C:\dev\flutter\bin` au PATH utilisateur.
   - Installe Android Studio : `winget install --id Google.AndroidStudio -e`.
   - Dans Android Studio : **More Actions → SDK Manager → SDK Tools** : coche *Android SDK Command-line Tools*,
     *Android SDK Platform-Tools*, *Android Emulator* → **Apply**.
   - **More Actions → Virtual Device Manager → Create Device** → *Medium Phone* → image système API 36 → **Finish**.
   - Accepte les licences : `flutter doctor --android-licenses` (réponds `y`).
   ✅ Tu dois voir : `flutter doctor` avec des coches vertes pour *Flutter* et *Android toolchain*.

9. **Variables Android** (une seule fois) :
   ```powershell
   [Environment]::SetEnvironmentVariable("ANDROID_HOME", "$env:LOCALAPPDATA\Android\Sdk", "User")
   [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path","User") + ";$env:LOCALAPPDATA\Android\Sdk\platform-tools;$env:LOCALAPPDATA\Android\Sdk\emulator", "User")
   ```
   **Ferme puis rouvre PowerShell** (les nouvelles variables ne s'appliquent qu'aux nouvelles fenêtres).
   ✅ Tu dois voir : `adb --version` → `Android Debug Bridge version 1.0.41` ; `emulator -list-avds` → `Medium_Phone_API_36.1`.

10. **GNU make**
    ```powershell
    winget install --id ezwinports.make -e
    ```
    Rouvre PowerShell.
    ✅ Tu dois voir : `make --version` → `GNU Make 4.4.1`.

11. **Environnement Python du projet**
    ```powershell
    cd D:\PROJECTS\gridcast-maroc
    make setup
    ```
    ✅ Tu dois voir : `.venv\Scripts\python.exe --version` → `Python 3.12.x` et `make test` → `passed`.

## 4. Vérification finale
Dans une **nouvelle** fenêtre PowerShell :
```powershell
python --version; git --version; docker info --format "{{.ServerVersion}}"; kind version
kubectl version --client; java -version; node --version; flutter --version; adb --version; make --version
cd D:\PROJECTS\gridcast-maroc; make test
```
Toutes les commandes répondent par une version, et `make test` se termine par `passed`.

Versions constatées sur ton poste : Python 3.12.12 (.venv), Git 2.54, Docker 28.3.3, kind 0.33.0,
kubectl 1.32.2, Temurin 17.0.21, Node 20.18 / Node-RED 4.1.18, Flutter 3.50.1, adb 1.0.41, GNU Make 4.4.1.

## 5. Captures à prendre pour le rapport
1. Sortie complète de la commande de vérification finale (une seule capture du terminal).
2. `flutter doctor` avec les coches vertes.
3. Docker Desktop, écran **Settings → Resources** (mémoire allouée).
4. Android Studio, **Virtual Device Manager** montrant l'AVD.

## 6. Erreurs fréquentes et solutions
| Erreur | Cause | Solution |
|---|---|---|
| `adb : Le terme «adb» n'est pas reconnu` juste après l'étape 9 | La fenêtre PowerShell a été ouverte avant la modification du PATH | Fermer et rouvrir PowerShell |
| `docker: error during connect` | Docker Desktop n'est pas démarré | Lancer Docker Desktop, attendre « Engine running » |
| `kind create cluster` très lent ou OOM | Trop peu de mémoire allouée à WSL | Augmenter la mémoire dans Docker Desktop ou fermer des applications |
| `No module named gridcast` pendant `dvc repro` | `dvc` lancé avec le Python système | Utiliser `make repro` ou activer `.venv\Scripts\Activate.ps1` |
| H2O : `Cannot find Java` | Java absent du PATH | Réinstaller Temurin 17 en cochant « Set JAVA_HOME » et rouvrir PowerShell |
| Scripts PowerShell bloqués (`Activate.ps1`) | Politique d'exécution | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |

## 7. Ce que tu dois savoir expliquer à la soutenance
1. **Pourquoi kind plutôt que minikube ou un cloud ?** kind lance un cluster Kubernetes dans des conteneurs Docker :
   léger, gratuit, reproductible, suffisant pour démontrer rolling update et rollback sur un laptop de 16 Go.
2. **Pourquoi Java ?** H2O AutoML s'exécute dans une JVM ; le client Python ne fait que piloter ce serveur Java.
3. **Pourquoi Python 3.12 et un `.venv` ?** Compatibilité des bibliothèques (FLAML, H2O, Prefect) et isolation :
   les versions sont figées dans `requirements.txt`, le projet ne dépend pas du Python système.
4. **Pourquoi WSL 2 ?** Docker Desktop sous Windows exécute le moteur Linux dans une VM WSL 2 ; les images
   construites sont des images Linux, identiques à celles d'un serveur de production.
5. **Quelles contraintes matérielles ?** Pas de GPU, 16 Go de RAM : budgets AutoML limités, H2O désactivable,
   requests/limits Kubernetes dimensionnés en conséquence.

## 8. Fichier à sauvegarder
Aucun fichier produit. Range les captures dans `docs/captures/00_installation/` (pour le rapport).
