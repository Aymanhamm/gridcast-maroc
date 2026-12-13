"""Build the Orange exploration workflow of guide 02 with Orange's own engine, run it on the project data,
save the widget screenshots and the workflow file.

Run with Orange's Python (Orange 3.41):
    C:\\Users\\<you>\\AppData\\Local\\Programs\\Orange\\python.exe orange\\build_workflow.py

Outputs: orange/gridcast_features.tab (data with Orange roles), orange/eda_gridcast.ows (opens in Orange),
docs/captures/02_orange/*.png. The widgets are the real Orange widgets connected exactly as in the guide;
the script only replaces the mouse clicks.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd
from AnyQt.QtCore import QRectF, Qt
from AnyQt.QtGui import QColor, QImage, QPainter
from AnyQt.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parents[1]
DATA_CSV = ROOT / "data" / "processed" / "features.csv"
TAB = ROOT / "orange" / "gridcast_features.tab"
OWS = ROOT / "orange" / "eda_gridcast.ows"
CAP = ROOT / "docs" / "captures" / "02_orange"
SERIES = "tetouan-quads"
DAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def write_tab() -> None:
    """features.csv -> Orange .tab with types and roles (load = target, timestamp = meta)."""
    df = pd.read_csv(DATA_CSV)
    df["dayofweek"] = df["dayofweek"].map(lambda d: DAYS[int(d)])
    for c in ("hour",):
        df[c] = df[c].astype(int).astype(str)
    for c in ("is_weekend", "is_holiday", "is_ramadan"):
        df[c] = df[c].astype(int).astype(str)
    cols = ["series_id", "load_lag_24", "load_lag_168", "load_roll24_lag24", "hour", "dayofweek", "month",
            "is_weekend", "is_holiday", "is_ramadan", "temperature", "humidity", "wind_speed", "load", "timestamp"]
    df = df[cols]
    types = {"series_id": " ".join(sorted(df.series_id.unique())), "hour": " ".join(str(h) for h in range(24)),
             "dayofweek": " ".join(DAYS), "is_weekend": "0 1", "is_holiday": "0 1", "is_ramadan": "0 1",
             "timestamp": "string"}
    header = ["\t".join(cols),
              "\t".join(types.get(c, "continuous") for c in cols),
              "\t".join("class" if c == "load" else "meta" if c == "timestamp" else "" for c in cols)]
    TAB.write_text("\n".join(header) + "\n" + df.to_csv(sep="\t", header=False, index=False, lineterminator="\n"),
                   encoding="utf-8")


def pump(app: QApplication, seconds: float) -> None:
    end = time.time() + seconds
    while time.time() < end:
        app.processEvents()
        time.sleep(0.02)


def main() -> int:
    write_tab()
    CAP.mkdir(parents=True, exist_ok=True)
    app = QApplication.instance() or QApplication(sys.argv)

    from orangecanvas.registry import WidgetRegistry
    from orangecanvas.registry.qt import QtWidgetRegistry
    from orangecanvas.scheme.readwrite import scheme_to_ows_stream
    from orangewidget.workflow.discovery import WidgetDiscovery
    from orangewidget.workflow.widgetsscheme import WidgetsScheme
    from Orange.canvas import config

    cfg = config.Config()
    import orangecanvas.config
    orangecanvas.config.set_default(cfg)
    reg = WidgetRegistry()
    WidgetDiscovery(reg).run(cfg.widgets_entry_points())
    qreg = QtWidgetRegistry(reg)

    scheme = WidgetsScheme()
    scheme.title = "GridCast Maroc - exploration (guide 02)"
    scheme.signal_manager.start()

    def node(qualified: str, title: str, x: int, y: int):
        n = scheme.new_node(reg.widget(qualified), title=title, position=(x, y))
        return n, scheme.widget_for_node(n)

    def link(a, out, b, inp):
        scheme.new_link(a, out, b, inp)

    W = "Orange.widgets."
    n_file, w_file = node(W + "data.owfile.OWFile", "File", 60, 300)
    n_sel, w_sel = node(W + "data.owselectrows.OWSelectRows", f"Select Rows - {SERIES}", 220, 300)
    n_table, _ = node(W + "data.owtable.OWTable", "Data Table", 420, 40)
    n_stats, w_stats = node(W + "data.owfeaturestatistics.OWFeatureStatistics", "Column Statistics", 420, 130)
    n_dist, w_dist = node(W + "visualize.owdistributions.OWDistributions", "Distributions", 420, 220)
    n_sc_t, w_sc_t = node(W + "visualize.owscatterplot.OWScatterPlot", "Scatter Plot - température", 420, 310)
    n_sc_l, w_sc_l = node(W + "visualize.owscatterplot.OWScatterPlot", "Scatter Plot - veille", 420, 400)
    n_pivot, w_pivot = node(W + "data.owpivot.OWPivot", "Pivot Table", 420, 490)
    n_line, w_line = node(W + "visualize.owlineplot.OWLinePlot", "Line Plot - profil horaire", 600, 490)
    n_corr, w_corr = node(W + "data.owcorrelations.OWCorrelations", "Correlations", 420, 580)
    n_train, w_train = node(W + "data.owselectrows.OWSelectRows", "Train (janv.-sept.)", 420, 700)
    n_test, w_test = node(W + "data.owselectrows.OWSelectRows", "Test (oct.-déc.)", 420, 800)
    n_lr, w_lr = node(W + "model.owlinearregression.OWLinearRegression", "Linear Regression", 600, 640)
    n_rf, w_rf = node(W + "model.owrandomforest.OWRandomForest", "Random Forest", 600, 740)
    n_knn, w_knn = node(W + "model.owknn.OWKNNLearner", "kNN", 600, 840)
    n_ts, w_ts = node(W + "evaluate.owtestandscore.OWTestAndScore", "Test and Score", 800, 750)

    link(n_file, "Data", n_sel, "Data")
    for n in (n_table, n_stats, n_dist, n_sc_t, n_sc_l, n_pivot, n_corr, n_train, n_test):
        link(n_sel, "Matching Data", n, "Data")
    link(n_pivot, "Pivot Table", n_line, "Data")
    link(n_train, "Matching Data", n_ts, "Data")
    link(n_test, "Matching Data", n_ts, "Test Data")
    for n in (n_lr, n_rf, n_knn):
        link(n, "Learner", n_ts, "Learner")

    # learner parameters of the guide
    w_rf.n_estimators = 100
    w_rf.apply()
    w_knn.n_neighbors, w_knn.metric_index, w_knn.weight_index = 10, 0, 1
    w_knn.apply()

    # load the data
    w_file.add_path(str(TAB))
    w_file.source = w_file.LOCAL_FILE
    w_file.load_data()
    pump(app, 3)
    data = w_file.data
    print("loaded", len(data), "rows")

    # Select Rows: one series (units differ between series)
    sid = data.domain["series_id"]
    w_sel.remove_all()
    w_sel.add_row(sid, 0, [sid.values.index(SERIES) + 1])
    w_sel.conditions_changed()
    w_sel.commit.now()
    pump(app, 3)
    sm = scheme.signal_manager
    print("DEBUG sel.data", None if w_sel.data is None else len(w_sel.data), "state", sm.state(), sm.runtime_state(),
          "links", len(scheme.links), "pending", sm.pending_nodes() if hasattr(sm, "pending_nodes") else "?")
    print("DEBUG conditions", w_sel.conditions, "stats data", getattr(w_stats, "data", None) is not None)
    for _ in range(100):
        if w_train.data is not None and w_test.data is not None:
            break
        pump(app, 0.2)
    print("quads rows", len(w_train.data))
    w_train.remove_all(); w_test.remove_all()
    w_train.add_row(w_train.data.domain["month"], 3, ["9"]); w_train.conditions_changed(); w_train.commit.now()
    w_test.add_row(w_test.data.domain["month"], 5, ["10"]); w_test.conditions_changed(); w_test.commit.now()
    pump(app, 3)

    # plots
    d = data.domain
    w_dist.var = d["load"]; w_dist.cvar = d["is_weekend"]; w_dist.stacked_columns = True
    w_dist._on_var_changed() if hasattr(w_dist, "_on_var_changed") else None
    w_dist.replot()
    for w, x in ((w_sc_t, "temperature"), (w_sc_l, "load_lag_24")):
        w.attr_x, w.attr_y, w.attr_color = d[x], d["load"], d["hour"]
        w.attr_changed()
    w_pivot.row_feature, w_pivot.col_feature, w_pivot.val_feature = d["dayofweek"], d["hour"], d["load"]
    from Orange.widgets.data.owpivot import Pivot
    w_pivot.sel_agg_functions = {Pivot.Mean.value}
    w_pivot._invalidate() if hasattr(w_pivot, "_invalidate") else None
    w_pivot.commit.now()
    pump(app, 4)
    w_corr.correlation_type = 0
    from Orange.widgets.evaluate.owtestandscore import OWTestAndScore
    w_ts.resampling = OWTestAndScore.TestOnTest
    w_ts.score_table.show_score_hints["MAPE"] = True
    w_ts._param_changed()
    # Test and Score runs in a thread: wait for it
    for _ in range(600):
        pump(app, 0.5)
        if not w_ts.isBlocking() and w_ts.score_table.model.rowCount() >= 3:
            break
    pump(app, 3)
    for _ in range(100):
        if w_line.data is not None:
            break
        pump(app, 0.2)
    if w_line.data is not None and w_line.group_var is None:
        w_line.group_var = w_line.data.domain["dayofweek"] if "dayofweek" in w_line.data.domain else None
    w_line.show_profiles = True
    if hasattr(w_line, "setup_plot"):
        w_line.setup_plot()
    pump(app, 2)

    # screenshots
    def shot(w, name, size=(1440, 900)):
        w.resize(*size)
        w.show()
        pump(app, 2.5)
        w.grab().save(str(CAP / name))
        print("saved", name)

    shot(w_stats, "02_column_statistics.png")
    shot(w_dist, "03_distributions_weekend.png")
    w_dist.cvar = d["is_ramadan"]; w_dist.replot(); shot(w_dist, "04_distributions_ramadan.png")
    shot(w_sc_t, "05_scatter_temperature.png")
    shot(w_sc_l, "06_scatter_lag24.png")
    shot(w_line, "07_profil_horaire.png")
    shot(w_corr, "08_correlations.png")
    w_ts.score_table.view.resizeColumnsToContents()
    shot(w_ts, "09_test_and_score.png", (1440, 700))

    # workflow canvas
    from orangecanvas.canvas.scene import CanvasScene
    scene = CanvasScene()
    scene.set_registry(qreg)
    scene.set_scheme(scheme)
    pump(app, 1)
    rect = scene.itemsBoundingRect().adjusted(-40, -40, 40, 40)
    scale = 1440 / rect.width()
    img = QImage(int(rect.width() * scale), int(rect.height() * scale), QImage.Format_ARGB32)
    img.fill(QColor("white"))
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    scene.render(p, QRectF(0, 0, img.width(), img.height()), rect)
    p.end()
    img.save(str(CAP / "01_workflow.png"))
    print("saved 01_workflow.png")

    # scores as text (for the slides and the report)
    model = w_ts.score_table.model
    heads = [model.horizontalHeaderItem(c).text() for c in range(model.columnCount())]
    for r in range(model.rowCount()):
        print("SCORE", {heads[c]: model.item(r, c).data(Qt.DisplayRole) for c in range(model.columnCount())})

    scheme.sync_node_properties()
    with open(OWS, "wb") as f:
        scheme_to_ows_stream(scheme, f, pretty=True, pickle_fallback=True)
    print("saved", OWS)
    return 0


if __name__ == "__main__":
    sys.exit(main())
