// GridCast Maroc - "pitch" deck for the communication course (pptxgenjs, structured: theme + layouts + sections + notes)
// Every figure comes from a file of the repository; the source is printed at the bottom of its slide.
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const ROOT = "D:/PROJECTS/gridcast-maroc";
const CAP = ROOT + "/docs/captures";
const OUT = process.argv[2] || ROOT + "/docs/presentation/GridCast_Maroc_pitch.pptx";

const THEME = {
  name: "GridCast Pitch",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B2620", lt1: "FFFFFF", dk2: "0B3D2E", lt2: "E8F1EC",
    accent1: "0B6E4F", accent2: "F2A900", accent3: "C8553D", accent4: "3A7CA5",
    accent5: "5F6F67", accent6: "97BC62", hlink: "0B6E4F", folHlink: "3A7CA5",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.title = "GridCast Maroc - Présentation";
pres.author = "Ayman Hammouch";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

async function icon(Comp, hex, size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + hex, size: String(size) }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: HEX.dk2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.0, w: 11.7, h: 1.4, fontSize: 54, bold: true,
      color: C.background1, fontFace: THEME.headFontFace, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.6, w: 11.7, h: 1.0, fontSize: 24,
      color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: HEX.lt1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.55, w: 12.1, h: 0.9, fontSize: 30, bold: true,
      color: C.text2, fontFace: THEME.headFontFace, valign: "middle", align: "left", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.2, y: 6.95, w: 0.6, h: 0.3, fontSize: 11, color: C.accent5, align: "right" },
});

// ---------- helpers ----------
let section = null;
function slide(kickerText, title, notes) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  if (kickerText) text(s, kickerText.toUpperCase(), { x: 0.6, y: 0.3, w: 8, h: 0.3, fontSize: 12, bold: true, color: C.accent1, charSpacing: 2 });
  if (notes) s.addNotes(notes);
  return s;
}
function sect(title) { section = title; pres.addSection({ title }); }
function text(s, t, o) { s.addText(t, Object.assign({ isTextBox: true, fontSize: 18, color: C.text1, valign: "top", margin: 0 }, o)); }
function source(s, t) { text(s, "Source : " + t, { x: 0.6, y: 6.95, w: 11.3, h: 0.3, fontSize: 11, color: C.accent5, italic: true, valign: "middle" }); }
function bullets(s, items, x, y, w, h, fs = 18) {
  text(s, items.map((t, i) => ({ text: t, options: { bullet: { indent: 18 }, breakLine: i < items.length - 1 } })),
    { x, y, w, h, fontSize: fs, paraSpaceAfter: 12 });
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
  s.addImage({ path: file, x, y, w, h, altText: alt });
  s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { type: "none" }, line: { color: HEX.accent5, width: 0.75 } });
}
function mark(s, n, cx, cy, d = 0.36) {
  s.addShape(pres.shapes.OVAL, { x: cx - d / 2, y: cy - d / 2, w: d, h: d, fill: { color: HEX.accent2 }, line: { color: HEX.lt1, width: 1.5 } });
  s.addText(String(n), { isTextBox: true, x: cx - d / 2, y: cy - d / 2, w: d, h: d, fontSize: 14, bold: true, color: HEX.dk1, align: "center", valign: "middle", margin: 0 });
}
function stat(s, x, y, w, h, value, label, color = C.accent1) {
  card(s, x, y, w, h);
  text(s, value, { x: x + 0.2, y: y + 0.25, w: w - 0.4, h: h * 0.5, fontSize: 48, bold: true, color, fontFace: THEME.headFontFace, align: "center", valign: "middle" });
  text(s, label, { x: x + 0.2, y: y + h * 0.58, w: w - 0.4, h: h * 0.36, fontSize: 16, color: C.text1, align: "center" });
}
const axis = { catAxisLabelColor: HEX.accent5, valAxisLabelColor: HEX.accent5, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  catAxisLabelFontSize: 12, valAxisLabelFontSize: 12, valGridLine: { color: "DDE5E0", size: 0.75 }, catGridLine: { style: "none" },
  dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", legendFontSize: 13, titleFontFace: "+mn-lt" };

// ---------- data (copied from the repository's reports) ----------
// reports/metrics.json - MAPE (%) of the naive J-7 baseline vs the best served model (ridge or FLAML), 6 backtest folds
const SERIES = ["Tétouan Quads", "Tétouan Smir", "Tétouan Boussafou", "Laâyoune", "Boujdour", "Foum El Oued", "Marrakech"];
const BASE = [4.51, 6.43, 9.84, 6.33, 11.02, 25.80, 11.92];
const GRID = [3.90, 5.28, 5.32, 4.52, 7.23, 14.94, 8.75];
// data/interim/load_hourly.parquet - mean load per hour of day, Tétouan Quads 2017 (MW)
const PROFILE = [30.2, 27.6, 26.3, 25.3, 24.6, 23.4, 23.2, 24.0, 26.6, 29.7, 32.6, 34.5, 35.1, 35.1, 34.6, 33.9, 33.4, 34.9, 38.8, 42.8, 43.8, 42.2, 39.1, 34.4];
// reports/backtest_predictions.parquet - Tétouan Quads, FLAML, 26-28 Dec 2017 (MW)
const B3 = JSON.parse(fs.readFileSync(__dirname + "/pitch_backtest_quads.json", "utf8"));

(async () => {
  // 1 ---------- title ----------
  {
    const s = pres.addSlide({ masterName: "TITLE_DARK" });
    s.addText("GridCast Maroc", { placeholder: "title" });
    s.addText("Prévoir la consommation électrique de demain, heure par heure", { placeholder: "body" });
    await iconDot(s, fa.FaBolt, 0.8, 1.0, 0.8, C.accent2, HEX.dk2);
    text(s, "Ayman Hammouch", { x: 0.8, y: 5.4, w: 8, h: 0.45, fontSize: 22, bold: true, color: C.background1 });
    text(s, "EMSI · 5ᵉ année Intelligence Artificielle & Data Science · Décembre 2026", { x: 0.8, y: 5.9, w: 11, h: 0.4, fontSize: 16, color: C.background2 });
    s.addNotes("Bonjour. Je vous présente GridCast Maroc : une plateforme qui prévoit, la veille, la consommation d'électricité de chaque heure du lendemain. Mon objectif aujourd'hui : vous montrer qu'elle fonctionne, chiffres à l'appui.");
  }

  // 2 ---------- agenda ----------
  {
    sect("Introduction");
    const s = slide(null, "Sommaire", "Je vais procéder en cinq temps : le problème, notre solution, les résultats mesurés, les raisons de faire confiance au système, puis la conclusion.");
    const items = [["Le problème", "Pourquoi prévoir la consommation ?"], ["La solution", "Ce que GridCast apporte"],
      ["Les résultats", "Des chiffres mesurés sur des données réelles"], ["La fiabilité", "Un système qui se contrôle lui-même"], ["Conclusion", "Pourquoi miser sur GridCast"]];
    items.forEach(([t, d], i) => {
      const y = 1.75 + i * 0.95;
      s.addShape(pres.shapes.OVAL, { x: 1.2, y, w: 0.7, h: 0.7, fill: { color: i === 2 ? HEX.accent2 : HEX.accent1 }, line: { color: HEX.lt1 } });
      text(s, String(i + 1), { x: 1.2, y, w: 0.7, h: 0.7, fontSize: 24, bold: true, color: i === 2 ? C.text1 : C.background1, align: "center", valign: "middle" });
      text(s, t, { x: 2.2, y: y + 0.02, w: 4, h: 0.4, fontSize: 24, bold: true, color: C.text2 });
      text(s, d, { x: 2.2, y: y + 0.42, w: 8, h: 0.3, fontSize: 16, color: C.accent5 });
    });
  }

  // 3 ---------- problem ----------
  {
    sect("Le problème");
    const s = slide("Le problème", "La demande presque double entre 6 h et 20 h",
      "L'électricité ne se stocke pas : il faut produire, à chaque heure, exactement ce qui sera consommé. Or la demande bouge beaucoup. Ici, à Tétouan, elle passe de 23 mégawatts à 6 heures du matin à 44 mégawatts à 20 heures. Trop produire, c'est du gaspillage ; pas assez, c'est la coupure. Il faut donc savoir, la veille, ce qui va se passer.");
    s.addChart(pres.charts.LINE, [{ name: "Consommation moyenne (MW)", labels: PROFILE.map((_, h) => h + " h"), values: PROFILE }], Object.assign({
      x: 0.6, y: 1.6, w: 8.2, h: 5.1, chartColors: [HEX.accent1], lineSize: 3, lineDataSymbol: "none", showLegend: false,
      showTitle: true, title: "Consommation moyenne par heure — Tétouan, 2017 (MW)", titleFontSize: 14, titleColor: HEX.dk2,
      valAxisMinVal: 20, valAxisMaxVal: 46, valAxisMajorUnit: 5, catAxisLabelFrequency: 3 }, axis));
    card(s, 9.2, 1.75, 3.5, 1.5);
    text(s, "×1,9", { x: 9.2, y: 1.85, w: 3.5, h: 0.8, fontSize: 44, bold: true, color: C.accent3, fontFace: THEME.headFontFace, align: "center" });
    text(s, "entre le creux et le pic", { x: 9.2, y: 2.65, w: 3.5, h: 0.4, fontSize: 16, align: "center" });
    bullets(s, ["L'électricité ne se stocke pas", "Trop produire : gaspillage", "Pas assez : coupure", "Il faut prévoir la veille"], 9.3, 3.6, 3.5, 2.8);
    source(s, "UCI 849, « Power Consumption of Tetouan City », moyenne horaire de l'année 2017 (8 736 heures)");
  }

  // 4 ---------- solution ----------
  {
    sect("La solution");
    const s = slide("La solution", "GridCast prévoit les 24 heures de demain en un clic",
      "Voici l'application réelle. On choisit une ville, on clique sur Prévoir, et l'on obtient les 24 valeurs du lendemain, avec le pic de consommation mis en évidence et une alerte s'il est anormal. Derrière ce clic, il y a toute une chaîne automatique que je vous montrerai ensuite.");
    img(s, CAP + "/web/webapp_forecast.png", 0.6, 1.6, 7.9, 4.94, "Application web GridCast : prévision de Laâyoune");
    mark(s, 1, 2.55, 2.43); mark(s, 2, 2.55, 3.53); mark(s, 3, 8.03, 4.12);
    const steps = [["Choisir la ville", "7 zones disponibles"], ["Cliquer sur « Prévoir »", "réponse immédiate"], ["Lire la courbe", "pic et alerte en évidence"]];
    steps.forEach(([t, d], i) => {
      const y = 1.9 + i * 1.45;
      mark(s, i + 1, 9.15, y + 0.2, 0.44);
      text(s, t, { x: 9.6, y, w: 3.2, h: 0.45, fontSize: 20, bold: true, color: C.text2 });
      text(s, d, { x: 9.6, y: y + 0.48, w: 3.2, h: 0.4, fontSize: 16, color: C.accent5 });
    });
    source(s, "capture de l'application web GridCast (prévision réelle de Laâyoune pour le 24 mai 2024)");
  }

  // 5 ---------- data ----------
  {
    const s = slide("La solution", "Construit sur près de 80 000 heures de mesures réelles",
      "GridCast n'est pas une maquette : il est entraîné sur des mesures réelles de compteurs électriques marocains, près de 80 000 heures au total, sur sept compteurs et cinq villes, enrichies de la météo heure par heure. Toutes ces données sont publiques et citées.");
    const st = [["79 407", "heures de mesures"], ["7", "compteurs électriques"], ["5", "villes marocaines"], ["3", "sources ouvertes"]];
    st.forEach(([v, l], i) => stat(s, 0.6 + i * 3.1, 1.85, 2.8, 2.2, v, l, i === 0 ? C.accent3 : C.accent1));
    const rows = [["Tétouan", "3 zones · 2017"], ["Laâyoune, Boujdour, Foum El Oued", "2022 – 2024"], ["Marrakech", "2023"], ["Météo (température, humidité, vent)", "chaque heure"]];
    rows.forEach(([a, b], i) => {
      const y = 4.45 + i * 0.55;
      text(s, a, { x: 1.0, y, w: 7, h: 0.45, fontSize: 18, bold: true, color: C.text2, valign: "middle" });
      text(s, b, { x: 8.2, y, w: 4.3, h: 0.45, fontSize: 18, color: C.accent5, valign: "middle" });
    });
    source(s, "UCI 849 (Tétouan), UCI 1158 (compteurs intelligents Maroc), Open-Meteo (météo) — reports/data_quality.json");
  }

  // 6 ---------- results: accuracy ----------
  {
    sect("Les résultats");
    const s = slide("Les résultats", "Jusqu'à 46 % d'erreur en moins que la méthode classique",
      "Pour juger GridCast, on le compare à la méthode classique : reprendre la valeur de la même heure, une semaine plus tôt. Sur les sept séries, GridCast fait toujours mieux : l'erreur baisse de 30 % en moyenne, et jusqu'à 46 % à Boussafou. Ces chiffres viennent d'un test sur six périodes que le modèle n'avait jamais vues.");
    s.addChart(pres.charts.BAR, [
      { name: "Méthode classique (même heure, semaine précédente)", labels: SERIES, values: BASE },
      { name: "GridCast", labels: SERIES, values: GRID },
    ], Object.assign({
      x: 0.6, y: 1.55, w: 9.0, h: 5.25, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60,
      chartColors: ["B9C4BE", HEX.accent1], showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 11, dataLabelColor: HEX.dk1,
      dataLabelFormatCode: "0.0", showLegend: true, legendPos: "t", showTitle: true, title: "Erreur moyenne (MAPE, %) — plus c'est bas, mieux c'est",
      titleFontSize: 14, titleColor: HEX.dk2, valAxisMinVal: 0, valAxisMaxVal: 28, valAxisMajorUnit: 5, catAxisLabelFontSize: 11 }, axis));
    stat(s, 9.95, 1.75, 2.8, 2.2, "−30 %", "d'erreur en moyenne", C.accent1);
    stat(s, 9.95, 4.3, 2.8, 2.2, "7 / 7", "séries améliorées", C.accent1);
    source(s, "reports/metrics.json — backtest sur 6 périodes jamais vues à l'entraînement (MAPE = erreur moyenne en %)");
  }

  // 7 ---------- results: forecast vs reality ----------
  {
    const s = slide("Les résultats", "La prévision suit la réalité heure par heure",
      "Voici, sur trois jours de décembre à Tétouan, la consommation réelle en vert foncé et la prévision faite la veille en orange. Les deux courbes se superposent presque : sur ces 72 heures, l'erreur moyenne n'est que de 1,9 %. Sur toute la période de test, elle est de 3,9 %.");
    s.addChart(pres.charts.LINE, [
      { name: "Consommation réelle", labels: B3.t, values: B3.real },
      { name: "Prévision GridCast (faite la veille)", labels: B3.t, values: B3.pred },
    ], Object.assign({
      x: 0.6, y: 1.55, w: 9.0, h: 5.25, chartColors: [HEX.dk2, HEX.accent2], lineSize: 2.5, lineDataSymbol: "none",
      showLegend: true, legendPos: "t", showTitle: true, title: "Tétouan Quads, 26 – 28 décembre 2017 (MW)", titleFontSize: 14, titleColor: HEX.dk2,
      valAxisMinVal: 15, valAxisMaxVal: 45, valAxisMajorUnit: 5, catAxisLabelFrequency: 12, catAxisLabelFontSize: 11 }, axis));
    stat(s, 9.95, 1.75, 2.8, 2.2, "1,9 %", "d'erreur sur ces 72 h", C.accent1);
    stat(s, 9.95, 4.3, 2.8, 2.2, "3,9 %", "sur toute la période de test", C.accent1);
    source(s, "reports/backtest_predictions.parquet (modèle FLAML) et reports/metrics.json");
  }

  // 8 ---------- reliability: automatic chain ----------
  {
    sect("La fiabilité");
    const s = slide("La fiabilité", "Une chaîne entièrement automatique, de la donnée à l'écran",
      "Tout est automatisé. Les données sont préparées, les modèles entraînés et comparés, puis contrôlés avant d'être mis en service. Ensuite, le système se surveille : chaque jour il vérifie sa propre erreur, et s'il dérive, il se réentraîne seul. Personne n'a besoin d'intervenir.");
    const boxes = [[fa.FaDatabase, "Données", "mesures + météo"], [fa.FaBrain, "Entraînement", "3 familles de modèles"], [fa.FaCheckCircle, "Contrôle", "3 tests obligatoires"],
      [fa.FaServer, "Mise en service", "sans coupure"], [fa.FaMobileAlt, "Application", "web, mobile, tableau"]];
    const bw = 2.05, gap = 0.4, x0 = 0.75, y0 = 2.0;
    for (let i = 0; i < boxes.length; i++) {
      const [Ic, t, d] = boxes[i];
      const x = x0 + i * (bw + gap);
      card(s, x, y0, bw, 2.0, i === 2 ? C.accent2 : C.background2);
      await iconDot(s, Ic, x + bw / 2 - 0.35, y0 + 0.25, 0.7, i === 2 ? C.text2 : C.accent1);
      text(s, t, { x: x + 0.1, y: y0 + 1.05, w: bw - 0.2, h: 0.4, fontSize: 18, bold: true, color: C.text2, align: "center" });
      text(s, d, { x: x + 0.1, y: y0 + 1.45, w: bw - 0.2, h: 0.4, fontSize: 14, color: C.text1, align: "center" });
      if (i < boxes.length - 1) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + bw + 0.07, y: y0 + 0.85, w: gap - 0.14, h: 0.3, fill: { color: HEX.accent5 }, line: { color: HEX.accent5 } });
    }
    // feedback loop
    const loopY = 4.95;
    card(s, 3.2, loopY, 6.9, 1.3, C.background2);
    await iconDot(s, fa.FaSyncAlt, 3.45, loopY + 0.3, 0.7, C.accent3);
    text(s, "Surveillance quotidienne", { x: 4.35, y: loopY + 0.2, w: 5.6, h: 0.45, fontSize: 18, bold: true, color: C.text2 });
    text(s, "si l'erreur dérive : réentraînement automatique", { x: 4.35, y: loopY + 0.68, w: 5.6, h: 0.4, fontSize: 16, color: C.text1 });
    // Application -> surveillance (right), surveillance -> retraining (left)
    const appX = x0 + 4 * (bw + gap) + bw / 2, trainX = x0 + (bw + gap) + bw / 2, dash = { color: HEX.accent3, width: 2, dashType: "dash" };
    s.addShape(pres.shapes.LINE, { x: appX, y: y0 + 2.05, w: 0, h: loopY + 0.65 - y0 - 2.05, line: Object.assign({}, dash) });
    s.addShape(pres.shapes.LINE, { x: 10.1, y: loopY + 0.65, w: appX - 10.1, h: 0, line: Object.assign({ beginArrowType: "triangle" }, dash) });
    s.addShape(pres.shapes.LINE, { x: trainX, y: y0 + 2.05, w: 0, h: loopY - y0 - 2.05, line: Object.assign({ beginArrowType: "triangle" }, dash) });
    source(s, "code du projet : pipeline DVC, registre MLflow, orchestration Prefect, déploiement Kubernetes (dépôt GitHub)");
  }

  // 9 ---------- reliability: heatwave ----------
  {
    const s = slide("La fiabilité", "Face à une canicule, GridCast donne l'alerte tout seul",
      "Nous avons testé le système en simulant une canicule : plus 6 degrés pendant cinq jours, soit 18 % de consommation en plus. L'erreur a dépassé le seuil de sécurité, en rouge, et le système a levé l'alerte de lui-même, puis lancé un réentraînement. Une semaine plus tard, l'erreur était repassée sous le seuil.");
    const labels = ["8 oct. — semaine normale", "22 oct. — après la canicule", "29 oct. — une semaine plus tard"];
    s.addChart(pres.charts.BAR, [{ name: "Erreur sur 7 jours (%)", labels, values: [3.1, 7.9, 5.8] }], Object.assign({
      x: 0.6, y: 1.55, w: 8.2, h: 5.25, barDir: "col", barGapWidthPct: 70, chartColors: [HEX.accent1, HEX.accent3, HEX.accent1],
      showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 14, dataLabelColor: HEX.dk1, dataLabelFormatCode: "0.0\" %\"",
      showLegend: false, showTitle: true, title: "Tétouan Boussafou — erreur glissante (%), seuil d'alerte 6,7 %", titleFontSize: 14, titleColor: HEX.dk2,
      valAxisMinVal: 0, valAxisMaxVal: 10, valAxisMajorUnit: 2, catAxisLabelFontSize: 12 }, axis));
    // threshold line: plot area approx. y(0) = 6.2, y(10) = 2.25 inside this chart frame
    const y67 = 6.2 - (6.7 / 10) * (6.2 - 2.25);
    s.addShape(pres.shapes.LINE, { x: 1.25, y: y67, w: 7.35, h: 0, line: { color: HEX.accent3, width: 2, dashType: "dash" } });
    text(s, "seuil 6,7 %", { x: 7.3, y: y67 - 0.32, w: 1.3, h: 0.3, fontSize: 12, bold: true, color: C.accent3, align: "right" });
    card(s, 9.2, 1.75, 3.5, 1.5);
    text(s, "+6 °C", { x: 9.2, y: 1.85, w: 3.5, h: 0.8, fontSize: 44, bold: true, color: C.accent3, fontFace: THEME.headFontFace, align: "center" });
    text(s, "pendant 5 jours (+18 % de charge)", { x: 9.3, y: 2.65, w: 3.3, h: 0.4, fontSize: 15, align: "center" });
    bullets(s, ["Alerte levée automatiquement", "Réentraînement lancé seul", "Erreur revenue sous le seuil"], 9.3, 3.6, 3.5, 2.6);
    source(s, "reports/simulation_heatwave.json — rejeu d'octobre 2017 avec canicule simulée, contrôles Prefect quotidiens");
  }

  // 10 ---------- reliability: quality gates ----------
  {
    const s = slide("La fiabilité", "Aucun modèle n'est mis en service sans réussir 3 contrôles",
      "Un nouveau modèle ne remplace jamais l'ancien sans preuve. Il doit être plus précis que le modèle en place, battre la méthode classique d'au moins 10 %, et répondre en moins de 100 millisecondes. Sur la capture, le registre garde l'historique de chaque version, et seul le champion est servi. Nos modèles répondent en 6 à 70 millisecondes.");
    img(s, CAP + "/web/mlflow_model_quads.png", 0.6, 1.6, 7.9, 4.94, "Registre MLflow : versions du modèle Tétouan Quads");
    const checks = [["Plus précis", "que le modèle en service"], ["≥ 10 % de gain", "sur la méthode classique"], ["< 100 ms", "pour répondre"]];
    for (let i = 0; i < checks.length; i++) {
      const [t, d] = checks[i];
      const y = 1.75 + i * 1.2;
      await iconDot(s, fa.FaCheck, 8.95, y + 0.05, 0.6, C.accent1);
      text(s, t, { x: 9.75, y, w: 3.1, h: 0.4, fontSize: 20, bold: true, color: C.text2 });
      text(s, d, { x: 9.75, y: y + 0.42, w: 3.1, h: 0.35, fontSize: 15, color: C.accent5 });
    }
    card(s, 8.95, 5.4, 3.8, 1.1);
    text(s, [{ text: "6 à 70 ms", options: { bold: true, color: C.accent1, fontSize: 24, breakLine: true } }, { text: "temps de réponse mesuré", options: { fontSize: 14 } }],
      { x: 8.95, y: 5.45, w: 3.8, h: 1.0, align: "center", valign: "middle" });
    source(s, "reports/gates_report.json et registre MLflow (capture) — latence p95 mesurée sur les 7 modèles");
  }

  // 11 ---------- reliability: zero downtime ----------
  {
    const s = slide("La fiabilité", "Mise à jour en production : zéro coupure",
      "Pendant une mise à jour du modèle en production, nous avons envoyé des requêtes sans arrêt pendant cinq minutes : 3 652 requêtes, zéro erreur. L'ancienne version a répondu jusqu'au bout, puis la nouvelle a pris le relais. Pour l'utilisateur, rien n'est visible.");
    s.addChart(pres.charts.DOUGHNUT, [{ name: "Requêtes", labels: ["servies par l'ancienne version", "servies par la nouvelle version"], values: [1671, 1981] }], Object.assign({
      x: 0.6, y: 1.55, w: 6.4, h: 5.25, holeSize: 58, chartColors: ["B9C4BE", HEX.accent1], showLegend: true, legendPos: "b",
      showValue: true, showPercent: false, dataLabelColor: HEX.dk1, dataLabelFontSize: 14, showTitle: true,
      title: "3 652 requêtes pendant la mise à jour (5 min)", titleFontSize: 14, titleColor: HEX.dk2 }, axis));
    stat(s, 7.5, 1.75, 2.45, 2.2, "0", "erreur", C.accent1);
    stat(s, 10.25, 1.75, 2.45, 2.2, "100 %", "de réussite", C.accent1);
    bullets(s, ["Ancienne et nouvelle version tournent ensemble", "Bascule progressive, sans interruption", "Retour arrière automatique si problème"], 7.6, 4.4, 5.2, 2.2);
    source(s, "reports/load_test_rolling_update.json — test de charge pendant une mise à jour Kubernetes (2 répliques)");
  }

  // 12 ---------- everywhere ----------
  {
    const s = slide("La fiabilité", "Accessible partout : mobile, web et tableau de bord",
      "La prévision arrive là où l'on en a besoin : une application Android, la même application dans le navigateur, et un tableau de bord qui signale les pics. Voici l'application Android, sur un vrai téléphone émulé, avec la courbe du lendemain.");
    s.addImage({ path: CAP + "/android/forecast.png", x: 1.2, y: 1.55, w: 2.38, h: 5.28, altText: "Application Android GridCast : prévision" });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 1.2, y: 1.55, w: 2.38, h: 5.28, rectRadius: 0.1, fill: { type: "none" }, line: { color: HEX.dk1, width: 2 } });
    const ch = [[fa.FaMobileAlt, "Application Android", "la prévision dans la poche"], [fa.FaGlobe, "Application web", "même interface, dans le navigateur"], [fa.FaBell, "Tableau de bord", "alerte quand un pic approche"]];
    for (let i = 0; i < ch.length; i++) {
      const [Ic, t, d] = ch[i];
      const y = 2.0 + i * 1.45;
      await iconDot(s, Ic, 4.6, y, 0.75, i === 0 ? C.accent2 : C.accent1, i === 0 ? HEX.dk2 : HEX.lt1);
      text(s, t, { x: 5.6, y: y - 0.02, w: 6.5, h: 0.45, fontSize: 22, bold: true, color: C.text2 });
      text(s, d, { x: 5.6, y: y + 0.42, w: 6.5, h: 0.4, fontSize: 17, color: C.accent5 });
    }
    source(s, "capture de l'application Android GridCast (Flutter), prévision réelle servie par l'API");
  }

  // 13 ---------- key figures ----------
  {
    const s = slide("La fiabilité", "GridCast en quatre chiffres",
      "Pour résumer en quatre chiffres : 7 % d'erreur moyenne sur sept séries, 30 % de mieux que la méthode classique, une réponse en moins de 70 millisecondes, et 49 tests automatiques qui vérifient le code à chaque modification.");
    const st = [["7 %", "d'erreur moyenne sur 7 séries", "reports/metrics.json"], ["−30 %", "d'erreur vs méthode classique", "reports/metrics.json"],
      ["< 70 ms", "pour prévoir les 24 h du lendemain", "reports/gates_report.json"], ["49", "tests automatiques réussis", "pytest (tests/)"]];
    st.forEach(([v, l, src], i) => {
      const x = 0.6 + (i % 2) * 6.15, y = 1.7 + Math.floor(i / 2) * 2.55;
      card(s, x, y, 5.9, 2.25);
      text(s, v, { x: x + 0.3, y: y + 0.3, w: 3.0, h: 1.6, fontSize: 50, bold: true, color: C.accent1, fontFace: THEME.headFontFace, valign: "middle" });
      text(s, l, { x: x + 3.35, y: y + 0.45, w: 2.4, h: 1.0, fontSize: 20, bold: true, color: C.text2, valign: "middle" });
      text(s, src, { x: x + 3.35, y: y + 1.5, w: 2.4, h: 0.35, fontSize: 12, italic: true, color: C.accent5 });
    });
    source(s, "fichiers de résultats du dépôt GitHub du projet (dossier reports/)");
  }

  // 14 ---------- conclusion ----------
  {
    sect("Conclusion");
    const s = slide("Conclusion", "Pourquoi miser sur GridCast",
      "GridCast est précis, il est autonome, et il est prêt à être déployé. La prochaine étape est simple : le brancher sur les compteurs en temps réel d'un distributeur, puis l'étendre à d'autres villes du Maroc. Le système est déjà conçu pour cela.");
    const pts = [[fa.FaBullseye, "Précis", "jusqu'à 46 % d'erreur en moins"], [fa.FaRobot, "Autonome", "se surveille et se réentraîne seul"], [fa.FaRocket, "Prêt", "déployé sans coupure, sur 3 interfaces"]];
    for (let i = 0; i < pts.length; i++) {
      const [Ic, t, d] = pts[i];
      const x = 0.6 + i * 4.1;
      card(s, x, 1.7, 3.8, 2.6);
      await iconDot(s, Ic, x + 1.5, 1.95, 0.8, C.accent1);
      text(s, t, { x: x + 0.2, y: 2.95, w: 3.4, h: 0.5, fontSize: 26, bold: true, color: C.text2, align: "center" });
      text(s, d, { x: x + 0.2, y: 3.5, w: 3.4, h: 0.6, fontSize: 16, align: "center" });
    }
    text(s, "Prochaines étapes", { x: 0.6, y: 4.7, w: 6, h: 0.45, fontSize: 22, bold: true, color: C.accent1 });
    bullets(s, ["Brancher GridCast sur les compteurs d'un distributeur, en temps réel", "Étendre la prévision à d'autres villes du Maroc"], 0.6, 5.25, 12, 1.4, 20);
    source(s, "synthèse des résultats présentés (reports/ du dépôt GitHub)");
  }

  // 15 ---------- sources ----------
  {
    const s = slide("Conclusion", "Sources",
      "Toutes les données utilisées sont publiques, et chaque chiffre de cette présentation provient d'un fichier de résultats du projet, consultable sur GitHub.");
    const rows = [
      ["Données", "UCI 849 — Power Consumption of Tetouan City (CC BY 4.0)"],
      ["", "UCI 1158 — High-Resolution Load Dataset from Smart Meters Across Various Cities in Morocco (CC BY 4.0)"],
      ["", "Open-Meteo — archive météo horaire (CC BY 4.0)"],
      ["Résultats", "reports/metrics.json · backtest_predictions.parquet · gates_report.json"],
      ["", "reports/simulation_heatwave.json · load_test_rolling_update.json · data_quality.json"],
      ["Code", "github.com/Aymanhamm/gridcast-maroc"],
    ];
    s.addTable(rows.map(([a, b]) => [{ text: a, options: { bold: true, color: HEX.accent1 } }, { text: b }]), {
      x: 0.6, y: 1.7, w: 12.1, colW: [2.0, 10.1], fontSize: 16, color: HEX.dk1, fontFace: "Calibri", rowH: 0.62, valign: "middle",
      border: { type: "solid", pt: 0.5, color: "D5DED9" },
    });
  }

  // 16 ---------- thanks ----------
  {
    const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Conclusion" });
    s.addText("Merci de votre attention", { placeholder: "title" });
    s.addText("Questions ?", { placeholder: "body" });
    await iconDot(s, fa.FaBolt, 0.8, 1.0, 0.8, C.accent2, HEX.dk2);
    text(s, "github.com/Aymanhamm/gridcast-maroc", { x: 0.8, y: 5.6, w: 11, h: 0.4, fontSize: 18, color: C.background2 });
    s.addNotes("Merci de votre attention. Je suis prêt à répondre à vos questions, et je peux faire une démonstration en direct de l'application.");
  }

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("written", OUT);
})();
