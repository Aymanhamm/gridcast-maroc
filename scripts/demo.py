"""Demo script: the 8 timed steps of the oral demo (guide 10), one at a time.

    python scripts/demo.py --list          # steps, timing budget, what to show
    python scripts/demo.py 4               # run the commands of step 4, then print what to show
    python scripts/demo.py 4 --dry-run     # print the commands only

Each step runs the same commands as the guide (make targets), stops at the first failure and prints the elapsed
time against the step's budget. The manual parts (UIs, emulator, Node-RED) are printed, not simulated.
Budgets: params.yaml > demo.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gridcast.config import load_params  # noqa: E402

KEY = "(Get-Content .secrets\\demo_api_key.txt -Raw).Trim()"

STEPS = {
    1: ("Pipeline de données et d'entraînement reproductible (DVC)",
        [".venv\\Scripts\\python.exe -m dvc status", ".venv\\Scripts\\python.exe -m dvc dag"],
        "dvc.yaml et le DAG ; dvc status : seul « train » est à refaire, car le rejeu a avancé train.cutoff "
        "(de nouvelles données sont arrivées) ; données et features inchangées = rien d'autre ne serait recalculé."),
    2: ("Orchestration Prefect et runs MLflow",
        ["make drift"],
        "Flow drift_check en direct : « No drift detected » après la semaine normale. Prefect UI http://localhost:4200 : "
        "le run « retrain » de la préparation (≈ 20 min) et ses tâches ; MLflow http://localhost:5000 : runs, registre, "
        "@champion du bootstrap."),
    3: ("Prévision : Swagger puis Flutter",
        ["curl.exe -s http://localhost:8000/ready",
         f"curl.exe -s -H \"X-API-Key: $({KEY})\" \"http://localhost:8000/forecast?city=tetouan&zone=quads\""],
        "Swagger http://localhost:8000/docs (Authorize avec la clé) ; puis l'app Flutter sur l'émulateur (guide 08), "
        "même série : valeurs identiques, version du modèle affichée."),
    4: ("Vague de chaleur simulée et alerte de dérive",
        ["make sim-heatwave", "make drift"],
        "Sortie du simulateur (+°C, +% de charge) ; drift_check : MAPE glissante > seuil → « DRIFT » "
        "et reports/drift_report.json."),
    5: ("Réentraînement et quality gates",
        ["make retrain", "make sim-status"],
        "Gates : challenger vs champion (MAPE, gain sur la référence, latence) ; promotion de @champion si tout passe "
        "(MLflow : historique d'alias)."),
    6: ("Rolling update sans erreur (Kubernetes)",
        ["make k8s-status",
         "$lt = Start-Process make -ArgumentList 'load-test','DURATION=150' -NoNewWindow -PassThru; "
         "Start-Sleep 10; make k8s-release TAG=v2; $lt.WaitForExit(); exit $lt.ExitCode"],
        "Le test de charge : 0 erreur, réponses v1 puis v2 ; kubectl get pods -w dans une 2e fenêtre."),
    7: ("Image cassée puis rollback",
        ["make k8s-broken", "make k8s-rollback", "make k8s-status"],
        "Le pod « broken » jamais prêt (readiness), les anciens pods servent toujours ; rollback → révision précédente."),
    8: ("Alerte de pic Node-RED",
        [],
        "Node-RED http://127.0.0.1:1880 : clic sur « inject » → ALERTE pic dans Debug ; tableau de bord /ui (guide 07)."),
}


def run(cmd: str) -> int:
    print(f"\n$ {cmd}", flush=True)
    shell = ["powershell", "-NoProfile", "-Command", cmd] if sys.platform == "win32" else ["bash", "-c", cmd]
    return subprocess.call(shell, cwd=ROOT)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", nargs="?", type=int, choices=sorted(STEPS))
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # accents and arrows on the Windows console
    budgets = load_params()["demo"]["budget_min"]

    if a.list or a.step is None:
        total = 0
        for n, (title, cmds, show) in STEPS.items():
            total += budgets[n]
            print(f"{n}. [{budgets[n]:>2} min] {title}")
            for c in cmds:
                print(f"       $ {c}")
            print(f"       → {show}")
        print(f"\nTotal : {total} min")
        return 0

    title, cmds, show = STEPS[a.step]
    print(f"=== Étape {a.step} — {title} (budget {budgets[a.step]} min)")
    t0 = time.monotonic()
    for c in cmds:
        if a.dry_run:
            print(f"$ {c}")
        elif (rc := run(c)) != 0:
            print(f"\n✗ échec (code {rc}) : {c}")
            return rc
    minutes = (time.monotonic() - t0) / 60
    print(f"\n→ À montrer : {show}")
    if not a.dry_run:
        flag = "OK" if minutes <= budgets[a.step] else "DÉPASSÉ"
        print(f"⏱ {minutes:.1f} min / {budgets[a.step]} min ({flag})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
