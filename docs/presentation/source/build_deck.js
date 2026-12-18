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
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.25, w: 12.1, h: 0.75, fontSize: 32, bold: true,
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
// one-line explanation under the title
function lead(s, t, w = 12.1) { text(s, t, { x: 0.6, y: 0.95, w, h: 0.55, fontSize: 14, color: C.accent5, valign: "middle" }); }
// move everything added afterwards down by dy (room for the lead line)
function shift(s, dy) {
  for (const m of ["addText", "addShape", "addImage", "addChart", "addTable"]) {
    const f = s[m].bind(s);
    s[m] = (...a) => { const o = a[a.length - 1]; if (o && typeof o.y === "number" && !o.placeholder) o.y += dy; return f(...a); };
  }
  s._dy = dy;
  return s;
}
// absolute slide coordinates on a shifted slide
const A = (s, y) => y - (s._dy || 0);
// numbered marker centred on (cx, cy), absolute coordinates
function mark(s, n, cx, cy, d = 0.3) {
  s.addShape(pres.shapes.OVAL, { x: cx - d / 2, y: A(s, cy - d / 2), w: d, h: d, fill: { color: HEX.accent2 }, line: { color: HEX.lt1, width: 1.5 } });
  s.addText(String(n), { isTextBox: true, x: cx - d / 2, y: A(s, cy - d / 2), w: d, h: d, fontSize: 12, bold: true, color: HEX.dk1, align: "center", valign: "middle", margin: 0 });
}
// legend: numbered items, absolute coordinates; items = [[n, text], ...] at ys
function legend(s, x, w, items, ys, h, fs = 13) {
  items.forEach(([n, t], i) => {
    const y = ys[i];
    s.addShape(pres.shapes.OVAL, { x, y: A(s, y + 0.02), w: 0.28, h: 0.28, fill: { color: HEX.accent2 }, line: { color: HEX.accent2 } });
    s.addText(String(n), { isTextBox: true, x, y: A(s, y + 0.02), w: 0.28, h: 0.28, fontSize: 11, bold: true, color: HEX.dk1, align: "center", valign: "middle", margin: 0 });
    text(s, t, { x: x + 0.4, y: A(s, y), w: w - 0.4, h, fontSize: fs, color: C.text1 });
  });
}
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
  s.addText([{ text: "Prévoir la consommation électrique de demain, heure par heure", options: { breakLine: true, bold: true } },
    { text: "Une chaîne MLOps complète : de la donnée à l'alerte", options: { fontSize: 18 } }],
    { placeholder: "body" });
  text(s, "Une plateforme qui prévoit, s'entraîne, se valide, se déploie et se surveille toute seule.", { x: 0.8, y: 5.4, w: 11.7, h: 0.5, fontSize: 17, italic: true, color: C.background2 });
  text(s, "EMSI — 5ᵉ année IA & Data Science · Projet MLOps · Décembre 2026", { x: 0.8, y: 6.5, w: 11, h: 0.4, fontSize: 14, color: C.background2 });
  s.addImage({ data: await icon(fa.FaBolt, HEX.accent2), x: 0.8, y: 1.0, w: 0.9, h: 0.9 });

  // ================= 2. Problem =================
  s = slide("CONTENT", "Le problème : prévoir demain, heure par heure",
    "L'opérateur réseau doit équilibrer production et consommation à chaque instant. La veille, il planifie la production du lendemain : il lui faut 24 valeurs horaires. Trop prévoir = gaspillage, sous-prévoir = délestage ou achats d'urgence. Notre sujet n'est pas seulement le modèle mais toute la chaîne MLOps autour : un modèle reproductible, remplacé sans coupure et seulement s'il est meilleur, surveillé quand le monde change. Contrainte : tout tourne sur un seul portable i5, 16 Go, sans GPU ni cloud.");
  lead(s, "Le gestionnaire du réseau doit produire, à chaque heure, exactement ce qui sera consommé. La veille, il lui faut donc 24 valeurs : trop prévoir gaspille, trop peu provoque des coupures.");
  bigStat(s, 0.9, 1.9, 3.6, "24", "valeurs horaires à prévoir, la veille (J+1)", C.accent1, 72);
  bigStat(s, 4.9, 1.9, 3.6, "7", "séries marocaines : Tétouan, Laâyoune, Boujdour, Foum El Oued, Marrakech", C.accent4, 72);
  bigStat(s, 8.9, 1.9, 3.8, "1", "seul portable : i5, 16 Go, sans GPU ni cloud", C.accent2, 72);
  card(s, 0.6, 4.6, 12.1, 1.7, C.background2);
  await iconDot(s, fa.FaBalanceScale, 0.95, 5.05, 0.8, C.accent3);
  text(s, [{ text: "Trop prévoir = gaspillage.  Sous-prévoir = délestage.", options: { bold: true, breakLine: true } },
    { text: "Le défi n'est pas un modèle, c'est le garder bon en production.", options: { color: C.accent5 } }],
    { x: 2.1, y: 4.8, w: 10.3, h: 1.3, fontSize: 20, color: C.text2, valign: "middle" });

  // ================= 3. MLOps loop =================
  s = slide("CONTENT", "Le MLOps : une boucle, pas un modèle",
    "Idée centrale du projet : un modèle seul vieillit. Le MLOps, c'est la boucle complète qui le garde utile : données versionnées, entraînement tracé, validation automatique, déploiement sans coupure, service aux utilisateurs, surveillance, et retour à l'entraînement quand le monde change. Chaque étape correspond à un outil du projet ; la suite de la présentation suit cette boucle.");
  lead(s, "Un modèle se dégrade avec le temps. Le MLOps l'entoure d'une boucle automatisée : CI (tests et contrôles automatiques), CD (déploiement sans coupure) et CT (réentraînement continu quand les données changent).");
  {
    const cx = 6.67, cy = 4.1, rx = 3.9, ry = 1.95, bw = 2.4, bh = 0.9;
    const steps6 = [["1 · Données", "DVC"], ["2 · Entraînement", "MLflow"], ["3 · Validation", "quality gates"],
      ["4 · Déploiement", "Docker, Kubernetes"], ["5 · Service", "API, app, Node-RED"], ["6 · Surveillance", "dérive, Prefect"]];
    const pos = [-90, -30, 30, 90, 150, 210].map(a => [cx + rx * Math.cos(a * Math.PI / 180), cy + ry * Math.sin(a * Math.PI / 180)]);
    for (let i = 0; i < 6; i++) {
      const [a1, b1] = pos[i], [a2, b2] = pos[(i + 1) % 6];
      const vertical = Math.abs(a1 - a2) < 0.1, t0 = vertical ? 0.27 : 0.36, t1 = vertical ? 0.73 : 0.64;
      arrow(s, a1 + (a2 - a1) * t0, b1 + (b2 - b1) * t0, a1 + (a2 - a1) * t1, b1 + (b2 - b1) * t1, i === 5 ? HEX.accent3 : HEX.accent5);
    }
    for (let i = 0; i < 6; i++) box(s, pos[i][0] - bw / 2, pos[i][1] - bh / 2, bw, bh, steps6[i][0], steps6[i][1], i === 5 ? C.accent3 : (i % 2 ? C.text2 : C.accent1));
    for (const [i, tag] of [[2, "CI"], [3, "CD"], [5, "CT"]]) {
      const px = pos[i][0] + bw / 2 - 0.4, py = pos[i][1] - bh / 2 - 0.2;
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: px, y: py, w: 0.62, h: 0.36, rectRadius: 0.08, fill: { color: HEX.accent2 }, line: { color: HEX.lt1, width: 1.5 } });
      text(s, tag, { x: px, y: py, w: 0.62, h: 0.36, fontSize: 14, bold: true, color: C.text1, align: "center", valign: "middle" });
    }
    await iconDot(s, fa.FaSyncAlt, cx - 0.4, cy - 0.6, 0.8, C.accent2, HEX.dk1);
    text(s, "boucle fermée", { x: cx - 1.2, y: cy + 0.3, w: 2.4, h: 0.4, fontSize: 16, bold: true, color: C.text2, align: "center" });
  }

  // ================= 4. Architecture =================
  s = slide("CONTENT", "Architecture d'ensemble",
    "Parcourez le schéma de gauche à droite : les données sont versionnées par DVC, l'entraînement est suivi dans MLflow, le registre et les gates décident du champion, l'API le sert en Docker puis Kubernetes. En bas, la boucle de surveillance : le simulateur fait arriver les données, drift_check détecte la dérive et relance retrain via Prefect. Les clients Flutter et Node-RED consomment l'API. Docker Compose lance toute la pile en une commande (make up) : MLflow :5000, API :8000, Prefect :4200, web :8081.");
  lead(s, "En haut, la donnée devient un modèle validé, puis servi par l'API aux applications. En bas, un simulateur fait arriver de nouvelles données, la dérive est mesurée et Prefect relance l'entraînement."); shift(s, 0.25);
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
  text(s, "Prefect orchestre la boucle du bas : contrôle de dérive chaque jour, réentraînement chaque semaine ou sur dérive.",
    { x: 0.6, y: 6.05, w: 12.1, h: 0.6, fontSize: 14, color: C.accent5, italic: true });

  // ================= 5. Data =================
  section = "Données";
  pres.addSection({ title: section });
  s = slide("CONTENT", "Sept séries, trois sources, une météo commune",
    "Trois jeux publics ou fournis, de périodes et d'unités différentes (kW pour Tétouan, ampères pour le Sud) : c'est une raison de choisir la MAPE, en %, comme métrique principale. La météo horaire (température, humidité, vent) vient d'Open-Meteo pour chaque ville : API archive pour l'historique, API forecast pour demain. Le nettoyage remet tout au pas horaire et documente les défauts (reports/data_quality.json).");
  lead(s, "Trois sources, sur des années et des unités différentes (kilowatts, ampères) : l'erreur est donc mesurée en pourcentage, la MAPE. La météo horaire de chaque ville complète la consommation.");
  const src = [[fa.FaCity, "Tétouan", "2017 · kW", "Quads, Smir, Boussafou", C.accent1],
    [fa.FaSun, "Sud saharien", "2022–2024 · A", "Laâyoune, Boujdour, Foum El Oued", C.accent2],
    [fa.FaMapMarkerAlt, "Marrakech", "2023", "grande ville, climat chaud", C.accent3]];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.1;
    card(s, x, 1.6, 3.85, 3.2);
    await iconDot(s, src[i][0], x + 1.5, 1.85, 0.85, src[i][4], i === 1 ? HEX.dk1 : HEX.lt1);
    text(s, src[i][1], { x: x + 0.2, y: 2.85, w: 3.45, h: 0.5, fontSize: 22, bold: true, color: C.text2, align: "center" });
    text(s, src[i][2], { x: x + 0.2, y: 3.4, w: 3.45, h: 0.4, fontSize: 16, color: C.accent1, bold: true, align: "center" });
    text(s, src[i][3], { x: x + 0.2, y: 3.85, w: 3.45, h: 0.8, fontSize: 15, color: C.accent5, align: "center" });
  }
  card(s, 0.6, 5.2, 12.1, 1.2, C.background2);
  await iconDot(s, fa.FaCloudSun, 0.9, 5.45, 0.7, C.accent4);
  text(s, "+ la météo heure par heure de chaque ville (Open-Meteo) : température, humidité, vent",
    { x: 1.9, y: 5.2, w: 10.6, h: 1.2, fontSize: 18, color: C.text2, valign: "middle" });

  // ================= 6. No leakage =================
  s = slide("CONTENT", "Aucune triche : on n'utilise que ce qu'on sait la veille",
    "Point clé du jury : la fuite de données. On prévoit J+1 la veille, donc la charge de J+1 est inconnue : tous les retards font au moins 24 h (charge de la veille et de la semaine passée à la même heure, moyenne glissante décalée). Variables : retards, calendrier (heure, jour, week-end, fériés, Ramadan) et météo de J+1, qui est une prévision disponible la veille. À l'inférence, la charge du jour prévu est effacée avant le calcul, et un test le vérifie.");
  lead(s, "On prévoit demain dès la veille : la consommation de demain est donc inconnue. Le modèle n'utilise que la veille, la semaine passée et la prévision météo ; sinon son score serait faussement bon.");
  const tl = [["J-7", C.accent4, "même heure, semaine passée"], ["J-1", C.accent4, "même heure, la veille"],
    ["J", C.accent1, "aujourd'hui : connu"], ["J+1", C.accent3, "à prévoir : inconnu"]];
  for (let i = 0; i < 4; i++) {
    const x = 0.9 + i * 3.0;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.9, w: 2.5, h: 1.3, rectRadius: 0.08, fill: { color: tl[i][1] }, line: { color: tl[i][1] } });
    text(s, tl[i][0], { x, y: 1.9, w: 2.5, h: 1.3, fontSize: 36, bold: true, color: C.background1, align: "center", valign: "middle", fontFace: THEME.headFontFace });
    text(s, tl[i][2], { x, y: 3.35, w: 2.5, h: 0.5, fontSize: 15, color: C.accent5, align: "center" });
    if (i < 3) arrow(s, x + 2.55, 2.55, x + 2.95, 2.55);
  }
  card(s, 0.6, 4.5, 12.1, 1.8, C.background2);
  await iconDot(s, fa.FaLock, 0.95, 4.95, 0.9, C.accent3);
  text(s, [{ text: "Tous les retards font au moins 24 h.", options: { bold: true, breakLine: true } },
    { text: "La météo de demain est une prévision, disponible la veille. Un test le vérifie.", options: { color: C.accent5 } }],
    { x: 2.2, y: 4.6, w: 10.2, h: 1.6, fontSize: 19, color: C.text2, valign: "middle" });

  // ================= 7. DVC =================
  s = slide("CONTENT", "DVC : tout refaire à l'identique",
    "dvc.yaml décrit six étapes avec leurs entrées (code, données, paramètres) et sorties. dvc repro ne recalcule que ce qui a changé ; dvc.lock garde l'empreinte de tout. Git versionne le code et les empreintes ; le contenu des fichiers lourds est dans le remote DVC. Avec git checkout + dvc pull + dvc repro, n'importe qui retrouve exactement le même modèle.");
  lead(s, "DVC décrit le pipeline en six étapes, avec leurs entrées et leurs sorties. Il ne relance que ce qui a changé, et trois commandes suffisent pour retrouver exactement le même modèle.");
  const steps = ["clean", "weather", "prepare", "features", "train", "evaluate"];
  const sub = ["charge nettoyée", "météo", "charge + météo", "retards, calendrier", "backtest + MLflow", "métriques"];
  for (let i = 0; i < 6; i++) {
    const x = 0.6 + i * 2.08;
    box(s, x, 1.9, 1.75, 1.2, steps[i], sub[i], i >= 4 ? C.text2 : C.accent1);
    if (i < 5) arrow(s, x + 1.75, 2.5, x + 2.08, 2.5);
  }
  card(s, 1.6, 3.9, 10.1, 1.35, C.text2);
  text(s, "git checkout  +  dvc pull  +  dvc repro   →   le même modèle",
    { x: 1.6, y: 3.9, w: 10.1, h: 1.35, fontSize: 24, bold: true, color: C.background1, align: "center", valign: "middle", fontFace: THEME.headFontFace });
  text(s, "Un paramètre change dans params.yaml : seules les étapes qui en dépendent sont relancées.",
    { x: 0.6, y: 5.65, w: 12.1, h: 0.5, fontSize: 16, color: C.accent5, align: "center", italic: true });

  // ================= 8. Orange workflow =================
  s = slide("CONTENT", "Orange : explorer les données avant de coder",
    "Avant d'écrire le pipeline, on explore les données avec Orange, sans code. Le workflow charge le fichier préparé, filtre une série, puis enchaîne statistiques, distributions, nuages de points, profil horaire, corrélations et comparaison de modèles. Orange sert à comprendre et à prototyper vite ; le pipeline Python, lui, est versionné, tracé et déployable : c'est lui qui part en production.");
  lead(s, "Orange permet d'explorer les données sans code. L'image montre le workflow : le fichier est chargé, une série est filtrée, puis envoyée vers les statistiques, les graphiques et la comparaison de modèles."); shift(s, 0.25);
  imgOr(s, CAP + "/02_orange/01_workflow.png", 0.6, 1.4, 4.95, 4.9, "Workflow Orange d'exploration");
  const orangeSteps = [[fa.FaTable, "Statistiques", "ordres de grandeur, 0 valeur manquante"],
    [fa.FaChartBar, "Distributions", "effet week-end et Ramadan"],
    [fa.FaBraille, "Nuages de points", "charge vs température, vs veille"],
    [fa.FaFlask, "Test and Score", "premiers modèles comparés"]];
  for (let i = 0; i < 4; i++) {
    const y = 1.5 + i * 1.2;
    await iconDot(s, orangeSteps[i][0], 6.5, y + 0.1, 0.7, i === 3 ? C.accent2 : C.accent1, i === 3 ? HEX.dk1 : HEX.lt1);
    text(s, orangeSteps[i][1], { x: 7.45, y: y + 0.05, w: 5.2, h: 0.45, fontSize: 19, bold: true, color: C.text2 });
    text(s, orangeSteps[i][2], { x: 7.45, y: y + 0.5, w: 5.2, h: 0.45, fontSize: 15, color: C.accent5 });
  }
  text(s, "Orange pour comprendre · Python + DVC + MLflow pour produire", { x: 6.5, y: 6.2, w: 6.2, h: 0.4, fontSize: 15, italic: true, color: C.accent1 });

  // ================= 9. What data taught =================
  s = slide("CONTENT", "Ce que les données nous ont appris",
    "Quatre constats d'Orange qui ont guidé la modélisation. La charge d'hier à la même heure prédit très bien celle d'aujourd'hui : d'où le retard de 24 h. La relation avec la température n'est pas linéaire : d'où des modèles non linéaires. Le profil horaire a un creux la nuit et un pic le soir. Les retards sont corrélés entre eux : d'où la régularisation Ridge.");
  lead(s, "Quatre graphiques d'Orange, et le choix qu'ils ont guidé. En haut : la consommation d'hier face à celle d'aujourd'hui, puis face à la température ; en bas : le profil d'une journée et les corrélations."); shift(s, 0.25);
  const learn = [["06_scatter_lag24.png", "Hier prédit aujourd'hui", "→ retard de 24 h"],
    ["05_scatter_temperature.png", "Température : effet non linéaire", "→ modèles non linéaires"],
    ["07_profil_horaire.png", "Creux la nuit, pic le soir", "→ variable « heure »"],
    ["08_correlations.png", "Retards corrélés entre eux", "→ régularisation Ridge"]];
  for (let i = 0; i < 4; i++) {
    const x = 0.6 + (i % 2) * 6.15, y = 1.4 + Math.floor(i / 2) * 2.7;
    imgOr(s, CAP + "/02_orange/" + learn[i][0], x, y, 3.75, 2.05, learn[i][1]);
    text(s, learn[i][1], { x: x + 3.95, y: y + 0.3, w: 2.0, h: 0.9, fontSize: 16, bold: true, color: C.text2 });
    text(s, learn[i][2], { x: x + 3.95, y: y + 1.2, w: 2.0, h: 0.7, fontSize: 15, color: C.accent1 });
  }

  // ================= 10. Orange test & score =================
  s = slide("CONTENT", "Premier verdict d'Orange : le modèle simple gagne",
    "Dans Orange, on compare régression linéaire, Random Forest et kNN sur Tétouan Quads, avec un découpage temporel : entraînement de janvier à septembre, test d'octobre à décembre. Résultat : régression linéaire 3,16 %, Random Forest 3,41 %, kNN 3,59 % de MAPE ; le modèle linéaire gagne parce que les retards portent l'essentiel de l'information. Jamais de validation croisée aléatoire : elle mélangerait passé et futur. Le pipeline confirme ces ordres de grandeur (meilleur Quads : 3,50 %) et va plus loin avec le backtest glissant et l'AutoML.");
  lead(s, "Le tableau Test and Score d'Orange compare trois modèles sur Tétouan Quads, testés sur la fin de l'année. La colonne MAPE donne l'erreur en % : la régression linéaire est la plus précise."); shift(s, 0.25);
  imgOr(s, CAP + "/02_orange/10_test_and_score_zoom.png", 0.6, 1.5, 7.6, 3.68, "Orange Test and Score : MAPE par modèle sur le jeu de test");
  text(s, "Apprentissage janvier → septembre, test octobre → décembre : jamais de mélange passé / futur.",
    { x: 0.6, y: 5.4, w: 7.6, h: 0.8, fontSize: 15, italic: true, color: C.accent1 });
  const ots = [["3,16 %", "Régression linéaire", C.accent1], ["3,41 %", "Random Forest", C.accent5], ["3,59 %", "kNN", C.accent5]];
  for (let i = 0; i < 3; i++) bigStat(s, 8.9, 1.45 + i * 1.65, 3.8, ots[i][0], ots[i][1], ots[i][2], i ? 36 : 48);

  // ================= 11. Backtest =================
  section = "Modèles";
  pres.addSection({ title: section });
  s = slide("CONTENT", "Comment on teste un modèle : le backtest glissant",
    "Quatre candidats par série : la référence naïve J-7 (demain = la semaine dernière à la même heure), Ridge (linéaire régularisé), FLAML (AutoML léger : LightGBM, XGBoost, Random Forest en 30 s) et H2O AutoML (étalon, non servi car il exige une machine Java de 2 à 3 Go par pod). Le backtest walk-forward est la seule évaluation honnête d'une série temporelle : on entraîne sur le passé et on teste sur le mois suivant, six fois. La note est la MAPE, erreur moyenne en %, lisible par le métier ; on suit aussi RMSE, l'erreur sur le pic et le gain sur la référence.");
  lead(s, "Quatre modèles candidats sont testés de la même façon. Chaque ligne du schéma est un tour : on entraîne sur le passé (vert), puis on teste sur le mois suivant (jaune), six fois de suite."); shift(s, 0.25);
  const models = [["Référence J-7", C.accent5], ["Ridge", C.accent4], ["FLAML", C.accent1], ["H2O AutoML", C.text2]];
  for (let i = 0; i < 4; i++) box(s, 0.6 + i * 3.08, 1.45, 2.85, 0.75, models[i][0], null, models[i][1]);
  for (let k = 0; k < 6; k++) {
    const y = 2.6 + k * 0.48;
    s.addShape(pres.shapes.RECTANGLE, { x: 1.6, y, w: 3.0 + k * 1.1, h: 0.36, fill: { color: HEX.accent1 }, line: { color: HEX.accent1 } });
    s.addShape(pres.shapes.RECTANGLE, { x: 4.6 + k * 1.1, y, w: 1.1, h: 0.36, fill: { color: HEX.accent2 }, line: { color: HEX.accent2 } });
    text(s, "tour " + (k + 1), { x: 0.6, y, w: 0.95, h: 0.36, fontSize: 13, color: C.accent5, valign: "middle" });
  }
  s.addShape(pres.shapes.RECTANGLE, { x: 1.6, y: 5.6, w: 0.35, h: 0.28, fill: { color: HEX.accent1 }, line: { color: HEX.accent1 } });
  text(s, "entraînement sur le passé", { x: 2.05, y: 5.57, w: 3, h: 0.35, fontSize: 14, color: C.accent5 });
  s.addShape(pres.shapes.RECTANGLE, { x: 5.2, y: 5.6, w: 0.35, h: 0.28, fill: { color: HEX.accent2 }, line: { color: HEX.accent2 } });
  text(s, "test sur le mois suivant", { x: 5.65, y: 5.57, w: 3, h: 0.35, fontSize: 14, color: C.accent5 });
  text(s, "Note : MAPE = erreur moyenne en %", { x: 0.6, y: 6.15, w: 12.1, h: 0.45, fontSize: 17, bold: true, color: C.text2 });

  // ================= 12. Results =================
  s = slide("CONTENT", "Tous les modèles battent la référence naïve",
    "Lecture du graphique : en vert clair la référence J-7, en vert foncé le meilleur modèle. Gains de 20 à 46 %. Foum El Oued reste la plus difficile (petit réseau, charge irrégulière). Meilleur modèle : H2O pour Quads, Smir, Laâyoune et Boujdour ; Ridge pour Boussafou et Foum El Oued ; FLAML pour Marrakech. L'API sert le meilleur modèle hors H2O. Un modèle simple bien nourri en variables peut battre l'AutoML.");
  lead(s, "Le graphique montre l'erreur de chaque série : en vert clair la référence naïve (demain = la semaine dernière), en vert foncé le meilleur modèle. Plus la barre est basse, meilleure est la prévision."); shift(s, 0.25);
  const series = ["Tétouan Quads", "Tétouan Smir", "Tétouan Boussafou", "Laâyoune", "Boujdour", "Foum El Oued", "Marrakech"];
  s.addChart(pres.charts.BAR, [
    { name: "Référence naïve J-7", labels: series, values: [4.51, 6.43, 9.84, 6.33, 11.02, 25.80, 11.92] },
    { name: "Meilleur modèle", labels: series, values: [3.50, 5.13, 5.32, 4.28, 7.20, 14.94, 8.75] }],
    { x: 0.6, y: 1.4, w: 8.8, h: 4.95, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent6, HEX.accent1],
      showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 11, dataLabelFormatCode: "0.0", dataLabelColor: HEX.dk1,
      dataLabelFontFace: "+mn-lt", showLegend: true, legendPos: "t", legendFontSize: 12, legendFontFace: "+mn-lt",
      catAxisLabelColor: HEX.accent5, valAxisLabelColor: HEX.accent5, catAxisLabelFontSize: 11, valAxisLabelFontSize: 11,
      catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", valGridLine: { color: "E3E8E5", size: 0.5 }, catGridLine: { style: "none" },
      showTitle: true, title: "MAPE du backtest (%) — plus bas = mieux", titleFontSize: 14, titleColor: HEX.dk2, titleFontFace: "+mn-lt",
      valAxisMinVal: 0 });
  bigStat(s, 9.8, 2.0, 2.9, "20–46 %", "d'erreur en moins que la référence naïve", C.accent1, 44);
  bigStat(s, 9.8, 4.2, 2.9, "3,5 %", "meilleure MAPE (Tétouan Quads)", C.accent4, 44);

  // ================= 13. MLflow =================
  s = slide("CONTENT", "MLflow : chaque modèle est tracé et versionné",
    "Montrez la capture : le modèle load-tetouan-quads, ses versions, l'alias champion et ses tags (train_end, data_md5, run_id, mape, promoted_at). Un run par série et par modèle (paramètres, métriques, graphiques). Traçabilité complète : une réponse de l'API donne la version, la version donne le run, le run donne le commit et l'empreinte des données.");
  lead(s, "MLflow enregistre chaque entraînement et range les modèles dans un registre. La capture montre le modèle de Tétouan Quads : sa version, son étiquette champion et ses informations (score, données, date)."); shift(s, 0.25);
  img(s, CAP + "/web/mlflow_model_quads.png", 0.6, 1.4, 7.92, 4.95, "Registre MLflow : load-tetouan-quads @champion");
  card(s, 9.2, 1.4, 3.5, 2.35);
  await iconDot(s, fa.FaTrophy, 9.45, 1.6, 0.62, C.accent2, HEX.dk1);
  text(s, "@champion", { x: 10.2, y: 1.65, w: 2.4, h: 0.5, fontSize: 20, bold: true, color: C.text2 });
  text(s, "le modèle servi par l'API", { x: 9.45, y: 2.45, w: 3.1, h: 1.0, fontSize: 16 });
  card(s, 9.2, 4.0, 3.5, 2.35);
  await iconDot(s, fa.FaUserClock, 9.45, 4.2, 0.62, C.accent4);
  text(s, "@challenger", { x: 10.2, y: 4.25, w: 2.4, h: 0.5, fontSize: 20, bold: true, color: C.text2 });
  text(s, "le nouveau candidat, en attente des contrôles", { x: 9.45, y: 5.05, w: 3.1, h: 1.2, fontSize: 16 });

  // ================= 14. Gates =================
  s = slide("CONTENT", "Un modèle n'est remplacé que s'il est meilleur",
    "Trois contrôles automatiques (quality gates, réglés dans params.yaml) avant toute promotion du challenger en champion. S'ils passent tous, l'alias @champion bouge et l'API charge la nouvelle version ; sinon l'ancien champion reste en place. Exemple réel après la canicule simulée : Quads et Smir promus, Boussafou refusé car son challenger était légèrement moins bon (4,56 % contre 4,45 %). C'est le comportement voulu : aucune régression en production.");
  lead(s, "Avant de remplacer le modèle en service, le nouveau passe trois contrôles automatiques. Le tableau montre un cas réel après la canicule : deux modèles promus, un refusé car moins bon."); shift(s, 0.25);
  const gates = [[fa.FaChartLine, "Mieux que le champion", "MAPE plus basse"],
    [fa.FaBolt, "Bat la référence de 10 %", "sinon il n'apporte rien"],
    [fa.FaClock, "Rapide", "p95 < 100 ms pour 24 h"]];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.1;
    card(s, x, 1.5, 3.85, 1.85);
    await iconDot(s, gates[i][0], x + 0.25, 1.75, 0.7);
    text(s, gates[i][1], { x: x + 1.1, y: 1.7, w: 2.65, h: 0.8, fontSize: 18, bold: true, color: C.text2, valign: "middle" });
    text(s, gates[i][2], { x: x + 1.1, y: 2.55, w: 2.65, h: 0.6, fontSize: 15, color: C.accent5 });
  }
  const ok = HEX.lt2, ko = "F6DCD6";
  table(s, [["Après la canicule", "Nouveau modèle", "Modèle en service", "Décision"],
    [cell("Tétouan Quads", ok), cell("4,19 %", ok), cell("4,45 %", ok), cell("PROMU", ok, HEX.accent1, true)],
    [cell("Tétouan Smir", ok), cell("6,00 %", ok), cell("6,12 %", ok), cell("PROMU", ok, HEX.accent1, true)],
    [cell("Tétouan Boussafou", ko), cell("4,56 %", ko), cell("4,45 %", ko), cell("REFUSÉ : l'ancien reste", ko, HEX.accent3, true)]],
    { x: 0.6, y: 3.8, w: 12.1, colW: [3.2, 2.6, 2.6, 3.7], fontSize: 16, rowH: 0.55 });

  // ================= 15. Prefect =================
  s = slide("CONTENT", "Prefect : la boucle tourne toute seule",
    "Deux flows déployés sur un work pool, exécutés par un worker conteneurisé. retrain enchaîne dvc repro, l'enregistrement des challengers, les gates et la promotion, et publie le tableau des gates comme artefact. drift_check calcule la dérive et déclenche retrain si besoin. Pourquoi pas un simple cron ? Historique, état de chaque tâche, reprises, paramètres, un flow qui en déclenche un autre.");
  lead(s, "Prefect lance les tâches tout seul, à heure fixe. La capture montre l'historique des exécutions : chaque point est un run, en vert quand il a réussi, avec la liste des derniers runs en dessous."); shift(s, 0.25);
  img(s, CAP + "/web/prefect_runs.png", 0.6, 1.4, 7.92, 4.95, "Interface Prefect : historique des runs");
  card(s, 9.0, A(s, 1.65), 3.7, 1.3);
  text(s, [{ text: "Chaque jour : ", options: { bold: true, color: C.text2 } }, { text: "drift_check", options: { breakLine: true } },
    { text: "Chaque semaine : ", options: { bold: true, color: C.text2 } }, { text: "retrain", options: { breakLine: true } },
    { text: "= entraînement continu (CT)", options: { bold: true, color: C.accent1, fontSize: 14 } }],
    { x: 9.25, y: A(s, 1.65), w: 3.3, h: 1.3, fontSize: 16, valign: "middle", paraSpaceAfter: 6 });
  card(s, 9.0, A(s, 3.15), 3.7, 3.45);
  text(s, "Dans la capture", { x: 9.25, y: A(s, 3.3), w: 3.3, h: 0.4, fontSize: 16, bold: true, color: C.text2 });
  legend(s, 9.25, 3.3, [[1, "Le graphique : chaque point est un run, vert = réussi. En bas la date, à gauche la durée."],
    [2, "La liste : les derniers runs de drift_check, chacun « Completed », avec date et durée."],
    [3, "« auto-scheduled » : lancé par le planning, sans personne."]], [3.85, 4.8, 5.75], 0.85);
  mark(s, 1, 3.83, 3.92); mark(s, 2, 3.72, 5.58); mark(s, 3, 6.54, 5.66);

  // ================= 16. API =================
  section = "Production";
  pres.addSection({ title: section });
  s = slide("CONTENT", "L'API : la prévision en une requête",
    "Sortie réelle du terminal. dvc status : seul train est à refaire, car le rejeu a avancé train.cutoff. /ready ne passe à 200 qu'après chargement et préchauffage des 7 modèles : c'est ce qui permet à Kubernetes de ne pas envoyer de trafic trop tôt. /forecast renvoie 24 valeurs, la version du modèle et la source météo. La clé n'est jamais stockée en clair : seule son empreinte SHA-256 est dans la configuration ; 60 requêtes/min par clé, CORS restreint, conteneur non-root. Swagger interactif sur /docs.");
  lead(s, "La capture est la sortie réelle du terminal : DVC indique ce qui reste à recalculer, /ready confirme que les 7 modèles sont chargés, et /forecast renvoie les 24 valeurs de demain.");
  img(s, CAP + "/web/terminal_pipeline_api.png", 0.6, 1.65, 11.24, 3.4, "Terminal : dvc status, /ready, /forecast");
  const api = [["dvc status", "seule l'étape train est à refaire : le code des modèles a changé"],
    ["/ready", "7 modèles chargés sur 7, aucune erreur"],
    ["/forecast", "appel avec la clé ; réponse : modèle v9 « champion » + 24 valeurs"]];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.1;
    card(s, x, 5.35, 3.85, 1.3, C.background2);
    s.addShape(pres.shapes.OVAL, { x: x + 0.25, y: 5.72, w: 0.55, h: 0.55, fill: { color: HEX.accent2 }, line: { color: HEX.accent2 } });
    text(s, String(i + 1), { x: x + 0.25, y: 5.72, w: 0.55, h: 0.55, fontSize: 18, bold: true, color: C.text1, align: "center", valign: "middle" });
    text(s, api[i][0], { x: x + 1.05, y: 5.45, w: 2.7, h: 0.45, fontSize: 17, bold: true, color: C.text2 });
    text(s, api[i][1], { x: x + 1.05, y: 5.9, w: 2.7, h: 0.7, fontSize: 13, color: C.accent5 });
  }
  mark(s, 1, 5.0, 2.87, 0.26); mark(s, 2, 5.05, 3.3, 0.26); mark(s, 3, 10.75, 3.94);

  // ================= 17. Kubernetes =================
  s = slide("CONTENT", "Kubernetes : mise à jour sans coupure, mesurée",
    "Le Service répartit vers deux pods. Pendant un rolling update, Kubernetes crée un pod v2, attend qu'il soit ready (modèles chargés + préchauffés), puis seulement arrête un pod v1 (maxUnavailable 0, maxSurge 1). Le preStop fait répondre Connection: close pendant 10 s pour que les clients se reconnectent ailleurs. On ne prouve pas l'absence de coupure, on la mesure : un test de charge tourne pendant tout le déploiement. Image cassée : son pod ne devient jamais ready, il ne reçoit aucun trafic, puis rollback. Bug trouvé par la mesure : 1 erreur sur 5 269 avant le drainage keep-alive.");
  lead(s, "Déploiement continu (CD) : l'API tourne en deux copies (pods). Pour une mise à jour, la nouvelle version démarre à côté et ne reçoit du trafic qu'une fois prête : les utilisateurs ne voient aucune coupure."); shift(s, 0.22);
  box(s, 0.6, 2.85, 1.9, 1.1, "Clients", null, C.accent4);
  box(s, 3.0, 2.85, 2.0, 1.1, "Service", "répartit", C.text2);
  arrow(s, 2.5, 3.4, 3.0, 3.4);
  box(s, 5.6, 1.6, 2.3, 1.0, "pod v1", "en service", C.accent1);
  box(s, 5.6, 2.85, 2.3, 1.0, "pod v1", "en service", C.accent1);
  box(s, 5.6, 4.1, 2.3, 1.0, "pod v2", "attend d'être prêt", C.accent2, C.text1);
  arrow(s, 5.0, 3.4, 5.6, 2.1); arrow(s, 5.0, 3.4, 5.6, 3.35);
  s.addShape(pres.shapes.LINE, { x: 5.0, y: 3.4, w: 0.6, h: 1.2, line: { color: HEX.accent5, width: 1.5, dashType: "dash", endArrowType: "triangle" } });
  mark(s, 1, 7.9, 4.32); mark(s, 2, 5.3, 4.22); mark(s, 3, 7.9, 1.82);
  legend(s, 0.6, 7.6, [[1, "La nouvelle version (pod v2) démarre à côté des deux pods v1, sans les toucher."],
    [2, "Le Service ne lui envoie du trafic (flèche pointillée) qu'une fois prête : modèles chargés."],
    [3, "Ensuite seulement, un pod v1 s'arrête ; on recommence jusqu'à ce que tout soit en v2."]], [5.55, 5.93, 6.31], 0.36);
  card(s, 8.5, 1.45, 4.2, 2.3);
  bigStat(s, 8.8, 1.6, 3.7, "0 erreur", "sur 3 652 requêtes pendant la mise à jour v1 → v2", C.accent1, 44);
  card(s, 8.5, 4.0, 4.2, 2.3);
  bigStat(s, 8.8, 4.15, 3.7, "0 erreur", "avec une image cassée, puis rollback (3 946 requêtes)", C.accent3, 44);

  // ================= 18. Drift =================
  s = slide("CONTENT", "Détecter la dérive : le monde change",
    "Une fois en production, on compare la MAPE glissante sur 7 jours du champion, calculée sur les données arrivées après son entraînement, à un seuil propre à chaque modèle. Le facteur 1,5 tolère la variabilité normale ; le plancher de 5 % évite les fausses alertes. Faute de flux temps réel, le simulateur rejoue Tétouan 2017 semaine par semaine à partir du 1er octobre ; l'option canicule ajoute +6 °C du 16 au 21 octobre et +3 % de charge par °C, soit +18 %. Honnêteté : cette sensibilité à la chaleur est une hypothèse de scénario (params.yaml), non mesurable sur 2017.");
  lead(s, "Avec le temps, les données changent et le modèle se trompe davantage : c'est la dérive. On la teste en rejouant 2017 semaine par semaine, puis en simulant une canicule."); shift(s, 0.25);
  card(s, 0.6, 1.5, 12.1, 1.5, C.text2);
  text(s, "dérive  ⇔  erreur des 7 derniers jours  >  1,5 × erreur normale du modèle",
    { x: 0.8, y: 1.5, w: 11.7, h: 1.5, fontSize: 24, bold: true, color: C.background1, align: "center", valign: "middle", fontFace: THEME.headFontFace });
  const sim = [[fa.FaPlay, "Rejeu de 2017", "semaine par semaine", C.accent1], [fa.FaThermometerHalf, "Canicule simulée", "+6 °C, +18 % de charge", C.accent3],
    [fa.FaSearch, "drift_check", "dérive détectée", C.text2], [fa.FaSyncAlt, "retrain + gates", "promu ou refusé", C.accent1]];
  for (let i = 0; i < 4; i++) {
    const x = 0.6 + i * 3.08;
    card(s, x, 3.5, 2.75, 2.9);
    await iconDot(s, sim[i][0], x + 0.95, 3.75, 0.85, sim[i][3]);
    text(s, sim[i][1], { x: x + 0.15, y: 4.75, w: 2.45, h: 0.5, fontSize: 18, bold: true, color: C.text2, align: "center" });
    text(s, sim[i][2], { x: x + 0.15, y: 5.3, w: 2.45, h: 0.7, fontSize: 15, color: C.accent5, align: "center" });
    if (i < 3) arrow(s, x + 2.75, 4.95, x + 3.08, 4.95);
  }

  // ================= 19. Heatwave result =================
  s = slide("CONTENT", "Canicule simulée : la boucle réagit seule",
    "Avant la canicule, les trois séries sont largement sous leur seuil. Après, Quads et Boussafou le dépassent ; Smir, dont le seuil est plus haut, non. Le réentraînement promeut Quads et Smir et refuse Boussafou. Une semaine plus tard, Boussafou est revenu sous son seuil ; Quads reste au-dessus à cause de l'effet d'écho des retards J-7 (le modèle « se souvient » des jours chauds pendant une semaine).");
  lead(s, "Le graphique compare, pour trois séries, l'erreur d'une semaine normale, l'erreur après la canicule et le seuil de dérive. Quand l'erreur dépasse le seuil, le réentraînement se lance seul."); shift(s, 0.25);
  s.addChart(pres.charts.BAR, [
    { name: "Semaine normale", labels: ["Quads", "Smir", "Boussafou"], values: [3.33, 3.72, 3.06] },
    { name: "Après la canicule", labels: ["Quads", "Smir", "Boussafou"], values: [8.15, 7.23, 7.87] },
    { name: "Seuil de dérive", labels: ["Quads", "Smir", "Boussafou"], values: [6.67, 9.18, 6.67] }],
    { x: 0.6, y: 1.4, w: 7.8, h: 4.95, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent6, HEX.accent3, HEX.dk2],
      showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 12, dataLabelFormatCode: "0.0", dataLabelColor: HEX.dk1, dataLabelFontFace: "+mn-lt",
      showLegend: true, legendPos: "t", legendFontSize: 12, legendFontFace: "+mn-lt",
      catAxisLabelColor: HEX.accent5, valAxisLabelColor: HEX.accent5, catAxisLabelFontSize: 13, valAxisLabelFontSize: 11,
      catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", valGridLine: { color: "E3E8E5", size: 0.5 }, catGridLine: { style: "none" },
      showTitle: true, title: "Erreur des 7 derniers jours (%) vs seuil", titleFontSize: 14, titleColor: HEX.dk2, titleFontFace: "+mn-lt", valAxisMinVal: 0 });
  const res = [["Quads → promu", "8,2 % après la canicule, au-dessus du seuil de 6,7 % : dérive. Le nouveau modèle est meilleur.", C.accent1],
    ["Smir → promu", "7,2 %, sous son seuil de 9,2 % : pas de dérive. Réentraîné avec les autres, le nouveau est meilleur.", C.accent1],
    ["Boussafou → refusé", "7,9 %, au-dessus du seuil de 6,7 % : dérive. Le nouveau modèle est moins bon : l'ancien reste.", C.accent3]];
  for (let i = 0; i < 3; i++) {
    const y = 1.6 + i * 1.65;
    card(s, 8.8, y, 3.9, 1.45, C.background2);
    text(s, res[i][0], { x: 9.05, y: y + 0.1, w: 3.5, h: 0.4, fontSize: 18, bold: true, color: res[i][2] });
    text(s, res[i][1], { x: 9.05, y: y + 0.52, w: 3.5, h: 0.85, fontSize: 13 });
  }

  // ================= 20. Interface (demo) =================
  section = "Démonstration";
  pres.addSection({ title: section });
  s = slide("CONTENT", "Démonstration : l'application",
    "DÉMO EN DIRECT (2 à 3 min). Avant la soutenance : make up, puis ouvrir http://localhost:8081 dans le navigateur, la clé déjà enregistrée dans Réglages. À l'écran : 1) choisir une série (ex. Laâyoune), 2) laisser la date vide = J+1 ou choisir une date dans le calendrier, 3) Prévoir : la courbe de 24 h, le pic en rouge, la version du modèle et la source météo, 4) montrer l'alerte de pic. Le même code Flutter produit l'APK Android (capture de droite). Si le réseau ou l'API pose problème, cette slide sert de plan B : les captures montrent le même écran.");
  lead(s, "À gauche l'application web, à droite la même sur Android. On choisit une série : l'écran montre la courbe des 24 heures de demain, le pic, l'alerte et le modèle qui a répondu.", 9.5);
  const web = fs.existsSync(CAP + "/web/webapp_forecast.png") ? CAP + "/web/webapp_forecast.png" : CAP + "/web/webapp_home.png";
  const andr = fs.existsSync(CAP + "/android/forecast.png") ? CAP + "/android/forecast.png" : CAP + "/android/home.png";
  img(s, web, 0.6, 1.65, 8.16, 5.1, "Application web GridCast : prévision");
  img(s, andr, 9.2, 1.65, 2.3, 5.1, "Application Android GridCast");
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 10.4, y: 0.55, w: 2.3, h: 0.5, rectRadius: 0.08, fill: { color: HEX.accent3 }, line: { color: HEX.accent3 } });
  text(s, "EN DIRECT", { x: 10.4, y: 0.55, w: 2.3, h: 0.5, fontSize: 16, bold: true, color: C.background1, align: "center", valign: "middle" });

  // ================= 21. Node-RED =================
  s = slide("CONTENT", "Node-RED : l'alerte de pic pour l'exploitant",
    "Node-RED est l'outil d'intégration des exploitants. Toutes les heures, le flow appelle /forecast, calcule l'écart du pic à la moyenne du jour, et lève une alerte si l'écart dépasse le seuil. La clé et le seuil viennent de variables d'environnement : rien de secret dans flows.json. Chaîne : inject (1 h) → requête /forecast → calcul du pic → seuil dépassé ? → alerte + tableau de bord.");
  lead(s, "Node-RED surveille les prévisions pour les exploitants. À gauche, le flux : chaque heure, il appelle l'API et compare le pic à la moyenne. À droite, le tableau de bord avec la courbe et l'alerte.");
  img(s, CAP + "/web/nodered_editor.png", 0.6, 1.65, 6.4, 4.0, "Flow Node-RED d'alerte de pic");
  img(s, CAP + "/web/nodered_dashboard.png", 7.3, 1.65, 5.4, 3.375, "Tableau de bord Node-RED");
  card(s, 0.6, 5.95, 12.1, 0.75, C.background2);
  const seq = ["Chaque heure", "appel /forecast", "trouver le pic", "pic > moyenne + seuil ?", "alerte"];
  text(s, seq.map((t, i) => [{ text: (i + 1) + " ", options: { bold: true, color: C.accent3 } }, { text: t + (i < 4 ? "   →   " : "") }]).flat(),
    { x: 0.85, y: 5.95, w: 11.6, h: 0.75, fontSize: 17, bold: true, color: C.text2, valign: "middle", align: "center" });
  mark(s, 1, 1.92, 2.2); mark(s, 2, 3.5, 2.27); mark(s, 3, 4.17, 2.27); mark(s, 4, 4.88, 2.13); mark(s, 5, 6.05, 2.23);
  mark(s, 6, 8.58, 2.22); mark(s, 7, 8.58, 3.0);
  legend(s, 7.3, 5.4, [[6, "Le message d'alerte : pic de 736 A à 22 h, +30 % sur la moyenne."],
    [7, "La courbe prévue pour demain, heure par heure."]], [5.12, 5.5], 0.36, 12);

  // ================= 22. 8 steps verified =================
  s = slide("CONTENT", "Le reste de la chaîne : 8 étapes vérifiées",
    "On ne refait pas en direct les commandes du terminal : elles prennent du temps (le réentraînement dure 17 à 38 minutes) et dépendent de Kubernetes. Elles ont été exécutées et mesurées lors des répétitions ; voici le résultat de chacune. La slide suivante montre la sortie réelle du terminal. Les commandes exactes sont dans scripts/demo.py et le guide 10.");
  lead(s, "Ces étapes durent trop longtemps pour être faites en direct (le réentraînement prend jusqu'à 38 minutes). Elles ont toutes été exécutées et mesurées pendant les répétitions."); shift(s, 0.25);
  const demo = [["1", "Pipeline DVC", "reproductible", fa.FaCodeBranch], ["2", "Prefect + MLflow", "runs tracés", fa.FaCogs],
    ["3", "API /forecast", "24 valeurs, < 100 ms", fa.FaBolt], ["4", "Canicule", "dérive détectée", fa.FaThermometerHalf],
    ["5", "Réentraînement", "2 promus, 1 refusé", fa.FaShieldAlt], ["6", "Rolling update", "0 erreur / 3 652", fa.FaRocket],
    ["7", "Image cassée", "0 erreur, rollback", fa.FaBug], ["8", "Node-RED", "alerte de pic", fa.FaBell]];
  for (let i = 0; i < 8; i++) {
    const col = i % 4, row = Math.floor(i / 4);
    const x = 0.6 + col * 3.08, y = 1.5 + row * 2.55;
    card(s, x, y, 2.85, 2.25);
    s.addShape(pres.shapes.OVAL, { x: x + 0.2, y: y + 0.2, w: 0.55, h: 0.55, fill: { color: HEX.accent1 }, line: { color: HEX.accent1 } });
    text(s, demo[i][0], { x: x + 0.2, y: y + 0.2, w: 0.55, h: 0.55, fontSize: 17, bold: true, color: C.background1, align: "center", valign: "middle" });
    s.addImage({ data: await icon(fa.FaCheckCircle, HEX.accent1), x: x + 2.2, y: y + 0.25, w: 0.45, h: 0.45 });
    text(s, demo[i][1], { x: x + 0.2, y: y + 0.95, w: 2.5, h: 0.5, fontSize: 18, bold: true, color: C.text2 });
    text(s, demo[i][2], { x: x + 0.2, y: y + 1.5, w: 2.5, h: 0.5, fontSize: 16, color: C.accent1, bold: true });
  }

  // ================= 23. Terminal proofs =================
  s = slide("CONTENT", "La preuve : sortie réelle du terminal",
    "Sortie réelle de python scripts/proofs.py, qui relit les rapports produits par les étapes 4 à 7 (reports/*.json). Étape 4 : la dérive apparaît sur Quads et Boussafou après la canicule. Étape 5 : les gates promeuvent Quads, Smir et Marrakech et gardent les autres champions (à MAPE égale, pas de promotion). Étapes 6 et 7 : 0 erreur sous charge. La qualité est aussi vérifiée par 49 tests pytest et 5 tests Flutter ; six vrais bugs ont été trouvés par ces mesures et les répétitions (keep-alive pendant le rolling update, refit FLAML avec une variable constante, port déjà pris, rollback non idempotent, connexion MLflow coupée, JVM H2O à court de mémoire).");
  lead(s, "La capture est la sortie réelle du script de preuves : il relit les rapports et affiche la dérive pendant la canicule, la décision des contrôles pour chaque série et les tests de charge sans erreur."); shift(s, 0.25);
  img(s, CAP + "/web/terminal_proofs.png", 0.6, 1.4, 8.72, 4.95, "Terminal : python scripts/proofs.py");
  legend(s, 9.6, 3.1, [[1, "DÉRIVE : après la canicule, l'erreur de Quads et Boussafou dépasse le seuil."],
    [2, "PROMU : le nouveau modèle passe les trois contrôles et remplace l'ancien."],
    [3, "refusé : il n'est pas meilleur, l'ancien modèle reste en service."],
    [4, "0 erreur : aucune requête perdue pendant les mises à jour Kubernetes."]], [1.7, 2.6, 3.5, 4.4], 0.85);
  mark(s, 1, 5.05, 3.26); mark(s, 2, 6.45, 4.75); mark(s, 3, 7.6, 5.08); mark(s, 4, 4.83, 6.07);
  const st = [["49", "tests pytest (CI)", C.accent1], ["5", "tests Flutter", C.accent4], ["6", "bugs corrigés", C.accent3]];
  for (let i = 0; i < 3; i++) {
    text(s, st[i][0], { x: 9.6 + i * 1.05, y: A(s, 5.45), w: 1.0, h: 0.6, fontSize: 30, bold: true, color: st[i][2], fontFace: THEME.headFontFace });
    text(s, st[i][1], { x: 9.6 + i * 1.05, y: A(s, 6.05), w: 1.0, h: 0.5, fontSize: 11, color: C.accent5 });
  }

  // ================= 24. Limits =================
  section = "Bilan";
  pres.addSection({ title: section });
  s = slide("CONTENT", "Limites et suite",
    "Soyez honnête sur les limites : données anciennes sans flux temps réel, un seul PC (kind au lieu d'un vrai cluster, MLflow sur SQLite, pas de TLS), sensibilité à la chaleur supposée, H2O absent du worker conteneurisé. Pour une mise en service chez un gestionnaire de réseau, il suffit de brancher un connecteur vers les compteurs à la place du simulateur et d'industrialiser l'hébergement : le modèle, l'API, les applications et l'orchestration ne changent pas. Perspectives : prévision probabiliste, dérive des entrées, GitOps, Prometheus / Grafana.");
  lead(s, "Le projet tourne sur un seul ordinateur, avec des données anciennes et une canicule simulée. Pour aller plus loin : des prévisions avec marge d'erreur, la surveillance de la météo et des tableaux de bord."); shift(s, 0.25);
  card(s, 0.6, 1.5, 5.9, 3.3);
  await iconDot(s, fa.FaExclamationTriangle, 0.85, 1.75, 0.62, C.accent3);
  text(s, "Limites", { x: 1.7, y: 1.8, w: 4.5, h: 0.5, fontSize: 22, bold: true, color: C.text2 });
  bullets(s, ["Données anciennes, pas de flux temps réel", "Un seul PC : kind, SQLite, pas de TLS", "Effet de la chaleur supposé (+3 %/°C)"],
    { x: 0.85, y: 2.6, w: 5.4, h: 2.6, fontSize: 18, paraSpaceAfter: 12 });
  card(s, 6.8, 1.5, 5.9, 3.3);
  await iconDot(s, fa.FaRocket, 7.05, 1.75);
  text(s, "Suite", { x: 7.9, y: 1.8, w: 4.5, h: 0.5, fontSize: 22, bold: true, color: C.text2 });
  bullets(s, ["Prévision avec intervalles de confiance", "Détecter la dérive des entrées (météo)", "GitOps et tableaux Grafana"],
    { x: 7.05, y: 2.6, w: 5.4, h: 2.6, fontSize: 18, paraSpaceAfter: 12 });
  card(s, 0.6, 5.3, 12.1, 1.1, C.text2);
  text(s, "En production : remplacer le simulateur par les vrais compteurs. Le reste ne change pas.",
    { x: 0.85, y: 5.3, w: 11.6, h: 1.1, fontSize: 20, bold: true, color: C.background1, valign: "middle" });

  // ================= Closing =================
  s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: section });
  s.addText("Merci", { placeholder: "title" });
  s.addText([{ text: "De la donnée à l'alerte : automatisé, tracé et mesuré", options: { breakLine: true, bold: true } },
    { text: "Questions", options: { fontSize: 18 } }], { placeholder: "body" });
  s.addNotes("Concluez en une phrase : de la donnée à l'alerte métier, chaque étape est automatisée, tracée et mesurée. Puis ouvrez aux questions ; les réponses aux questions probables sont dans docs/explication_projet.md, section 17, et dans le PDF de préparation.");
  s.addImage({ data: await icon(fa.FaBolt, HEX.accent2), x: 0.8, y: 1.0, w: 0.9, h: 0.9 });

  fs.mkdirSync(path.dirname(OUT), { recursive: true });
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("written", OUT);
})().catch(e => { console.error(e); process.exit(1); });
