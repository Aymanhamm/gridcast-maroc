"""Print the measured results of the demo (drift, quality gates, load tests) from reports/*.json.

Usage: python scripts/proofs.py
Shows, in one screen, the evidence produced by demo steps 4 to 7 without re-running them.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"


def load(name: str) -> dict | None:
    path = REPORTS / name
    if not path.exists():
        print(f"  (absent : reports/{name})")
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def drift() -> None:
    print("Étape 4 · Canicule simulée et dérive (reports/simulation_heatwave.json)")
    sim = load("simulation_heatwave.json")
    if not sim:
        return
    for check in sim.get("drift_checks", []):
        print(f"  {check['clock']}  {check['after']}")
        for series, (mape, threshold, drifted) in check["series"].items():
            flag = "DÉRIVE" if drifted else "ok"
            print(f"    {series:<19} MAPE 7 j {mape:5.2f} %   seuil {threshold:5.2f} %   {flag}")


def gates() -> None:
    print("Étape 5 · Quality gates (reports/gates_report.json)")
    report = load("gates_report.json")
    if not report:
        return
    for series, res in report["series"].items():
        checks = {c["name"]: c for c in res["checks"]}
        mape = checks["mape_better_than_champion"]
        gain = checks["gain_vs_baseline"]["value"]
        p95 = checks["latency_p95_ms"]["value"]
        decision = "PROMU" if res["passed"] else "refusé (champion gardé)"
        print(f"  {series:<19} v{res['challenger_version']} {res['challenger_model']:<6}"
              f" MAPE {mape['value']:5.2f} vs {mape['threshold']:5.2f}   gain {gain:4.1f} %"
              f"   p95 {p95:5.1f} ms   {decision}")


def load_tests() -> None:
    print("Étapes 6-7 · Kubernetes sous charge (reports/load_test_*.json)")
    for name, label in (("load_test_rolling_update.json", "rolling update v1 → v2"),
                        ("load_test_broken_rollback.json", "image cassée + rollback")):
        res = load(name)
        if not res:
            continue
        releases = ", ".join(f"{k} {v}" for k, v in res.get("by_release", {}).items())
        print(f"  {label:<24} {res['requests']} requêtes   {res['errors']} erreur   réponses : {releases}")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    drift()
    print()
    gates()
    print()
    load_tests()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
