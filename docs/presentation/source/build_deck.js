// GridCast Maroc - soutenance deck (pptxgenjs, structured: theme + layouts + sections + notes)
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const si = require("react-icons/si");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const ROOT = "D:/PROJECTS/gridcast-maroc";
const CAP = ROOT + "/docs/captures";
const OUT = process.argv[2] || ROOT + "/docs/presentation/GridCast_Maroc_soutenance.pptx";

const THEME = {
  name: "GridCast Maroc",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B2620", lt1: "FFFFFF", dk2: "0B3D2E", lt2: "E8F1EC",
    accent1: "0B6E4F", accent2: "F2A900", accent3: "C8553D", accent4: "3A7CA5",
    accent5: "6B7B73", accent6: "97BC62", hlink: "0B6E4F", folHlink: "3A7CA5",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.title = "GridCast Maroc - Soutenance";
pres.author = "GridCast Maroc";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

// ---------- icons ----------
async function icon(Comp, hex, size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + hex, size: String(size) }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

// ---------- layouts ----------
const W = 13.333, H = 7.5;
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: HEX.dk2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.2, w: 11.7, h: 1.4, fontSize: 48, bold: true,
      color: C.background1, fontFace: THEME.headFontFace, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.8, w: 11.7, h: 1.6, fontSize: 20,
      color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "SECTION",
  background: { color: HEX.accent1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.9, w: 11.7, h: 1.2, fontSize: 40, bold: true,
      color: C.background1, fontFace: THEME.headFontFace, align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.15, w: 11.7, h: 0.8, fontSize: 18,
      color: C.background2, margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.3, y: 6.95, w: 0.6, h: 0.3, fontSize: 10, color: C.background2, align: "right" },
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: HEX.lt1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85, fontSize: 32, bold: true,
      color: C.text2, fontFace: THEME.headFontFace, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "GridCast Maroc — MLOps de prévision de charge J+1",
      options: { x: 0.6, y: 6.98, w: 8, h: 0.3, fontSize: 10, color: C.accent5, margin: 0 } } },
  ],
  slideNumber: { x: 12.3, y: 6.95, w: 0.6, h: 0.3, fontSize: 10, color: C.accent5, align: "right" },
});

// ---------- helpers ----------
let section = null;
function slide(master, title, notes) {
  const s = pres.addSlide({ masterName: master, sectionTitle: section });
  if (title) s.addText(title, { placeholder: "title" });
  if (notes) s.addNotes(notes);
  return s;
}
function sect(title, subtitle, notes) {
  section = title;
  pres.addSection({ title });
  const s = slide("SECTION", title, notes);
  if (subtitle) s.addText(subtitle, { placeholder: "body" });
  return s;
}
function text(s, t, o) { s.addText(t, Object.assign({ isTextBox: true, fontSize: 15, color: C.text1, valign: "top", margin: 0 }, o)); }
function shadow() { return { type: "outer", color: "000000", opacity: 0.12, blur: 6, offset: 2, angle: 90 }; }
function card(s, x, y, w, h, fill = C.background2) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: fill }, shadow: shadow() });
}
async function iconDot(s, Comp, x, y, d = 0.62, fill = C.accent1, iconHex = HEX.lt1) {
  s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill } });
  const pad = d * 0.22;
  s.addImage({ data: await icon(Comp, iconHex), x: x + pad, y: y + pad, w: d - 2 * pad, h: d - 2 * pad });
}
function img(s, file, x, y, w, h, alt) {
  if (!fs.existsSync(file)) { text(s, "[capture manquante : " + path.basename(file) + "]", { x, y, w, h, color: C.accent3 }); return; }
  s.addImage({ path: file, x, y, w, h, altText: alt });
  s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { type: "none" }, line: { color: HEX.accent5, width: 0.75 } });
}
function imgOr(s, file, x, y, w, h, alt) {
  if (fs.existsSync(file)) return img(s, file, x, y, w, h, alt);
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.06, fill: { color: HEX.lt2 },
    line: { color: HEX.accent5, width: 1, dashType: "dash" } });
  text(s, [{ text: "Capture Orange à insérer", options: { bold: true, breakLine: true, color: C.text2 } },
    { text: "docs/captures/02_orange/" + path.basename(file), options: { fontSize: 11 } }],
    { x: x + 0.2, y, w: w - 0.4, h, align: "center", valign: "middle", fontSize: 14, color: C.accent5 });
}
function bullets(s, items, o) {
  s.addText(items.map((t, i) => {
    const runs = Array.isArray(t) ? t : [{ text: t }];
    return runs.map((r, j) => ({ text: r.text, options: Object.assign({ bullet: j === 0 ? true : undefined, breakLine: j === runs.length - 1 && i < items.length - 1 }, r.options || {}) }));
  }).flat(), Object.assign({ isTextBox: true, fontSize: 15, color: C.text1, valign: "top", paraSpaceAfter: 6, margin: 0 }, o));
}
function bigStat(s, x, y, w, value, label, color = C.accent1, size = 54) {
  text(s, value, { x, y, w, h: 0.95, fontSize: size, bold: true, color, fontFace: THEME.headFontFace });
  text(s, label, { x, y: y + 0.95, w, h: 0.7, fontSize: 14, color: C.accent5 });
}
function arrow(s, x1, y1, x2, y2, color = HEX.accent5) {
  s.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1) || 0.001, h: Math.abs(y2 - y1) || 0.001,
    flipH: x2 < x1, flipV: y2 < y1, line: { color, width: 1.75, endArrowType: "triangle" } });
}
function box(s, x, y, w, h, label, sub, fill = C.accent1, fg = C.background1) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.06, fill: { color: fill }, line: { color: fill } });
  s.addText([{ text: label, options: { bold: true, fontSize: 14, breakLine: !!sub } }].concat(sub ? [{ text: sub, options: { fontSize: 11 } }] : []),
    { isTextBox: true, x, y, w, h, color: fg, align: "center", valign: "middle", margin: 0.04 });
}
function table(s, rows, o) {
  const header = rows[0].map(t => ({ text: t, options: { bold: true, color: HEX.lt1, fill: { color: HEX.dk2 } } }));
  const body = rows.slice(1).map((r, i) => r.map(c => (typeof c === "object" ? c : { text: String(c), options: { fill: { color: i % 2 ? HEX.lt1 : HEX.lt2 } } })));
  s.addTable([header].concat(body), Object.assign({ fontSize: 13, color: HEX.dk1, border: { type: "solid", pt: 0.5, color: "D5DED9" }, margin: 0.06, valign: "middle" }, o));
}
const cell = (t, fill, color = HEX.dk1, bold = false) => ({ text: t, options: { fill: { color: fill }, color, bold } });

(async () => {
  // ================= 1. Title =================
  section = "Introduction";
  pres.addSection({ title: section });
  let s = slide("TITLE_DARK", "GridCast Maroc",
    "Présentez-vous puis le projet en une phrase : une plateforme MLOps complète qui prévoit, la veille, la consommation électrique heure par heure de 7 séries marocaines, et qui s'entraîne, se valide, se déploie et se surveille automatiquement.");
  s.addText([{ text: "Plateforme MLOps de prévision de la charge électrique horaire à J+1", options: { breakLine: true, bold: true } },
    { text: "7 séries marocaines · DVC · MLflow · Prefect · FastAPI · Docker · Kubernetes · Flutter · Node-RED", options: { fontSize: 16 } }],
    { placeholder: "body" });
  text(s, "EMSI — 5ᵉ année IA & Data Science · Projet MLOps · Décembre 2026", { x: 0.8, y: 6.5, w: 11, h: 0.4, fontSize: 14, color: C.background2 });
  s.addImage({ data: await icon(fa.FaBolt, HEX.accent2), x: 0.8, y: 1.0, w: 0.9, h: 0.9 });

  // ================= 2. Problem =================
  s = slide("CONTENT", "Le problème : prévoir demain, heure par heure",
    "L'opérateur réseau doit équilibrer production et consommation à chaque instant. La veille, il planifie la production du lendemain : il lui faut 24 valeurs horaires. Trop prévoir = gaspillage, sous-prévoir = délestage ou achats d'urgence. Notre sujet n'est pas seulement le modèle mais toute la chaîne MLOps autour.");
  bigStat(s, 0.6, 1.6, 3.6, "24", "valeurs horaires à prévoir chaque jour, la veille (J+1)");
  bigStat(s, 4.6, 1.6, 3.6, "7", "séries : Tétouan (3 zones), Laâyoune, Boujdour, Foum El Oued, Marrakech");
  bigStat(s, 8.6, 1.6, 4.1, "3,5–15 %", "MAPE obtenue selon la série (backtest glissant)", C.accent2);
  card(s, 0.6, 4.25, 12.1, 2.3);
  await iconDot(s, fa.FaExclamationTriangle, 0.9, 4.55, 0.62, C.accent3);
  text(s, "Pourquoi c'est difficile en production", { x: 1.75, y: 4.55, w: 10.5, h: 0.4, fontSize: 18, bold: true, color: C.text2 });
  bullets(s, ["Le modèle doit être reproductible et traçable : quel code, quelles données, quels paramètres ?",
    "Il doit être remplacé sans coupure de service, et seulement s'il est meilleur",
    "Le monde change (canicule, nouveaux usages) : il faut détecter la dérive et réentraîner"], { x: 1.75, y: 5.05, w: 10.6, h: 1.4 });

  // ================= 3. Objectives & constraints =================
  s = slide("CONTENT", "Objectifs et contraintes",
    "Quatre objectifs MLOps, chacun associé à un outil et à une preuve mesurable. Insistez sur la contrainte matérielle : tout tourne sur un portable i5 sans GPU ni cloud, d'où des choix légers (kind, SQLite, budgets d'AutoML).");
  const goals = [
    [fa.FaRedo, "Reproductible", "Données et pipeline versionnés (DVC), chaque modèle relié à son run MLflow"],
    [fa.FaCogs, "Automatisé", "Réentraînement hebdomadaire et contrôle de dérive quotidien (Prefect)"],
    [fa.FaShieldAlt, "Sûr", "Promotion seulement si les quality gates passent ; API sécurisée"],
    [fa.FaTachometerAlt, "Sans coupure", "Rolling update Kubernetes mesuré sous charge : 0 erreur"],
  ];
  for (let i = 0; i < 4; i++) {
    const x = 0.6 + i * 3.08;
    card(s, x, 1.55, 2.85, 2.9);
    await iconDot(s, goals[i][0], x + 0.25, 1.8);
    text(s, goals[i][1], { x: x + 0.25, y: 2.6, w: 2.4, h: 0.45, fontSize: 18, bold: true, color: C.text2 });
    text(s, goals[i][2], { x: x + 0.25, y: 3.1, w: 2.4, h: 1.3, fontSize: 14 });
  }
  await iconDot(s, fa.FaLaptopCode, 0.6, 4.95, 0.62, C.accent2, HEX.dk1);
  text(s, "Contraintes", { x: 1.45, y: 4.95, w: 5, h: 0.4, fontSize: 18, bold: true, color: C.text2 });
  bullets(s, ["Un seul PC : Intel i5 10ᵉ gén., 16 Go de RAM, pas de GPU, pas de cloud",
    "Tous les paramètres (seuils, budgets, villes, coordonnées) dans params.yaml ou en variables d'environnement",
    "Code en anglais, documentation et guides en français"], { x: 1.45, y: 5.45, w: 11.2, h: 1.3 });

  // ================= MLOps cycle =================
  s = slide("CONTENT", "Le MLOps : une boucle, pas un modèle",
    "Idée centrale du projet : un modèle seul vieillit. Le MLOps, c'est la boucle complète qui le garde utile : données versionnées, entraînement tracé, validation automatique, déploiement sans coupure, service aux utilisateurs, surveillance, et retour à l'entraînement quand le monde change. Chaque étape de la boucle correspond à un outil du projet.");
  {
    const cx = 4.45, cy = 4.15, rx = 2.85, ry = 1.95, bw = 2.0, bh = 0.85;
    const steps6 = [["1 · Données", "DVC"], ["2 · Entraînement", "backtest + MLflow"], ["3 · Validation", "quality gates"],
      ["4 · Déploiement", "Docker, Kubernetes"], ["5 · Service", "API, apps, Node-RED"], ["6 · Surveillance", "dérive, Prefect"]];
    const pos = [-90, -30, 30, 90, 150, 210].map(a => [cx + rx * Math.cos(a * Math.PI / 180), cy + ry * Math.sin(a * Math.PI / 180)]);
    for (let i = 0; i < 6; i++) {
      const [a1, b1] = pos[i], [a2, b2] = pos[(i + 1) % 6];
      const vertical = Math.abs(a1 - a2) < 0.1, t0 = vertical ? 0.26 : 0.38, t1 = vertical ? 0.74 : 0.63;
      arrow(s, a1 + (a2 - a1) * t0, b1 + (b2 - b1) * t0, a1 + (a2 - a1) * t1, b1 + (b2 - b1) * t1, i === 5 ? HEX.accent3 : HEX.accent5);
    }
    for (let i = 0; i < 6; i++) box(s, pos[i][0] - bw / 2, pos[i][1] - bh / 2, bw, bh, steps6[i][0], steps6[i][1], i === 5 ? C.accent3 : (i % 2 ? C.text2 : C.accent1));
    await iconDot(s, fa.FaSyncAlt, cx - 0.35, cy - 0.65, 0.7, C.accent2, HEX.dk1);
    text(s, "boucle fermée", { x: cx - 1.0, y: cy + 0.15, w: 2.0, h: 0.4, fontSize: 15, bold: true, color: C.text2, align: "center" });
  }
  card(s, 8.6, 1.5, 4.1, 5.1);
  text(s, "Pourquoi une boucle ?", { x: 8.85, y: 1.7, w: 3.6, h: 0.4, fontSize: 17, bold: true, color: C.text2 });
  bullets(s, ["La consommation change : saisons, canicules, nouveaux quartiers",
    "Un modèle figé se dégrade sans prévenir",
    "La boucle détecte la dégradation (étape 6) et relance l'entraînement (étape 2)",
    "Un nouveau modèle n'est servi que s'il est meilleur (étape 3)",
    "Tout est automatique, tracé et réversible"], { x: 8.85, y: 2.2, w: 3.65, h: 4.2, fontSize: 14 });

  // ================= A day in production =================
  s = slide("CONTENT", "Une journée de GridCast en production",
    "Voici comment la solution fonctionne au quotidien chez un gestionnaire de réseau. Les horaires sont indicatifs. Chaque nuit, les mesures de la veille arrivent ; le matin, la dérive est contrôlée et la prévision du lendemain est publiée ; les exploitants la consultent sur l'application ou reçoivent une alerte Node-RED ; chaque semaine, le modèle est réentraîné et redéployé sans coupure. Dans le projet, seule l'arrivée des mesures est simulée, faute d'accès aux compteurs réels.");
  const day = [["00:30", "Mesures de la veille", "compteurs / SCADA → magasin de données ; l'API les voit seule", fa.FaDatabase, C.accent4],
    ["06:00", "Contrôle de dérive", "drift_check : MAPE 7 j du champion vs seuil", fa.FaSearch, C.text2],
    ["07:00", "Prévision J+1", "24 valeurs horaires avec la prévision météo Open-Meteo", fa.FaBolt, C.accent1],
    ["Journée", "Exploitants", "app Android / web, alerte de pic Node-RED", fa.FaMobileAlt, C.accent2],
    ["Dimanche", "Réentraînement", "retrain + gates, rolling update sans coupure", fa.FaSyncAlt, C.accent3]];
  s.addShape(pres.shapes.LINE, { x: 0.9, y: 2.15, w: 11.5, h: 0, line: { color: HEX.accent5, width: 2 } });
  for (let i = 0; i < 5; i++) {
    const x = 0.6 + i * 2.48;
    await iconDot(s, day[i][3], x + 0.8, 1.8, 0.7, day[i][4], i === 3 ? HEX.dk1 : HEX.lt1);
    text(s, day[i][0], { x, y: 2.65, w: 2.3, h: 0.4, fontSize: 18, bold: true, color: C.accent1, align: "center" });
    text(s, day[i][1], { x, y: 3.05, w: 2.3, h: 0.4, fontSize: 15, bold: true, color: C.text2, align: "center" });
    text(s, day[i][2], { x: x + 0.05, y: 3.45, w: 2.2, h: 1.0, fontSize: 13, color: C.accent5, align: "center" });
  }
  card(s, 0.6, 4.75, 5.9, 1.85, C.background2);
  text(s, "Réel dans le projet", { x: 0.85, y: 4.9, w: 5.4, h: 0.4, fontSize: 16, bold: true, color: C.accent1 });
  text(s, "API, prévision météo Open-Meteo, planification Prefect, contrôle de dérive, gates, Kubernetes, applications, alerte.",
    { x: 0.85, y: 5.35, w: 5.4, h: 1.15, fontSize: 14 });
  card(s, 6.8, 4.75, 5.9, 1.85, C.background2);
  text(s, "Simulé (faute d'accès aux compteurs)", { x: 7.05, y: 4.9, w: 5.4, h: 0.4, fontSize: 16, bold: true, color: C.accent3 });
  text(s, "L'arrivée des mesures : le simulateur rejoue 2017 semaine par semaine. En production, un connecteur vers les compteurs le remplace.",
    { x: 7.05, y: 5.35, w: 5.4, h: 1.15, fontSize: 14 });

  // ================= 4. Architecture =================
  s = slide("CONTENT", "Architecture d'ensemble",
    "Parcourez le schéma de gauche à droite : les données sont versionnées par DVC, l'entraînement est suivi dans MLflow, le registre et les gates décident du champion, l'API le sert en Docker puis Kubernetes. En bas, la boucle de surveillance : le simulateur fait arriver les données, drift_check détecte la dérive et relance retrain via Prefect. Les clients Flutter et Node-RED consomment l'API.");
  box(s, 0.6, 1.5, 2.2, 1.0, "Données", "UCI, Marrakech, Open-Meteo", C.accent4);
  box(s, 3.3, 1.5, 2.2, 1.0, "DVC", "clean → … → evaluate");
  box(s, 6.0, 1.5, 2.2, 1.0, "MLflow", "runs + registre");
  box(s, 8.7, 1.5, 2.0, 1.0, "Quality gates", "@champion", C.text2);
  box(s, 11.1, 1.5, 1.6, 1.0, "API", "FastAPI", C.accent2, C.text1);
  arrow(s, 2.8, 2.0, 3.3, 2.0); arrow(s, 5.5, 2.0, 6.0, 2.0); arrow(s, 8.2, 2.0, 8.7, 2.0); arrow(s, 10.7, 2.0, 11.1, 2.0);
  box(s, 9.2, 3.2, 3.5, 0.95, "Docker Compose  ·  Kubernetes (kind)", "2 réplicas, rolling update, rollback", C.background2, C.text2);
  arrow(s, 11.9, 2.5, 11.9, 3.2);
  box(s, 9.2, 4.75, 1.65, 0.9, "Flutter", "Android + web", C.accent4);
  box(s, 11.05, 4.75, 1.65, 0.9, "Node-RED", "alerte de pic", C.accent3);
  arrow(s, 10.0, 4.15, 10.0, 4.75); arrow(s, 11.9, 4.15, 11.9, 4.75);
  box(s, 0.6, 4.75, 2.6, 0.9, "Simulateur", "rejeu 2017 + canicule", C.accent3);
  box(s, 3.7, 4.75, 2.4, 0.9, "drift_check", "MAPE glissante 7 j", C.text2);
  box(s, 6.6, 4.75, 2.1, 0.9, "retrain", "flow Prefect", C.text2);
  arrow(s, 3.2, 5.2, 3.7, 5.2); arrow(s, 6.1, 5.2, 6.6, 5.2);
  arrow(s, 7.65, 4.75, 7.1, 2.5);
  text(s, "Prefect orchestre la boucle : réentraînement hebdomadaire, contrôle de dérive quotidien, réentraînement déclenché par la dérive.",
    { x: 0.6, y: 6.05, w: 12.1, h: 0.6, fontSize: 14, color: C.accent5, italic: true });

  // ================= 5. Stack =================
  s = slide("CONTENT", "La pile technique : un outil par problème",
    "Une diapositive de synthèse : pour chaque outil, le problème qu'il résout dans le projet. Retenez la logique : on n'a pas empilé des outils, chacun répond à une question MLOps précise.");
  const stack = [
    [si.SiPython, "Python 3.12", "pandas, scikit-learn, FLAML, H2O"], [si.SiDvc, "DVC", "versions des données, pipeline"],
    [si.SiMlflow, "MLflow", "suivi des runs, registre, alias"], [si.SiPrefect, "Prefect", "orchestration, planification"],
    [si.SiFastapi, "FastAPI", "API de prévision sécurisée"], [si.SiDocker, "Docker", "images, docker-compose"],
    [si.SiKubernetes, "Kubernetes (kind)", "déploiement sans coupure"], [fa.FaThermometerHalf, "Simulateur", "rejeu de production, canicule"],
    [si.SiFlutter, "Flutter", "app Android et web"], [si.SiNodered, "Node-RED", "alerte métier, tableau de bord"],
    [fa.FaFlask, "Orange / H2O Flow", "exploration visuelle"], [si.SiGit, "Git", "code, une étape = un commit"],
  ];
  for (let i = 0; i < stack.length; i++) {
    const col = i % 4, row = Math.floor(i / 4);
    const x = 0.6 + col * 3.08, y = 1.5 + row * 1.75;
    card(s, x, y, 2.85, 1.5);
    await iconDot(s, stack[i][0], x + 0.2, y + 0.25, 0.62, row === 1 ? C.text2 : C.accent1);
    text(s, stack[i][1], { x: x + 0.95, y: y + 0.22, w: 1.85, h: 0.45, fontSize: 16, bold: true, color: C.text2 });
    text(s, stack[i][2], { x: x + 0.95, y: y + 0.68, w: 1.8, h: 0.75, fontSize: 13 });
  }

  // ================= Key concepts =================
  s = slide("CONTENT", "Huit notions à connaître",
    "Le vocabulaire utilisé dans la suite. Prenez le temps de le poser : le jury jugera surtout la compréhension de ces notions.");
  const concepts = [[fa.FaPercent, "MAPE", "erreur moyenne en % de la valeur réelle ; comparable entre kW et ampères"],
    [fa.FaHistory, "Backtest glissant", "entraîner sur le passé, tester sur le mois suivant, plusieurs fois"],
    [fa.FaLock, "Fuite de données", "utiliser une info inconnue au moment de prévoir ; interdite ici"],
    [fa.FaCodeBranch, "Reproductibilité", "mêmes code, données et paramètres → même modèle (DVC)"],
    [fa.FaTrophy, "Champion / challenger", "modèle en service / nouveau candidat (alias MLflow)"],
    [fa.FaShieldAlt, "Quality gate", "contrôle automatique avant toute promotion"],
    [fa.FaChartLine, "Dérive (drift)", "le modèle se trompe plus qu'au départ : le monde a changé"],
    [fa.FaRocket, "Rolling update", "remplacer les pods un par un, sans coupure de service"]];
  for (let i = 0; i < 8; i++) {
    const col = i % 4, row = Math.floor(i / 4), x = 0.6 + col * 3.08, y = 1.5 + row * 2.6;
    card(s, x, y, 2.85, 2.35);
    await iconDot(s, concepts[i][0], x + 0.2, y + 0.22, 0.6, row ? C.text2 : C.accent1);
    text(s, concepts[i][1], { x: x + 0.2, y: y + 0.95, w: 2.5, h: 0.4, fontSize: 16, bold: true, color: C.text2 });
    text(s, concepts[i][2], { x: x + 0.2, y: y + 1.38, w: 2.5, h: 0.9, fontSize: 13 });
  }

  // ================= Section: data =================
  sect("Données et pipeline", "Sources, variables sans fuite, pipeline DVC reproductible",
    "Première partie : d'où viennent les données et comment on garantit qu'on peut tout refaire à l'identique.");

  s = slide("CONTENT", "Sept séries, trois sources, une météo commune",
    "Trois jeux publics ou fournis, de périodes et d'unités différentes : c'est une raison de choisir la MAPE (en %) comme métrique principale. La météo horaire vient d'Open-Meteo pour chaque ville. Le nettoyage remet tout au pas horaire et documente les défauts (reports/data_quality.json).");
  table(s, [["Série", "Source", "Période", "Unité", "Particularité"],
    ["Tétouan — Quads", "UCI 849", "2017", "kW", "zone la plus régulière"],
    ["Tétouan — Smir", "UCI 849", "2017", "kW", "station balnéaire, été touristique"],
    ["Tétouan — Boussafou", "UCI 849", "2017", "kW", "fortes variations"],
    ["Laâyoune", "UCI 1158", "2022–2024", "A", "réseau saharien"],
    ["Boujdour", "UCI 1158", "2022–2024", "A", "petit réseau"],
    ["Foum El Oued", "UCI 1158", "2022–2024", "A", "charge très irrégulière"],
    ["Marrakech", "jeu 2023", "2023", "—", "grande ville, climat chaud"]],
    { x: 0.6, y: 1.5, w: 8.2, colW: [2.2, 1.2, 1.25, 0.8, 2.75] });
  card(s, 9.2, 1.5, 3.5, 4.9);
  await iconDot(s, fa.FaCloudSun, 9.45, 1.75, 0.62, C.accent2, HEX.dk1);
  text(s, "Météo Open-Meteo", { x: 9.45, y: 2.5, w: 3.1, h: 0.4, fontSize: 17, bold: true, color: C.text2 });
  bullets(s, ["Température, humidité, vent, au pas horaire",
    "API archive pour l'historique et les jours anciens",
    "API forecast pour les jours récents ou futurs",
    "Coordonnées de chaque ville dans params.yaml"], { x: 9.45, y: 3.0, w: 3.05, h: 3.2, fontSize: 14 });

  s = slide("CONTENT", "Des variables sans fuite de données",
    "Point clé du jury : la fuite de données. On prévoit J+1 la veille, donc la charge de J+1 est inconnue : tous les retards font au moins 24 h. À l'inférence, la charge du jour prévu est effacée avant le calcul, et un test le vérifie. La météo de J+1 est une prévision météo, disponible la veille.");
  card(s, 0.6, 1.5, 5.6, 5.0);
  text(s, "Variables d'une heure h du jour J+1", { x: 0.85, y: 1.7, w: 5.2, h: 0.4, fontSize: 17, bold: true, color: C.text2 });
  bullets(s, [[{ text: "Retards : ", options: { bold: true } }, { text: "charge à h la veille (24 h) et la semaine passée (168 h)" }],
    [{ text: "Moyenne glissante : ", options: { bold: true } }, { text: "24 h, décalée de 24 h" }],
    [{ text: "Calendrier : ", options: { bold: true } }, { text: "heure, jour, mois, week-end, jours fériés, Ramadan" }],
    [{ text: "Météo de J+1 : ", options: { bold: true } }, { text: "température, humidité, vent" }]], { x: 0.85, y: 2.25, w: 5.15, h: 4.0 });
  // timeline
  text(s, "Ce qu'on sait la veille au soir", { x: 6.7, y: 1.6, w: 6, h: 0.4, fontSize: 17, bold: true, color: C.text2 });
  const tl = [["J-7", C.accent4, "retard 168 h"], ["J-1", C.accent4, "retard 24 h"], ["J", C.accent1, "aujourd'hui (connu)"], ["J+1", C.accent3, "à prévoir : charge inconnue"]];
  for (let i = 0; i < 4; i++) {
    const x = 6.7 + i * 1.55;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.3, w: 1.35, h: 0.8, rectRadius: 0.06, fill: { color: tl[i][1] }, line: { color: tl[i][1] } });
    text(s, tl[i][0], { x, y: 2.3, w: 1.35, h: 0.8, fontSize: 20, bold: true, color: C.background1, align: "center", valign: "middle" });
    text(s, tl[i][2], { x, y: 3.2, w: 1.4, h: 0.8, fontSize: 12, color: C.accent5, align: "center" });
  }
  card(s, 6.7, 4.35, 6.0, 2.15, C.background2);
  await iconDot(s, fa.FaLock, 6.95, 4.6, 0.62, C.accent3);
  text(s, "Garde-fou testé", { x: 7.8, y: 4.6, w: 4.7, h: 0.4, fontSize: 17, bold: true, color: C.text2 });
  text(s, "À l'inférence, la charge du jour prévu est effacée avant de calculer les variables ; le backtest n'utilise jamais un mois futur pour entraîner.",
    { x: 7.8, y: 5.05, w: 4.7, h: 1.35, fontSize: 14 });

  s = slide("CONTENT", "Pipeline DVC : tout refaire à l'identique",
    "dvc.yaml décrit six étapes avec leurs entrées (code, données, paramètres) et sorties. dvc repro ne recalcule que ce qui a changé ; dvc.lock garde l'empreinte de tout. Avec git checkout + dvc pull + dvc repro, n'importe qui retrouve exactement le même modèle. C'est l'étape 1 de la démo.");
  const steps = ["clean", "weather", "prepare", "features", "train", "evaluate"];
  const sub = ["charge horaire nettoyée", "météo Open-Meteo", "charge + météo", "retards, calendrier", "backtest + MLflow", "métriques, graphiques"];
  for (let i = 0; i < 6; i++) {
    const x = 0.6 + i * 2.08;
    box(s, x, 1.7, 1.75, 1.1, steps[i], sub[i], i >= 4 ? C.text2 : C.accent1);
    if (i < 5) arrow(s, x + 1.75, 2.25, x + 2.08, 2.25);
  }
  const dvcPts = [[fa.FaCodeBranch, "Git + DVC", "Git versionne le code et les empreintes ; le contenu des fichiers lourds est dans le remote DVC."],
    [fa.FaSyncAlt, "Recalcul minimal", "Un paramètre change dans params.yaml : seules les étapes qui en dépendent sont relancées."],
    [fa.FaSearch, "Traçabilité", "dvc.lock relie chaque sortie au code, aux données et aux paramètres qui l'ont produite."]];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.1;
    card(s, x, 3.4, 3.85, 2.9);
    await iconDot(s, dvcPts[i][0], x + 0.25, 3.65);
    text(s, dvcPts[i][1], { x: x + 0.25, y: 4.45, w: 3.4, h: 0.4, fontSize: 17, bold: true, color: C.text2 });
    text(s, dvcPts[i][2], { x: x + 0.25, y: 4.9, w: 3.4, h: 1.3, fontSize: 14 });
  }

  // ================= Orange =================
  s = slide("CONTENT", "Orange : explorer avant d'industrialiser",
    "Avant d'écrire le pipeline, on explore les données avec Orange, sans code. Le workflow charge le fichier préparé, filtre une série, puis enchaîne statistiques, distributions, nuages de points, profil horaire, corrélations et comparaison de modèles. Orange sert à comprendre et à prototyper vite ; le pipeline Python, lui, est versionné, tracé et déployable : c'est lui qui part en production.");
  imgOr(s, CAP + "/02_orange/01_workflow.png", 0.6, 1.45, 7.6, 4.75, "Workflow Orange d'exploration");
  card(s, 8.6, 1.45, 4.1, 4.75);
  text(s, "Ce que l'on vérifie", { x: 8.85, y: 1.65, w: 3.6, h: 0.4, fontSize: 17, bold: true, color: C.text2 });
  bullets(s, [[{ text: "Column Statistics : ", options: { bold: true } }, { text: "ordres de grandeur, 0 % de valeurs manquantes" }],
    [{ text: "Distributions : ", options: { bold: true } }, { text: "effet week-end et Ramadan" }],
    [{ text: "Scatter Plot : ", options: { bold: true } }, { text: "charge vs température, charge vs veille" }],
    [{ text: "Correlations : ", options: { bold: true } }, { text: "variables les plus utiles" }],
    [{ text: "Test and Score : ", options: { bold: true } }, { text: "premiers modèles, découpage temporel" }]],
    { x: 8.85, y: 2.15, w: 3.65, h: 3.9, fontSize: 14 });
  text(s, "Orange pour comprendre et prototyper · Python + DVC + MLflow pour produire", { x: 0.6, y: 6.35, w: 12.1, h: 0.4, fontSize: 14, italic: true, color: C.accent1 });

  s = slide("CONTENT", "Ce que les données nous ont appris",
    "Quatre constats d'Orange qui ont guidé la modélisation. La charge d'hier à la même heure prédit très bien celle d'aujourd'hui : d'où les retards et la référence naïve. La relation avec la température n'est pas linéaire : d'où des modèles non linéaires. Le profil horaire a un creux la nuit et un pic le soir. Les retards sont corrélés entre eux : d'où la régularisation Ridge.");
  const learn = [["05_scatter_temperature.png", "Charge vs température", "relation non linéaire → modèles non linéaires (FLAML, H2O)"],
    ["06_scatter_lag24.png", "Charge vs charge de la veille", "nuage sur la diagonale → retards de 24 h et 168 h"],
    ["07_profil_horaire.png", "Profil horaire moyen", "creux la nuit, pic le soir → variable heure"],
    ["08_correlations.png", "Corrélations", "retards corrélés entre eux → régularisation Ridge"]];
  for (let i = 0; i < 4; i++) {
    const x = 0.6 + (i % 2) * 6.15, y = 1.45 + Math.floor(i / 2) * 2.65;
    imgOr(s, CAP + "/02_orange/" + learn[i][0], x, y, 3.7, 2.31, learn[i][1]);
    text(s, learn[i][1], { x: x + 3.9, y: y + 0.1, w: 2.1, h: 0.75, fontSize: 15, bold: true, color: C.text2 });
    text(s, learn[i][2], { x: x + 3.9, y: y + 0.9, w: 2.1, h: 1.3, fontSize: 13 });
  }

  s = slide("CONTENT", "Orange Test and Score : un premier verdict",
    "Dans Orange, on compare régression linéaire, Random Forest et kNN sur Tétouan Quads, avec un découpage temporel : entraînement de janvier à septembre, test d'octobre à décembre. Résultat : régression linéaire 3,16 %, Random Forest 3,41 %, kNN 3,59 % de MAPE ; le modèle linéaire gagne parce que les retards (charge de la veille) portent l'essentiel de l'information. Jamais de validation croisée aléatoire : elle mélangerait passé et futur. Les ordres de grandeur de MAPE rejoignent ceux du pipeline, ce qui confirme les choix ; le pipeline va plus loin avec le backtest glissant sur six mois et l'AutoML.");
  imgOr(s, CAP + "/02_orange/10_test_and_score_zoom.png", 0.6, 1.45, 7.6, 3.68, "Orange Test and Score : MAPE par modèle sur le jeu de test");
  text(s, "« Test on test data » : apprentissage janv.–sept., test oct.–déc. ; pas de validation croisée aléatoire, qui mélangerait passé et futur",
    { x: 0.6, y: 5.3, w: 7.6, h: 0.8, fontSize: 13, italic: true, color: C.accent1 });
  card(s, 8.6, 1.45, 4.1, 2.3);
  text(s, "MAPE sur oct. → déc. 2017", { x: 8.85, y: 1.6, w: 3.6, h: 0.4, fontSize: 16, bold: true, color: C.text2 });
  text(s, [{ text: "Régression linéaire : 3,16 %", options: { bold: true, color: C.accent1, breakLine: true } },
    { text: "Random Forest : 3,41 %", options: { breakLine: true } }, { text: "kNN : 3,59 %", options: { breakLine: true } },
    { text: "6 384 h d'entraînement (janv.–sept.), 2 184 h de test", options: { fontSize: 12, color: C.accent5 } }],
    { x: 8.85, y: 2.05, w: 3.65, h: 1.6, fontSize: 14 });
  card(s, 8.6, 3.95, 4.1, 2.25, C.background2);
  text(s, "Orange → pipeline", { x: 8.85, y: 4.1, w: 3.6, h: 0.4, fontSize: 16, bold: true, color: C.text2 });
  text(s, "même ordre de grandeur de MAPE ; le pipeline ajoute le backtest sur 6 mois, l'AutoML et la traçabilité (meilleur Quads : 3,50 %)",
    { x: 8.85, y: 4.55, w: 3.65, h: 1.55, fontSize: 14 });

  // ================= Section: models =================
  sect("Modélisation et registre", "Backtest glissant, MLflow, quality gates, Prefect",
    "Deuxième partie : comment les modèles sont choisis, tracés et promus automatiquement.");

  s = slide("CONTENT", "Quatre candidats, évalués par backtest glissant",
    "Le backtest walk-forward est la seule évaluation honnête d'une série temporelle : on entraîne sur le passé et on teste sur le mois suivant, six fois. La référence naïve J-7 est le minimum à battre. H2O est comparé mais pas servi : il exige une machine Java de 2 à 3 Go par pod.");
  const models = [["Référence J-7", "demain = la semaine dernière", C.accent5], ["Ridge", "linéaire régularisé, rapide", C.accent4],
    ["FLAML", "AutoML : LightGBM, XGBoost, RF (30 s)", C.accent1], ["H2O AutoML", "étalon, non servi (JVM)", C.text2]];
  for (let i = 0; i < 4; i++) box(s, 0.6, 1.5 + i * 1.22, 4.2, 1.0, models[i][0], models[i][1], models[i][2]);
  text(s, "Backtest walk-forward (6 plis mensuels)", { x: 5.4, y: 1.5, w: 7.3, h: 0.4, fontSize: 17, bold: true, color: C.text2 });
  for (let k = 0; k < 6; k++) {
    const y = 2.0 + k * 0.42;
    s.addShape(pres.shapes.RECTANGLE, { x: 5.4, y, w: 2.4 + k * 0.75, h: 0.32, fill: { color: HEX.accent1 }, line: { color: HEX.accent1 } });
    s.addShape(pres.shapes.RECTANGLE, { x: 7.8 + k * 0.75, y, w: 0.75, h: 0.32, fill: { color: HEX.accent2 }, line: { color: HEX.accent2 } });
    text(s, "pli " + (k + 1), { x: 5.5, y, w: 1, h: 0.32, fontSize: 12, color: C.background1, valign: "middle" });
  }
  s.addShape(pres.shapes.RECTANGLE, { x: 5.4, y: 4.75, w: 0.3, h: 0.25, fill: { color: HEX.accent1 }, line: { color: HEX.accent1 } });
  text(s, "entraînement", { x: 5.8, y: 4.72, w: 1.6, h: 0.3, fontSize: 12, color: C.accent5 });
  s.addShape(pres.shapes.RECTANGLE, { x: 7.5, y: 4.75, w: 0.3, h: 0.25, fill: { color: HEX.accent2 }, line: { color: HEX.accent2 } });
  text(s, "mois de test", { x: 7.9, y: 4.72, w: 1.6, h: 0.3, fontSize: 12, color: C.accent5 });
  card(s, 5.4, 5.25, 7.3, 1.3, C.background2);
  text(s, [{ text: "Métrique principale : MAPE ", options: { bold: true, color: C.text2 } },
    { text: "(erreur absolue moyenne en %). Lisible par le métier et comparable entre kW et A. On suit aussi RMSE, l'erreur sur le pic et le gain vs la référence." }],
    { x: 5.6, y: 5.4, w: 6.9, h: 1.05, fontSize: 14 });

  s = slide("CONTENT", "Tous les modèles battent la référence naïve",
    "Lecture du graphique : en vert clair la référence J-7, en vert foncé le meilleur modèle. Gains de 20 à 46 %. Foum El Oued reste la plus difficile (petit réseau, charge irrégulière). Ridge gagne sur Boussafou et Foum El Oued : un modèle simple bien nourri en variables peut battre l'AutoML.");
  const series = ["Tétouan Quads", "Tétouan Smir", "Tétouan Boussafou", "Laâyoune", "Boujdour", "Foum El Oued", "Marrakech"];
  s.addChart(pres.charts.BAR, [
    { name: "Référence naïve J-7", labels: series, values: [4.51, 6.43, 9.84, 6.33, 11.02, 25.80, 11.92] },
    { name: "Meilleur modèle", labels: series, values: [3.50, 5.13, 5.32, 4.28, 7.20, 14.94, 8.75] }],
    { x: 0.6, y: 1.45, w: 8.4, h: 5.2, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent6, HEX.accent1],
      showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 10, dataLabelFormatCode: "0.0", dataLabelColor: HEX.dk1,
      dataLabelFontFace: "+mn-lt", showLegend: true, legendPos: "t", legendFontSize: 12, legendFontFace: "+mn-lt",
      catAxisLabelColor: HEX.accent5, valAxisLabelColor: HEX.accent5, catAxisLabelFontSize: 11, valAxisLabelFontSize: 11,
      catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", valGridLine: { color: "E3E8E5", size: 0.5 }, catGridLine: { style: "none" },
      showTitle: true, title: "MAPE du backtest (%) — plus bas = mieux", titleFontSize: 14, titleColor: HEX.dk2, titleFontFace: "+mn-lt",
      valAxisMinVal: 0 });
  bigStat(s, 9.4, 1.6, 3.3, "20–46 %", "de gain sur la référence naïve, selon la série");
  card(s, 9.4, 3.6, 3.3, 3.0, C.background2);
  text(s, "Meilleur modèle par série", { x: 9.6, y: 3.75, w: 3.0, h: 0.4, fontSize: 15, bold: true, color: C.text2 });
  bullets(s, ["H2O : Quads, Smir, Laâyoune, Boujdour", "Ridge : Boussafou, Foum El Oued", "FLAML : Marrakech",
    "Servi par l'API : meilleur modèle hors H2O"], { x: 9.6, y: 4.2, w: 3.0, h: 2.3, fontSize: 13 });

  s = slide("CONTENT", "MLflow : chaque modèle est tracé et versionné",
    "Montrez la capture : le modèle load-tetouan-quads, sa version 5 avec l'alias champion et ses tags (train_end, data_md5, run_id, mape, promoted_at). C'est la traçabilité complète : une réponse de l'API donne la version, la version donne le run, le run donne le commit et l'empreinte des données.");
  img(s, CAP + "/web/mlflow_model_quads.png", 0.6, 1.45, 7.6, 4.75, "Registre MLflow : load-tetouan-quads, version 5 @champion");
  card(s, 8.6, 1.45, 4.1, 4.75);
  text(s, "Ce que l'on voit", { x: 8.85, y: 1.65, w: 3.6, h: 0.4, fontSize: 17, bold: true, color: C.text2 });
  bullets(s, [[{ text: "Suivi : ", options: { bold: true } }, { text: "un run par série et par modèle (paramètres, métriques, graphiques)" }],
    [{ text: "Registre : ", options: { bold: true } }, { text: "un modèle par série, des versions" }],
    [{ text: "Alias : ", options: { bold: true } }, { text: "@champion servi, @challenger candidat" }],
    [{ text: "Tags : ", options: { bold: true } }, { text: "train_end, data_md5, run_id, métriques, promoted_by" }]], { x: 8.85, y: 2.15, w: 3.65, h: 3.9, fontSize: 14 });
  text(s, "Réponse API → version → run → commit Git + empreinte DVC", { x: 0.6, y: 6.35, w: 12.1, h: 0.4, fontSize: 14, italic: true, color: C.accent1 });

  s = slide("CONTENT", "Quality gates : aucune régression en production",
    "Trois contrôles automatiques avant toute promotion. Exemple réel tiré de la simulation : après la canicule, Quads et Smir ont été promus, Boussafou refusé car son challenger était légèrement moins bon (4,56 % contre 4,45 %). Le champion reste alors en place : c'est le comportement voulu.");
  const gates = [[fa.FaChartLine, "MAPE < champion", "le challenger doit faire mieux que le modèle en production"],
    [fa.FaBolt, "Gain ≥ 10 %", "sur la référence naïve J-7, sinon le modèle n'apporte rien"],
    [fa.FaClock, "Latence p95 < 100 ms", "pour une prévision de 24 h, mesurée sur 50 appels"]];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.1;
    card(s, x, 1.5, 3.85, 1.9);
    await iconDot(s, gates[i][0], x + 0.25, 1.72);
    text(s, gates[i][1], { x: x + 1.05, y: 1.75, w: 2.7, h: 0.5, fontSize: 18, bold: true, color: C.text2 });
    text(s, gates[i][2], { x: x + 0.25, y: 2.45, w: 3.4, h: 0.9, fontSize: 14 });
  }
  text(s, "Décision réelle après la canicule simulée (reports/gates_report.json)", { x: 0.6, y: 3.7, w: 12, h: 0.4, fontSize: 16, bold: true, color: C.text2 });
  const ok = HEX.lt2, ko = "F6DCD6";
  table(s, [["Série", "Challenger", "MAPE challenger", "MAPE champion", "Gain vs J-7", "Latence p95", "Décision"],
    [cell("Tétouan Quads", ok), cell("v5", ok), cell("4,19 %", ok), cell("4,45 %", ok), cell("18,3 %", ok), cell("9,9 ms", ok), cell("PROMU", ok, HEX.accent1, true)],
    [cell("Tétouan Smir", ok), cell("v5", ok), cell("6,00 %", ok), cell("6,12 %", ok), cell("14,8 %", ok), cell("38,0 ms", ok), cell("PROMU", ok, HEX.accent1, true)],
    [cell("Tétouan Boussafou", ko), cell("v5", ko), cell("4,56 %", ko), cell("4,45 %", ko), cell("45,0 %", ko), cell("22,8 ms", ko), cell("REFUSÉ", ko, HEX.accent3, true)]],
    { x: 0.6, y: 4.2, w: 12.1, colW: [2.3, 1.3, 1.8, 1.8, 1.6, 1.6, 1.7] });

  s = slide("CONTENT", "Prefect : l'orchestration de la boucle",
    "Deux flows déployés sur un work pool, exécutés par un worker conteneurisé. retrain enchaîne dvc repro, l'enregistrement des challengers, les gates et la promotion, et publie le tableau des gates comme artefact. drift_check calcule la dérive et déclenche retrain si besoin. L'interface garde l'historique de chaque exécution.");
  img(s, CAP + "/web/prefect_runs.png", 0.6, 1.45, 7.6, 4.75, "Interface Prefect : historique des runs");
  card(s, 8.6, 1.45, 4.1, 2.25);
  text(s, "retrain  ·  chaque semaine", { x: 8.85, y: 1.6, w: 3.7, h: 0.4, fontSize: 16, bold: true, color: C.text2 });
  text(s, "dvc repro → enregistrer les challengers → quality gates → promotion", { x: 8.85, y: 2.05, w: 3.65, h: 1.5, fontSize: 14 });
  card(s, 8.6, 3.95, 4.1, 2.25);
  text(s, "drift_check  ·  chaque jour", { x: 8.85, y: 4.1, w: 3.7, h: 0.4, fontSize: 16, bold: true, color: C.text2 });
  text(s, "MAPE glissante du champion vs seuil → déclenche retrain en cas de dérive", { x: 8.85, y: 4.55, w: 3.65, h: 1.5, fontSize: 14 });
  text(s, "Pourquoi pas un cron ? Historique, état de chaque tâche, reprises, paramètres, un flow qui en déclenche un autre.",
    { x: 0.6, y: 6.35, w: 12.1, h: 0.4, fontSize: 14, italic: true, color: C.accent1 });

  // ================= Section: serving =================
  sect("Service et déploiement", "FastAPI, Docker, Kubernetes sans coupure",
    "Troisième partie : comment le modèle est servi, sécurisé et déployé sans interruption.");

  s = slide("CONTENT", "L'API de prévision : FastAPI sécurisée",
    "L'API sert les champions. /ready ne passe à 200 qu'après chargement et préchauffage des 7 modèles : c'est ce qui permet à Kubernetes de ne pas envoyer de trafic trop tôt. La clé n'est jamais stockée en clair : seule son empreinte SHA-256 est dans la configuration.");
  table(s, [["Endpoint", "Rôle"], ["GET /forecast", "24 valeurs, pic, version du modèle, source météo (sans date : J+1)"],
    ["GET /models", "champions, versions et dates prévisibles"], ["GET /health", "le processus vit (liveness)"],
    ["GET /ready", "7 modèles chargés et préchauffés (readiness)"], ["GET /metrics", "métriques Prometheus"], ["/docs", "Swagger interactif"]],
    { x: 0.6, y: 1.5, w: 6.6, colW: [1.7, 4.9], fontSize: 13 });
  card(s, 0.6, 5.05, 6.6, 1.6, C.background2);
  await iconDot(s, fa.FaLock, 0.85, 5.3, 0.62, C.accent3);
  text(s, "Clé X-API-Key (empreinte SHA-256), 60 requêtes/min par clé, CORS restreint, conteneur non-root.",
    { x: 1.7, y: 5.25, w: 5.35, h: 1.3, fontSize: 14 });
  img(s, CAP + "/web/swagger.png", 7.6, 1.5, 5.1, 3.19, "Swagger de l'API GridCast");
  text(s, "Codes d'erreur : 401 clé · 404 série · 422 date ou historique · 429 débit · 503 modèle ou météo indisponible",
    { x: 7.6, y: 4.95, w: 5.1, h: 1.0, fontSize: 13, color: C.accent5 });

  s = slide("CONTENT", "Docker Compose : la pile complète en une commande",
    "make up construit et lance tous les services avec healthchecks et limites mémoire. Le serveur MLflow sert aussi les artefacts des modèles. Le service web sert la version web de l'app Flutter.");
  const svc = [[si.SiMlflow, "mlflow", ":5000", "suivi + registre"], [si.SiFastapi, "api", ":8000", "prévisions"],
    [si.SiPrefect, "prefect-server", ":4200", "UI + planification"], [fa.FaCogs, "prefect-worker", "—", "exécute les flows"],
    [si.SiFlutter, "web", ":8081", "app Flutter web"]];
  for (let i = 0; i < 5; i++) {
    const x = 0.6 + i * 2.46;
    card(s, x, 1.6, 2.25, 2.9);
    await iconDot(s, svc[i][0], x + 0.8, 1.85, 0.66);
    text(s, svc[i][1], { x: x + 0.1, y: 2.7, w: 2.05, h: 0.4, fontSize: 16, bold: true, color: C.text2, align: "center" });
    text(s, svc[i][2], { x: x + 0.1, y: 3.15, w: 2.05, h: 0.4, fontSize: 18, color: C.accent1, align: "center", bold: true });
    text(s, svc[i][3], { x: x + 0.1, y: 3.6, w: 2.05, h: 0.6, fontSize: 13, color: C.accent5, align: "center" });
  }
  card(s, 0.6, 4.9, 12.1, 1.65, C.background2);
  await iconDot(s, si.SiDocker, 0.85, 5.2, 0.62, C.accent4);
  text(s, "Images : API (non-root, modèles chargés depuis MLflow), worker Prefect, serveur MLflow. Chaque service a un healthcheck et une limite mémoire, pour tenir dans 16 Go avec Kubernetes et l'émulateur.",
    { x: 1.7, y: 5.1, w: 10.8, h: 1.3, fontSize: 14 });

  s = slide("CONTENT", "Kubernetes : déploiement sans coupure",
    "Expliquez le schéma : le Service répartit vers deux pods. Pendant un rolling update, Kubernetes crée un pod v2, attend qu'il soit ready (modèles chargés + préchauffés), puis seulement arrête un pod v1. Le preStop fait répondre Connection: close pendant 10 s pour que les clients se reconnectent ailleurs.");
  box(s, 0.6, 3.0, 2.0, 1.2, "Clients", "load test, Flutter, Node-RED", C.accent4);
  box(s, 3.2, 3.0, 2.4, 1.2, "Service NodePort", "127.0.0.1:8095", C.text2);
  arrow(s, 2.6, 3.6, 3.2, 3.6);
  box(s, 6.3, 1.7, 2.6, 1.1, "pod v1", "ready ✓  · preStop drain", C.accent1);
  box(s, 6.3, 3.05, 2.6, 1.1, "pod v1", "ready ✓", C.accent1);
  box(s, 6.3, 4.4, 2.6, 1.1, "pod v2 (nouveau)", "attend /ready = 200", C.accent2, C.text1);
  arrow(s, 5.6, 3.6, 6.3, 2.25); arrow(s, 5.6, 3.6, 6.3, 3.6);
  bullets(s, [[{ text: "2 réplicas, ", options: { bold: true } }, { text: "maxUnavailable 0, maxSurge 1" }],
    [{ text: "readiness /ready : ", options: { bold: true } }, { text: "pas de trafic avant préchauffage" }],
    [{ text: "liveness /health : ", options: { bold: true } }, { text: "redémarrage si bloqué" }],
    [{ text: "preStop : ", options: { bold: true } }, { text: "drainage keep-alive, 10 s" }],
    [{ text: "PodDisruptionBudget, ", options: { bold: true } }, { text: "ConfigMap, Secret" }],
    [{ text: "Sécurité : ", options: { bold: true } }, { text: "système de fichiers en lecture seule, capacités supprimées" }]],
    { x: 9.3, y: 1.6, w: 3.4, h: 4.9, fontSize: 14 });

  s = slide("CONTENT", "Mesuré sous charge : zéro erreur",
    "On ne prouve pas l'absence de coupure, on la mesure : un test de charge tourne pendant tout le déploiement. Rolling update : 3652 requêtes, 0 erreur, les réponses passent de v1 à v2. Image cassée : son pod ne devient jamais ready, il ne reçoit aucun trafic, puis rollback : 3946 requêtes, 0 erreur.");
  card(s, 0.6, 1.5, 5.9, 4.0);
  await iconDot(s, fa.FaRocket, 0.85, 1.75);
  text(s, "Rolling update v1 → v2", { x: 1.7, y: 1.8, w: 4.6, h: 0.5, fontSize: 18, bold: true, color: C.text2 });
  bigStat(s, 0.85, 2.55, 2.6, "0", "erreur sur 3 652 requêtes");
  bigStat(s, 3.5, 2.55, 2.9, "1 671 → 1 981", "réponses v1 puis v2", C.accent4, 28);
  text(s, "latence p50 294 ms · p95 703 ms (sur un portable chargé)", { x: 0.85, y: 4.6, w: 5.5, h: 0.6, fontSize: 13, color: C.accent5 });
  card(s, 6.8, 1.5, 5.9, 4.0);
  await iconDot(s, fa.FaBug, 7.05, 1.75, 0.62, C.accent3);
  text(s, "Image cassée puis rollback", { x: 7.9, y: 1.8, w: 4.6, h: 0.5, fontSize: 18, bold: true, color: C.text2 });
  bigStat(s, 7.05, 2.55, 2.6, "0", "erreur sur 3 946 requêtes");
  bigStat(s, 9.7, 2.55, 2.9, "0", "réponse servie par l'image cassée", C.accent3);
  text(s, "le pod cassé reste 0/1, les pods v2 continuent de servir", { x: 7.05, y: 4.6, w: 5.5, h: 0.6, fontSize: 13, color: C.accent5 });
  card(s, 0.6, 5.75, 12.1, 0.9, C.background2);
  text(s, [{ text: "Bug trouvé par la mesure : ", options: { bold: true, color: C.accent3 } },
    { text: "1 erreur sur 5 269 avant correctif (connexion keep-alive fermée par un pod en arrêt) → drainage « Connection: close » → 0 erreur." }],
    { x: 0.85, y: 5.85, w: 11.7, h: 0.7, fontSize: 14, valign: "middle" });

  // ================= Section: monitoring =================
  sect("Surveillance et dérive", "Rejeu de production, canicule, réentraînement automatique",
    "Quatrième partie : le cœur MLOps. Que se passe-t-il quand le monde change après le déploiement ?");

  s = slide("CONTENT", "Détecter la dérive",
    "Une fois en production, on compare la MAPE glissante sur 7 jours du champion, calculée sur les données arrivées après son entraînement, à un seuil propre à chaque modèle. Le facteur 1,5 tolère la variabilité normale ; le plancher de 5 % évite les fausses alertes pour les modèles très précis.");
  card(s, 0.6, 1.5, 12.1, 1.6, C.text2);
  text(s, "dérive  ⇔  MAPE glissante 7 j  >  max( 1,5 × MAPE de backtest du champion ,  5 % )",
    { x: 0.8, y: 1.5, w: 11.7, h: 1.6, fontSize: 21, bold: true, color: C.background1, align: "center", valign: "middle", fontFace: THEME.headFontFace });
  const dr = [[fa.FaClock, "Fenêtre de 7 jours", "au moins 48 heures observées après la fin d'entraînement (train_end)"],
    [fa.FaLayerGroup, "Seuil par modèle", "un modèle naturellement moins précis a un seuil plus haut (Smir : 9,2 %)"],
    [fa.FaSyncAlt, "Action", "drift_check déclenche retrain ; les gates décident ensuite"]];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.1;
    card(s, x, 3.5, 3.85, 2.9);
    await iconDot(s, dr[i][0], x + 0.25, 3.75);
    text(s, dr[i][1], { x: x + 0.25, y: 4.55, w: 3.4, h: 0.4, fontSize: 17, bold: true, color: C.text2 });
    text(s, dr[i][2], { x: x + 0.25, y: 5.0, w: 3.4, h: 1.3, fontSize: 14 });
  }

  s = slide("CONTENT", "Le simulateur : rejouer 2017 comme en production",
    "Faute de flux temps réel, on rejoue Tétouan 2017 semaine par semaine à partir du 1er octobre. Les champions ne voient que les données antérieures (train.cutoff). Chaque step fait arriver une semaine ; l'API prévoit alors le demain du rejeu. L'option --heatwave ajoute +6 °C du 16 au 21 octobre et +3 % de charge par °C, soit +18 %.");
  const sim = [["init", "magasin live au 1ᵉʳ oct.\ntrain.cutoff = 1ᵉʳ oct."], ["retrain + bootstrap", "champions entraînés\navant le départ"],
    ["step", "semaine normale\n→ pas de dérive"], ["step --heatwave", "+6 °C, +18 % de charge\n16–21 oct."], ["drift_check", "dérive détectée\n→ retrain + gates"]];
  for (let i = 0; i < 5; i++) {
    const x = 0.6 + i * 2.5;
    s.addShape(pres.shapes.OVAL, { x: x + 0.75, y: 1.55, w: 0.65, h: 0.65, fill: { color: i === 3 ? HEX.accent3 : HEX.accent1 }, line: { color: HEX.lt1 } });
    text(s, String(i + 1), { x: x + 0.75, y: 1.55, w: 0.65, h: 0.65, fontSize: 18, bold: true, color: C.background1, align: "center", valign: "middle" });
    if (i < 4) arrow(s, x + 1.45, 1.88, x + 3.2, 1.88);
    text(s, sim[i][0], { x, y: 2.35, w: 2.2, h: 0.45, fontSize: 15, bold: true, color: C.text2, align: "center" });
    text(s, sim[i][1], { x, y: 2.8, w: 2.2, h: 0.9, fontSize: 13, color: C.accent5, align: "center" });
  }
  card(s, 0.6, 4.1, 12.1, 2.45, C.background2);
  await iconDot(s, fa.FaThermometerHalf, 0.85, 4.35, 0.62, C.accent3);
  text(s, "Honnêteté scientifique : la sensibilité à la chaleur est une hypothèse", { x: 1.7, y: 4.35, w: 10.8, h: 0.45, fontSize: 17, bold: true, color: C.text2 });
  text(s, "Dans les données 2017, la charge de Tétouan ne réagit pas à la température d'un jour à l'autre (pente des anomalies ≈ 0 %/°C). La pente « été vs hiver » (1 à 7 %/°C) mélange chaleur et saison touristique. Le +3 %/°C de climatisation est donc un paramètre de scénario (params.yaml), et les deux diagnostics sont enregistrés.",
    { x: 1.7, y: 4.85, w: 10.8, h: 1.6, fontSize: 14 });

  s = slide("CONTENT", "Résultat : la dérive est détectée là où il faut",
    "Avant la canicule, les trois séries sont largement sous leur seuil. Après, Quads et Boussafou le dépassent ; Smir, dont le seuil est plus haut, non. Le réentraînement promeut Quads et Smir et refuse Boussafou. Une semaine plus tard, Boussafou est revenu sous son seuil ; Quads reste au-dessus à cause de l'effet d'écho des retards J-7.");
  s.addChart(pres.charts.BAR, [
    { name: "Semaine normale", labels: ["Quads", "Smir", "Boussafou"], values: [3.33, 3.72, 3.06] },
    { name: "Après la canicule", labels: ["Quads", "Smir", "Boussafou"], values: [8.15, 7.23, 7.87] },
    { name: "Seuil de dérive", labels: ["Quads", "Smir", "Boussafou"], values: [6.67, 9.18, 6.67] }],
    { x: 0.6, y: 1.45, w: 7.3, h: 5.2, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent6, HEX.accent3, HEX.dk2],
      showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 11, dataLabelFormatCode: "0.0", dataLabelColor: HEX.dk1, dataLabelFontFace: "+mn-lt",
      showLegend: true, legendPos: "t", legendFontSize: 12, legendFontFace: "+mn-lt",
      catAxisLabelColor: HEX.accent5, valAxisLabelColor: HEX.accent5, catAxisLabelFontSize: 12, valAxisLabelFontSize: 11,
      catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", valGridLine: { color: "E3E8E5", size: 0.5 }, catGridLine: { style: "none" },
      showTitle: true, title: "MAPE glissante 7 jours (%) vs seuil", titleFontSize: 14, titleColor: HEX.dk2, titleFontFace: "+mn-lt", valAxisMinVal: 0 });
  table(s, [["Étape", "Quads", "Smir", "Boussafou"],
    [cell("Canicule", HEX.lt2, HEX.dk1, true), cell("DÉRIVE", "F6DCD6", HEX.accent3, true), cell("ok", HEX.lt2), cell("DÉRIVE", "F6DCD6", HEX.accent3, true)],
    [cell("Gates", HEX.lt1, HEX.dk1, true), cell("promu v5", HEX.lt1, HEX.accent1, true), cell("promu v5", HEX.lt1, HEX.accent1, true), cell("refusé", HEX.lt1, HEX.accent3, true)],
    [cell("Semaine +1", HEX.lt2, HEX.dk1, true), cell("7,6 > 6,3", "F6DCD6"), cell("ok", HEX.lt2), cell("ok", HEX.lt2)]],
    { x: 8.2, y: 1.6, w: 4.5, colW: [1.35, 1.05, 1.05, 1.05], fontSize: 13 });
  card(s, 8.2, 4.1, 4.5, 2.55, C.background2);
  text(s, "Effet d'écho", { x: 8.4, y: 4.25, w: 4.1, h: 0.4, fontSize: 16, bold: true, color: C.text2 });
  text(s, "La semaine après la canicule, les retards J-7 de Quads pointent sur les jours chauds : le modèle « se souvient » du choc pendant une semaine.",
    { x: 8.4, y: 4.7, w: 4.1, h: 1.85, fontSize: 14 });

  // ================= Section: clients =================
  sect("Les clients de l'API", "Application Flutter (Android et web), alerte Node-RED",
    "Cinquième partie : ce que voit l'utilisateur final. On va le montrer en direct.");

  s = slide("CONTENT", "Application Flutter : un code, Android et web",
    "Le même code Dart produit l'APK Android et la version web servie sur le port 8081. L'utilisateur choisit une série, laisse la date vide pour J+1, et voit la courbe, le pic, la version du modèle et le pod qui a répondu. L'alerte de pic s'allume si le pic dépasse la moyenne du jour de plus du seuil réglé.");
  const andr = fs.existsSync(CAP + "/android/forecast.png") ? CAP + "/android/forecast.png" : CAP + "/android/home.png";
  const web = fs.existsSync(CAP + "/web/webapp_forecast.png") ? CAP + "/web/webapp_forecast.png" : CAP + "/web/webapp_home.png";
  img(s, andr, 0.6, 1.45, 2.4, 5.2, "Application Android GridCast");
  img(s, web, 3.3, 1.45, 6.0, 3.75, "Application web GridCast");
  card(s, 9.6, 1.45, 3.1, 5.2);
  text(s, "Fonctions", { x: 9.8, y: 1.6, w: 2.8, h: 0.4, fontSize: 17, bold: true, color: C.text2 });
  bullets(s, ["7 séries, date vide = J+1", "Courbe 24 h, pic en rouge", "Version du modèle et pod", "Alerte de pic réglable",
    "Dates valides lues sur l'API, calendrier limité", "5 tests (client simulé)"], { x: 9.8, y: 2.1, w: 2.8, h: 4.4, fontSize: 14 });
  text(s, "Android : APK, émulateur (10.0.2.2 = le PC)\nWeb : http://localhost:8081", { x: 3.3, y: 5.45, w: 6.0, h: 1.0, fontSize: 14, color: C.accent5 });

  s = slide("CONTENT", "Node-RED : l'alerte de pic pour l'exploitant",
    "Node-RED est l'outil d'intégration des exploitants. Toutes les heures, le flow appelle /forecast, calcule l'écart du pic à la moyenne du jour, et lève une alerte si l'écart dépasse le seuil. La clé et le seuil viennent de variables d'environnement : rien de secret dans flows.json.");
  img(s, CAP + "/web/nodered_editor.png", 0.6, 1.45, 6.4, 4.0, "Flow Node-RED d'alerte de pic");
  img(s, CAP + "/web/nodered_dashboard.png", 7.3, 1.45, 5.4, 3.375, "Tableau de bord Node-RED");
  text(s, "inject (1 h) → change (URL + clé) → http request /forecast → function (pic) → switch (pic > seuil ?) → alerte + notification + tableau de bord",
    { x: 0.6, y: 5.65, w: 12.1, h: 0.8, fontSize: 14, color: C.text2 });

  // ================= Section: conclusion =================
  sect("Démonstration et bilan", "La démo en 8 étapes, qualité, limites",
    "Dernière partie : la démonstration en direct puis le bilan.");

  s = slide("CONTENT", "La démonstration en 8 étapes (≈ 15 min à l'écran)",
    "Suivez le guide 10 et lancez python scripts/demo.py N pour chaque étape. Préparez la veille : make up, sim-init, retrain, sim-bootstrap, sim-step, k8s-all. Temps mesurés lors des répétitions du 13/12 : environ 10 minutes à l'écran hors réentraînement. Le réentraînement de l'étape 5 dure 17 à 38 minutes : lancez-le, puis enchaînez sur Kubernetes et Node-RED pendant qu'il tourne, et revenez aux gates à la fin.");
  const demo = [["1", "dvc status", "pipeline reproductible, DAG", "1"], ["2", "Prefect + MLflow", "flow en direct, runs, registre", "3"],
    ["3", "/forecast", "Swagger puis Flutter", "2"], ["4", "Canicule", "simulateur → dérive détectée", "2"],
    ["5", "Réentraînement", "tourne en fond ; gates : promu / refusé", "≈ 20"], ["6", "Rolling update", "0 erreur sous charge", "4"],
    ["7", "Image cassée", "bloquée, puis rollback", "2"], ["8", "Node-RED", "alerte de pic", "1"]];
  for (let i = 0; i < 8; i++) {
    const col = i % 4, row = Math.floor(i / 4);
    const x = 0.6 + col * 3.08, y = 1.55 + row * 2.6;
    card(s, x, y, 2.85, 2.3);
    s.addShape(pres.shapes.OVAL, { x: x + 0.2, y: y + 0.2, w: 0.6, h: 0.6, fill: { color: HEX.accent1 }, line: { color: HEX.accent1 } });
    text(s, demo[i][0], { x: x + 0.2, y: y + 0.2, w: 0.6, h: 0.6, fontSize: 18, bold: true, color: C.background1, align: "center", valign: "middle" });
    text(s, demo[i][3] + " min", { x: x + 1.3, y: y + 0.3, w: 1.4, h: 0.4, fontSize: 14, color: C.accent2, bold: true, align: "right" });
    text(s, demo[i][1], { x: x + 0.2, y: y + 0.95, w: 2.5, h: 0.45, fontSize: 17, bold: true, color: C.text2 });
    text(s, demo[i][2], { x: x + 0.2, y: y + 1.45, w: 2.5, h: 0.7, fontSize: 14 });
  }

  s = slide("CONTENT", "Qualité : tests et preuves",
    "La qualité est vérifiée à trois niveaux : tests unitaires et d'intégration (49 pytest), tests Flutter (5), et mesures de bout en bout (tests de charge pendant les déploiements, rejeu de production). Six vrais bugs ont été trouvés par ces mesures et les répétitions : le keep-alive pendant le rolling update, le refit FLAML avec une variable constante, puis lors des répétitions de la démo : port déjà pris, rollback non idempotent, connexion MLflow coupée pendant un long entraînement, et JVM H2O à court de mémoire. Les deux premiers sont détaillés ici.");
  bigStat(s, 0.6, 1.6, 3.0, "49", "tests pytest : données, sans fuite, modèles, gates, dérive, API, simulateur");
  bigStat(s, 3.9, 1.6, 2.6, "5", "tests Flutter : clé, dates, erreurs, alerte de pic", C.accent4);
  bigStat(s, 6.8, 1.6, 2.8, "7 598", "requêtes de test de charge, 0 erreur", C.accent2);
  bigStat(s, 9.9, 1.6, 2.8, "6", "bugs réels trouvés par la mesure et les répétitions", C.accent3);
  card(s, 0.6, 4.2, 5.9, 2.4, C.background2);
  text(s, "Keep-alive pendant le rolling update", { x: 0.85, y: 4.35, w: 5.4, h: 0.4, fontSize: 16, bold: true, color: C.text2 });
  text(s, "1 erreur sur 5 269 → drainage « Connection: close » dans le preStop → 0 erreur.", { x: 0.85, y: 4.8, w: 5.4, h: 1.6, fontSize: 14 });
  card(s, 6.8, 4.2, 5.9, 2.4, C.background2);
  text(s, "FLAML et variable constante", { x: 7.05, y: 4.35, w: 5.4, h: 0.4, fontSize: 16, bold: true, color: C.text2 });
  text(s, "is_ramadan constant avant le premier Ramadan d'une fenêtre : le modèle refusait la colonne. Correctif + test ; seule Marrakech change (8,83 → 8,75 %).",
    { x: 7.05, y: 4.8, w: 5.4, h: 1.6, fontSize: 14 });

  s = slide("CONTENT", "Passer en production au Maroc",
    "La réponse à la question : est-ce déployable ? Oui. Tout ce qui fait tourner la boucle existe déjà et a été mesuré. Pour une mise en service chez un gestionnaire de réseau, il faut brancher la vraie source de mesures à la place du simulateur, et industrialiser l'hébergement et la sécurité. Le modèle, l'API, les applications et l'orchestration ne changent pas.");
  card(s, 0.6, 1.5, 5.9, 3.9);
  await iconDot(s, fa.FaCheck, 0.85, 1.75);
  text(s, "Déjà en place et mesuré", { x: 1.7, y: 1.8, w: 4.6, h: 0.5, fontSize: 18, bold: true, color: C.text2 });
  bullets(s, ["Prévision J+1 avec la vraie prévision météo",
    "Réentraînement planifié, contrôle de dérive quotidien",
    "Promotion seulement si meilleur (gates)",
    "Déploiement sans coupure, rollback",
    "API sécurisée, applications Android / web, alerte"], { x: 0.85, y: 2.5, w: 5.4, h: 2.8, fontSize: 14 });
  card(s, 6.8, 1.5, 5.9, 3.9);
  await iconDot(s, fa.FaPlug, 7.05, 1.75, 0.62, C.accent2, HEX.dk1);
  text(s, "À brancher pour la mise en service", { x: 7.9, y: 1.8, w: 4.6, h: 0.5, fontSize: 18, bold: true, color: C.text2 });
  bullets(s, ["Connecteur vers les compteurs / SCADA, à la place du simulateur",
    "Cluster Kubernetes sur site ou cloud souverain",
    "TLS et authentification de l'entreprise",
    "Tableaux Prometheus / Grafana sur /metrics",
    "Prévision publiée vers le système de dispatching"], { x: 7.05, y: 2.5, w: 5.4, h: 2.8, fontSize: 14 });
  card(s, 0.6, 5.7, 12.1, 0.9, C.text2);
  text(s, "Remplacer le simulateur par un connecteur de données : le reste de la solution ne change pas.",
    { x: 0.85, y: 5.7, w: 11.6, h: 0.9, fontSize: 17, bold: true, color: C.background1, valign: "middle" });

  s = slide("CONTENT", "Limites et perspectives",
    "Soyez honnête sur les limites : données anciennes sans flux temps réel, un seul PC, sensibilité à la chaleur supposée. Puis montrez que vous savez comment aller plus loin : prévision probabiliste, GitOps, monitoring Prometheus/Grafana, dérive des entrées.");
  card(s, 0.6, 1.5, 5.9, 3.9);
  await iconDot(s, fa.FaExclamationTriangle, 0.85, 1.75, 0.62, C.accent3);
  text(s, "Limites", { x: 1.7, y: 1.8, w: 4.5, h: 0.5, fontSize: 20, bold: true, color: C.text2 });
  bullets(s, ["Données anciennes (2017, 2022-2024), pas de flux temps réel : compensé par le simulateur",
    "Un seul PC : kind au lieu d'un vrai cluster, MLflow sur SQLite, pas de TLS",
    "Sensibilité à la chaleur supposée (+3 %/°C), non mesurable sur 2017",
    "H2O absent du worker conteneurisé (RAM)"], { x: 0.85, y: 2.5, w: 5.4, h: 2.8, fontSize: 14 });
  card(s, 6.8, 1.5, 5.9, 3.9);
  await iconDot(s, fa.FaRocket, 7.05, 1.75);
  text(s, "Perspectives", { x: 7.9, y: 1.8, w: 4.5, h: 0.5, fontSize: 20, bold: true, color: C.text2 });
  bullets(s, ["Prévision probabiliste (intervalles) pour le gestionnaire de réseau",
    "Dérive des entrées (météo hors norme) avant de connaître l'erreur",
    "GitOps (Argo CD) et tableaux Prometheus / Grafana sur /metrics",
    "Alerte poussée (webhook, file de messages) au lieu du polling horaire"], { x: 7.05, y: 2.5, w: 5.4, h: 2.8, fontSize: 14 });
  card(s, 0.6, 5.7, 12.1, 0.9, C.text2);
  text(s, "Ce qui compte : chaque étape, de la donnée à l'alerte, est automatisée, tracée et mesurée.",
    { x: 0.85, y: 5.7, w: 11.6, h: 0.9, fontSize: 17, bold: true, color: C.background1, valign: "middle" });

  // ================= Closing =================
  s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: section });
  s.addText("Merci", { placeholder: "title" });
  s.addText([{ text: "Une chaîne MLOps complète, reproductible et mesurée, sur un seul portable", options: { breakLine: true, bold: true } },
    { text: "Questions et démonstration en direct", options: { fontSize: 16 } }], { placeholder: "body" });
  s.addNotes("Concluez en une phrase : de la donnée à l'alerte métier, chaque étape est automatisée, tracée et mesurée. Puis ouvrez aux questions ; les réponses aux questions probables sont dans docs/explication_projet.md, section 17.");
  s.addImage({ data: await icon(fa.FaBolt, HEX.accent2), x: 0.8, y: 1.0, w: 0.9, h: 0.9 });

  fs.mkdirSync(path.dirname(OUT), { recursive: true });
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("written", OUT);
})().catch(e => { console.error(e); process.exit(1); });
