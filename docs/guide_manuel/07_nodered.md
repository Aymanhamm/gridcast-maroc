# Guide 07 — Node-RED : alerte de pic de charge et tableau de bord

> **Le flow est déjà fourni** : `nodered/flows.json`. Pour le lancer directement :
> `.\nodered\start.ps1`, puis `http://127.0.0.1:1880` (éditeur) et `http://127.0.0.1:1880/ui` (tableau de bord).
> Les étapes ci-dessous expliquent comment il est construit : refais-le une fois pour savoir le présenter.

## 1. Objectif
Construire **toi-même** dans Node-RED un flow qui interroge l'API GridCast toutes les heures, trouve le pic de la
prévision J+1, compare ce pic à un seuil et lève une alerte (debug + notification + tableau de bord).
Flow : `inject (1 h)` → `http request /forecast (X-API-Key)` → `function (pic)` → `switch (seuil)` → `debug` / notification,
plus la courbe du jour dans **node-red-dashboard**. À la fin, tu exportes le flow dans `nodered/flows.json`.
C'est l'étape 8 de la démo.

## 2. Prérequis
- Node.js 20 (`node --version` → `v20.18…`), guide 00.
- L'API Docker tourne et est prête : `make up`, puis `curl.exe http://localhost:8000/ready` → `"ready":true`.
  (Avec Kubernetes, remplace `8000` par `8090` partout dans ce guide.)
- La clé de démonstration : `D:\PROJECTS\gridcast-maroc\.secrets\demo_api_key.txt`.

## 3. Étapes
1. **Installer Node-RED** (une seule fois) :
   ```powershell
   npm install -g --unsafe-perm node-red
   ```
   ✅ Tu dois voir : `added … packages`. `node-red --help` affiche l'aide.
2. **Démarrer Node-RED avec la clé et le seuil en variables d'environnement** (jamais en dur dans le flow) :
   ```powershell
   cd D:\PROJECTS\gridcast-maroc
   $env:GRIDCAST_API_URL = "http://localhost:8000"
   $env:GRIDCAST_API_KEY = (Get-Content .secrets\demo_api_key.txt -Raw).Trim()
   $env:GRIDCAST_PEAK_THRESHOLD_PCT = "40"
   node-red
   ```
   Laisse cette fenêtre ouverte.
   ✅ Tu dois voir : `Server now running at http://127.0.0.1:1880/`. Ouvre cette adresse dans le navigateur : l'éditeur
   Node-RED apparaît.
3. **Installer le tableau de bord** : menu ☰ (en haut à droite) → **Manage palette** → onglet **Install** → cherche
   `node-red-dashboard` → **install** → confirme.
   ✅ Tu dois voir : une catégorie **dashboard** dans la palette de gauche (nœuds *chart*, *text*, *notification*…).
4. **Nœud `inject`** (catégorie *common*), glisse-le sur la feuille et double-clique :
   - *Name* : `Toutes les heures`
   - Propriétés : `msg.payload` = *timestamp* ; clique **+add** :
     `msg.city` = *string* `laayoune`.
   - Coche **Inject once after 0.1 seconds**.
   - *Repeat* : **interval**, every **1 hours**.
   - **Done**.
5. **Nœud `change`** (catégorie *function*), relie `inject` → `change` :
   - *Name* : `URL + en-tête X-API-Key`
   - Règle 1 : **Set** `msg.headers` to *JSON* `{}`.
   - Règle 2 (**+add**) : **Set** `msg.headers.X-API-Key` to **env variable** `GRIDCAST_API_KEY`.
   - Règle 3 (**+add**) : **Set** `msg.url` to **J: expression** (JSONata)
     `$env('GRIDCAST_API_URL') & '/forecast?city=' & city`
   - **Done**.
   (Ce nœud ajoute la clé et l'URL sans les écrire dans le flow : la clé ne finira pas dans `flows.json`. La syntaxe
   `{{env.…}}` ne marche pas dans l'URL d'un `http request`, d'où la règle 3.)
6. **Nœud `http request`** (catégorie *network*), relie `change` → `http request` :
   - *Method* : `GET`
   - *URL* : **laisser vide** (l'URL vient de `msg.url`)
   - *Return* : **a parsed JSON object**
   - *Name* : `GET /forecast`
   - **Done**.
7. **Nœud `function`**, relie `http request` → `function` :
   - *Name* : `Trouver le pic`
   - *Outputs* (en bas de l'onglet *Setup*) : **2**.
   - Onglet **On Message**, colle ce code :
     ```javascript
     // Sortie 1 : résumé du pic (vers le switch) ; sortie 2 : courbe 24 h (vers le graphique).
     if (msg.statusCode !== 200) {
         node.error(`API ${msg.statusCode} : ${JSON.stringify(msg.payload)}`, msg);
         return null;
     }
     const f = msg.payload;
     const values = f.forecast.map(p => p.value);
     const mean = values.reduce((a, b) => a + b, 0) / values.length;
     const excess = 100 * (f.peak.value - mean) / mean;
     const threshold = Number(env.get("GRIDCAST_PEAK_THRESHOLD_PCT") || 40);

     const alert = {
         topic: `Pic ${f.series_id}`,
         series: f.series_id,
         date: f.date,
         peak_hour: f.peak.hour,
         peak_value: f.peak.value,
         mean: Math.round(mean * 10) / 10,
         excess_pct: Math.round(excess * 10) / 10,
         threshold_pct: threshold,
         model: `${f.model.name} v${f.model.version}`,
         payload: `${f.series_id} ${f.date} : pic ${f.peak.value.toFixed(1)} ${f.unit} à ${f.peak.hour} h, `
                + `+${excess.toFixed(0)} % sur la moyenne (seuil ${threshold} %) — ${f.model.name} v${f.model.version}`
     };
     const chart = {
         topic: f.series_id,
         payload: [{
             series: [f.series_id],
             data: [f.forecast.map(p => ({ x: new Date(p.timestamp).getTime(), y: p.value }))],
             labels: [""]
         }]
     };
     return [alert, chart];
     ```
   - **Done**.
   ✅ Tu dois voir : le nœud `function` avec **deux** ports de sortie.
8. **Nœud `switch`**, relie la **sortie 1** de `function` → `switch` :
   - *Name* : `Pic > seuil ?`
   - *Property* : `msg.excess_pct`
   - Règle 1 : **>** **msg.** `threshold_pct`
   - Règle 2 (**+add**) : **otherwise**
   - **Done**.
   ✅ Tu dois voir : le `switch` avec deux sorties (1 = alerte, 2 = normal).
9. **Sorties** :
   - `debug` *Name* `ALERTE pic`, *Output* `msg.payload`, relié à la **sortie 1** du `switch`.
   - `debug` *Name* `Pas d'alerte`, relié à la **sortie 2** du `switch`.
   - `notification` (catégorie *dashboard*) relié à la **sortie 1** du `switch` : *Layout* **Top right**, *Timeout* 10 s,
     *Name* `Notification pic`. À la création du premier nœud dashboard, clique le crayon à côté de *Group* →
     *Group* `Alertes`, *Tab* `GridCast` → **Add**.
   - `text` (dashboard) relié à la **sortie 1** de `function` : *Group* `Alertes`, *Label* `Dernier pic`,
     *Value format* `{{msg.payload}}`.
   - `chart` (dashboard) relié à la **sortie 2** de `function` : *Group* `Alertes`, *Label* `Prévision J+1`,
     *Type* **Line chart**, *X-axis* **1 day**, *Y-axis* laisse vide.
10. **Deploy** (bouton rouge en haut à droite), puis clique le petit carré à gauche du nœud `inject`.
    ✅ Tu dois voir : sous `http request`, le statut disparaît sans erreur. Dans l'onglet **Debug** (icône 🐞 à droite), un
    message `laayoune 2024-… : pic … A à … h, +… % sur la moyenne (seuil 40 %) — load-laayoune v…` sous **ALERTE pic**
    ou **Pas d'alerte**.
11. **Tableau de bord** : ouvre `http://127.0.0.1:1880/ui`.
    ✅ Tu dois voir : l'onglet *GridCast* avec la courbe des 24 h et le texte du dernier pic.
12. **Forcer une alerte** (démo) : arrête Node-RED (Ctrl+C dans sa fenêtre), relance l'étape 2 avec
    `$env:GRIDCAST_PEAK_THRESHOLD_PCT = "5"`, puis clique `inject`.
    ✅ Tu dois voir : le message sous **ALERTE pic** et la notification en haut à droite du tableau de bord.
    Remets ensuite `40`.
13. **Exporter le flow** : menu ☰ → **Export** → onglet **all flows** → format **formatted** → **Download**.
    Déplace le fichier téléchargé `flows.json` vers `D:\PROJECTS\gridcast-maroc\nodered\flows.json`.
    Vérifie que la clé n'y est pas :
    ```powershell
    Select-String -Path nodered\flows.json -Pattern "gc_"
    ```
    ✅ Tu dois voir : aucune ligne (la clé vient de la variable d'environnement).

## 4. Vérification finale
- Un clic sur `inject` produit un message dans Debug et met à jour le tableau de bord.
- Avec un seuil à 5 %, l'alerte et la notification apparaissent ; à 40 %, normalement non.
- `nodered/flows.json` existe et ne contient pas la clé.

## 5. Captures à prendre pour le rapport
1. Le flow complet dans l'éditeur.
2. Le code du nœud `function` ouvert.
3. Le panneau Debug avec un message **ALERTE pic**.
4. Le tableau de bord `/ui` : courbe et notification.

## 6. Erreurs fréquentes et solutions
| Erreur | Cause | Solution |
|---|---|---|
| `API 401 : {"detail":"Missing or invalid API key"}` | Variable `GRIDCAST_API_KEY` absente dans la fenêtre qui a lancé Node-RED | Refaire l'étape 2 dans la même fenêtre, puis relancer `node-red` |
| `Error: connect ECONNREFUSED 127.0.0.1:8000` | API arrêtée | `make up` ; `curl.exe http://localhost:8000/ready` |
| `API 503` | API en démarrage (modèles non chargés) | Attendre `/ready` = 200 |
| `API 429` | Plus de 60 requêtes/min avec la même clé | Ne pas cliquer `inject` en rafale ; attendre une minute |
| `getaddrinfo ENOTFOUND forecast` / `Invalid URL` | `GRIDCAST_API_URL` vide, ou `{{env.…}}` utilisé dans l'URL | Étape 2 ; règle 3 de l'étape 5 ; l'URL ne doit pas finir par `/` |
| `msg.headers.X-API-Key` n'arrive pas | Règle 1 du `change` manquante | `msg.headers` doit d'abord être créé (`{}`) |
| `node-red` introuvable | Dossier npm global absent du PATH | Rouvrir PowerShell ; sinon `npx node-red` |
| Pas d'onglet dashboard dans `/ui` | Aucun nœud dashboard déployé avec un *Group* | Étape 9, puis **Deploy** |
| Avertissement « node-red-dashboard is deprecated » | Le tableau de bord v1 n'est plus développé | Sans effet pour la démo ; le successeur est `@flowfuse/node-red-dashboard` |

## 7. Ce que tu dois savoir expliquer à la soutenance
1. **Pourquoi Node-RED ?** C'est l'outil d'intégration des opérateurs (IoT, SCADA léger) : on branche une alerte métier sur
   l'API sans écrire de service.
2. **Comment le seuil est-il défini ?** C'est l'écart du pic à la moyenne du jour, en %, passé par une variable
   d'environnement. Même règle que l'alerte de l'app Flutter.
3. **Où est la clé ?** Dans une variable d'environnement, ajoutée par le nœud `change` : elle n'est pas exportée dans
   `flows.json`, donc pas dans Git.
4. **Que se passe-t-il pendant un rolling update ?** L'API reste disponible (0 erreur mesurée au Sprint 5) : le flow
   continue à recevoir des prévisions.
5. **Limite** : alerte par polling horaire. En production, on la déclencherait à la publication de la prévision
   (webhook ou file de messages).

## 8. Fichier à sauvegarder
`nodered/flows.json` (export *all flows*, formatted), à commiter :
```powershell
git add nodered/flows.json; git commit -m "Node-RED: hourly peak alert flow"
```
Captures dans `docs/captures/07_nodered/`.
