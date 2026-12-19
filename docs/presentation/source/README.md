# Générateur de la présentation

`build_deck.js` produit `../GridCast_Maroc_soutenance.pptx` à partir des chiffres du projet et des captures de
`docs/captures/` (web, android, 02_orange). Une capture Orange absente est remplacée par un cadre « Capture Orange à
insérer » avec le nom de fichier attendu.

Captures Orange attendues dans `docs/captures/02_orange/` (PNG, de préférence 1440 × 900) :
`01_workflow.png`, `05_scatter_temperature.png`, `06_scatter_lag24.png`, `07_profil_horaire.png`,
`08_correlations.png`, `10_test_and_score_zoom.png` (recadrage de `09_test_and_score.png` sur le tableau des scores).

Captures de terminal (`docs/captures/web/terminal_*.png`) : rendu des sorties réelles de `dvc status`, `/ready`,
`/forecast` et `python scripts/proofs.py` (résultats des étapes 4 à 7 de la démo, lus dans `reports/*.json`).

Reconstruction (Node 20+) :
```powershell
cd docs\presentation\source
npm install
$env:PPTX_SKILL = "<dossier du skill pptx contenant scripts\apply_theme.js>"
node build_deck.js
powershell -File render.ps1 -Deck <chemin absolu du .pptx> -OutDir <dossier d'images>   # contrôle visuel via PowerPoint
```
Sans reconstruire, on peut aussi coller les captures directement dans PowerPoint à la place des cadres.

## Texte à lire (notes de l'orateur)

Le texte à lire à voix haute pour chaque slide est dans `notes_lecture.py`. Après un `node build_deck.js`, relancer `python notes_lecture.py ../GridCast_Maroc_soutenance.pptx` pour le remettre dans les notes.

## Présentation « pitch » (cours de communication)

`build_pitch.js` génère `docs/presentation/GridCast_Maroc_pitch.pptx` : 16 slides, un seul visuel par slide,
la source de chaque chiffre en bas de slide et un texte à lire dans les notes de l'orateur.
Les données du graphique « prévision vs réalité » sont dans `pitch_backtest_quads.json`
(extrait de `reports/backtest_predictions.parquet`).

```
PPTX_SKILL=<dossier du skill pptx> NODE_PATH="$(pwd)/node_modules" node build_pitch.js <sortie.pptx>
```
