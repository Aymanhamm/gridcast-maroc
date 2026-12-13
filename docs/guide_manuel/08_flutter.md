# Guide 08 — Application Flutter : émulateur, configuration de l'API, APK

## 1. Objectif
Lancer l'application mobile GridCast (`mobile/gridcast_app/`) sur l'émulateur Android, la connecter à l'API (URL + clé),
afficher une prévision J+1 avec la version du modèle et l'alerte de pic, puis construire l'APK. C'est l'étape 3 de la
démo (« `/forecast` dans Swagger puis dans Flutter »).

## 2. Prérequis
- Guide 00 fait : `flutter doctor` vert pour *Flutter* et *Android toolchain* ; AVD `Medium_Phone_API_36.1` créé.
- L'API tourne et est prête :
  - **Docker** : `make up` puis `curl.exe http://localhost:8000/ready` → `"ready":true` ; ou
  - **Kubernetes** : guide 09 (`make k8s-all`) puis `curl.exe http://127.0.0.1:8095/ready`.
- La clé de démonstration : `Get-Content D:\PROJECTS\gridcast-maroc\.secrets\demo_api_key.txt` (commence par `gc_`).
- RAM : l'émulateur prend ~2 Go. Arrête le cluster kind si tu utilises l'API Docker (`make k8s-down`).

## 3. Étapes
1. **Démarrer l'émulateur** (fenêtre PowerShell 1, laisse-la ouverte) :
   ```powershell
   emulator -avd Medium_Phone_API_36.1
   ```
   ✅ Tu dois voir : un téléphone Android démarrer (1 à 2 min la première fois), écran d'accueil.
2. **Vérifier que Flutter le voit** (fenêtre 2) :
   ```powershell
   cd D:\PROJECTS\gridcast-maroc\mobile\gridcast_app
   flutter devices
   ```
   ✅ Tu dois voir : une ligne `sdk gphone64 x86 64 (mobile) • emulator-5554 • android-x64`.
3. **Lancer les tests puis l'application :**
   ```powershell
   flutter test
   flutter run -d emulator-5554
   ```
   ✅ Tu dois voir : `All tests passed!`, puis après 2 à 5 min (premier build Gradle) l'app **GridCast Maroc** sur
   l'émulateur : un menu *Série*, un champ *Date*, un bouton **Prévoir**. Laisse `flutter run` ouvert (touche `r` =
   rechargement à chaud, `q` = quitter).
4. **Réglages** : touche l'icône ⚙ en haut à droite.
   - *URL de l'API* : `http://10.0.2.2:8000` (API Docker) **ou** `http://10.0.2.2:8095` (Kubernetes).
     `10.0.2.2` est l'adresse de ton PC vue depuis l'émulateur (`localhost` désignerait le téléphone lui-même).
   - *Clé API* : colle la clé `gc_…` (dans l'émulateur : clic long dans le champ → **Coller** ; le presse-papiers du PC
     est partagé avec l'émulateur).
   - *Seuil d'alerte de pic* : `40` (%).
   - **Enregistrer**.
   ✅ Tu dois voir : retour à l'écran principal. Les réglages restent enregistrés après un redémarrage de l'app.
5. **Première prévision** : *Série* = **Laâyoune**, *Date* = `2024-05-20` → **Prévoir**.
   ✅ Tu dois voir : `laayoune — 2024-05-20`, la ligne `Modèle load-laayoune v1 (ridge) · météo : history`, la carte
   **Pic : … A à … h**, la courbe des 24 h (point rouge = pic) et les 24 valeurs. Compare avec Swagger
   (`http://localhost:8000/docs`, même requête) : les valeurs doivent être identiques.
6. **Sans date (J+1)** : efface le champ *Date* → **Prévoir**.
   ✅ Tu dois voir : la date du lendemain de la dernière mesure (avec le simulateur du guide 10 : le « demain » du rejeu).
7. **Alerte de pic** : passe le seuil à `10` dans ⚙ → **Prévoir**.
   ✅ Tu dois voir : la carte du pic en rouge avec `ALERTE (seuil 10 %)`. Remets ensuite `40`.
8. **Cas d'erreur** (pour la soutenance) : dans ⚙, remplace la clé par `abc` → **Prévoir**.
   ✅ Tu dois voir : `HTTP 401 — Missing or invalid API key`. Remets la bonne clé.
9. **Construire l'APK** (fenêtre 2, après `q` dans `flutter run`) :
   ```powershell
   flutter build apk --release
   ```
   ✅ Tu dois voir : `√ Built build\app\outputs\flutter-apk\app-release.apk (… MB)`.
10. **Installer l'APK** sur l'émulateur (ou sur un vrai téléphone en USB avec le débogage activé) :
    ```powershell
    adb install -r build\app\outputs\flutter-apk\app-release.apk
    ```
    ✅ Tu dois voir : `Success`, puis l'icône *GridCast Maroc* dans la liste des applications.

11. **Version web (même code)** : construis-la et sers-la avec nginx (service `web` de docker-compose) :
    ```powershell
    cd D:\PROJECTS\gridcast-maroc
    make web-build                  # flutter build web --release (≈ 1 min)
    make web-up                     # http://localhost:8081
    ```
    ✅ Tu dois voir : la même application dans le navigateur. Dans ⚙ l'URL par défaut est `http://localhost:8000`
    (le navigateur tourne sur le PC) ; colle la clé, puis **Prévoir**. L'API autorise cette origine (CORS
    `http://localhost:8081` dans `.env` / `GRIDCAST_CORS_ORIGINS`).

## 4. Vérification finale
- `flutter test` : 3 tests passés.
- L'app affiche une prévision avec la version du modèle, et l'alerte de pic s'allume quand le seuil est bas.
- `app-release.apk` existe et s'installe.

## 5. Captures à prendre pour le rapport
1. L'écran de réglages rempli (la clé est masquée).
2. Une prévision Laâyoune 2024-05-20 : version du modèle, pic, courbe.
3. La même requête dans Swagger, côte à côte (valeurs identiques).
4. L'alerte de pic (carte rouge).
5. L'erreur 401 avec une mauvaise clé.
6. La sortie de `flutter build apk --release`.

## 6. Erreurs fréquentes et solutions
| Erreur | Cause | Solution |
|---|---|---|
| `API injoignable (http://localhost:8000/…)` | `localhost` = le téléphone | Utiliser `http://10.0.2.2:8000` |
| `API injoignable (http://10.0.2.2:8000/…)` | API arrêtée | `make up` ; `curl.exe http://localhost:8000/ready` |
| `HTTP 503 — model for … not loaded yet` | API en démarrage | Attendre `/ready` = 200 (≈ 40 s) |
| « Pas assez de mesures avant cette date » | Date hors historique (impossible via le calendrier, qui est limité aux dates valides) | Revenir à J+1 (croix du champ) ; les dates possibles sont affichées sous le champ |
| `HTTP 429` | Plus de 60 requêtes/min avec la même clé | Attendre une minute |
| `No supported devices connected` | Émulateur non démarré | Étape 1 ; `adb devices` doit lister `emulator-5554` |
| Premier `flutter run` très long ou `Gradle task assembleDebug failed` (téléchargement) | Gradle télécharge ses dépendances | Relancer ; vérifier la connexion Internet ; `flutter clean` puis `flutter run` |
| `Cleartext HTTP traffic not permitted` | Manifest modifié | `android:usesCleartextTraffic="true"` doit rester dans `android/app/src/main/AndroidManifest.xml` |
| `Could not close incremental caches` (Kotlin) | Projet sur D:, cache Pub sur C: | Déjà corrigé : `kotlin.incremental=false` dans `android/gradle.properties` |
| Premier `flutter build apk` très long (≈ 1 h) | Gradle télécharge NDK, Build-Tools, plateforme Android | Une seule fois ; ne pas lancer l'émulateur et Docker en même temps la première fois |
| App web : `API injoignable` / erreur CORS | Origine `http://localhost:8081` non autorisée | `GRIDCAST_CORS_ORIGINS` dans `.env`, puis `docker compose up -d api` |

## 7. Ce que tu dois savoir expliquer à la soutenance
1. **Comment l'app s'authentifie-t-elle ?** Elle envoie l'en-tête `X-API-Key` ; l'API compare l'empreinte SHA-256 de la clé
   à celles de sa configuration. La clé est stockée sur l'appareil (`shared_preferences`), jamais dans le code.
2. **Pourquoi `10.0.2.2` ?** C'est l'alias réseau de la machine hôte dans l'émulateur Android.
3. **Que montre l'app en plus des 24 valeurs ?** La version du modèle servi (traçabilité vers le registre MLflow), la source
   météo et le pod qui a répondu (`X-Served-By`, utile pendant le rolling update).
4. **Pourquoi HTTP et pas HTTPS ?** Démo locale ; en production, TLS au niveau de l'Ingress, et l'app n'autoriserait plus
   le trafic en clair.
5. **Comment l'app est-elle testée ?** `flutter test` : un client HTTP simulé vérifie l'en-tête de clé, la lecture de la
   réponse, les erreurs HTTP et l'affichage de l'alerte.

## 8. Fichier à sauvegarder
Le code est déjà versionné (`mobile/gridcast_app/`). Garde l'APK hors de Git :
`mobile/gridcast_app/build/app/outputs/flutter-apk/app-release.apk` (à joindre au rendu si demandé).
Captures dans `docs/captures/08_flutter/`.
