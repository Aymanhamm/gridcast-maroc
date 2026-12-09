"""Load test of the forecasting API, used to show zero downtime during a rolling update or a rollback.

    python scripts/load_test.py                                  # params.yaml > load_test, kubernetes.base_url
    python scripts/load_test.py --duration 90 --concurrency 8 --url http://127.0.0.1:8000 --out reports/load_test.json

N workers loop on GET /forecast (round-robin over params.yaml > load_test.requests) for `duration` seconds.
Every 5 s a line shows the throughput, errors and which release / pods answered (headers X-Gridcast-Image and
X-Served-By). The summary gives status codes, p50/p95/p99 latency and the split per release and per pod.
Exit code 1 if the error rate is above --max-error-pct (default 0: any failed request fails the test).
API key: --key, else env GRIDCAST_API_KEY, else .secrets/demo_api_key.txt.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import httpx
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gridcast.config import load_params  # noqa: E402


def api_key(cli: str | None) -> str:
    if cli:
        return cli
    if os.environ.get("GRIDCAST_API_KEY"):
        return os.environ["GRIDCAST_API_KEY"]
    f = ROOT / ".secrets" / "demo_api_key.txt"
    if f.exists():
        return f.read_text(encoding="utf-8").strip()
    sys.exit("no API key: pass --key, set GRIDCAST_API_KEY or create .secrets/demo_api_key.txt")


class Recorder:
    def __init__(self):
        self.lock = threading.Lock()
        self.rows: list[tuple[float, str, float, str, str]] = []   # t, status, latency_s, image, pod

    def add(self, *row):
        with self.lock:
            self.rows.append(row)

    def since(self, t0: float):
        with self.lock:
            return [r for r in self.rows if r[0] >= t0]


def worker(i: int, client: httpx.Client, queries: list[dict], key: str, stop: threading.Event, rec: Recorder):
    n = i
    while not stop.is_set():
        q = queries[n % len(queries)]
        n += 1
        t = time.perf_counter()
        try:
            r = client.get("/forecast", params=q, headers={"X-API-Key": key})
            status = str(r.status_code)
            image, pod = r.headers.get("X-Gridcast-Image", "?"), r.headers.get("X-Served-By", "?")
        except httpx.HTTPError as exc:
            status, image, pod = f"error:{type(exc).__name__}", "-", "-"
        rec.add(time.time(), status, time.perf_counter() - t, image, pod)


def fmt_counts(c: Counter) -> str:
    return ", ".join(f"{k}={v}" for k, v in sorted(c.items())) or "-"


def main() -> int:
    p = load_params()
    lt, k8s = p["load_test"], p["kubernetes"]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default=k8s["base_url"])
    ap.add_argument("--duration", type=float, default=lt["duration_s"])
    ap.add_argument("--concurrency", type=int, default=lt["concurrency"])
    ap.add_argument("--key")
    ap.add_argument("--max-error-pct", type=float, default=0.0)
    ap.add_argument("--out", help="write the JSON summary to this file")
    a = ap.parse_args()

    key = api_key(a.key)
    rec, stop = Recorder(), threading.Event()
    print(f"load test: {a.url}/forecast, {a.concurrency} workers, {a.duration:.0f} s", flush=True)
    # one client (keep-alive connection) per worker: the Service spreads the connections over the pods
    clients = [httpx.Client(base_url=a.url, timeout=lt["timeout_s"]) for _ in range(a.concurrency)]
    threads = [threading.Thread(target=worker, args=(i, c, lt["requests"], key, stop, rec), daemon=True)
               for i, c in enumerate(clients)]
    start = time.time()
    for t in threads:
        t.start()
    last = start
    try:
        while time.time() - start < a.duration:
            time.sleep(min(5, max(0.1, a.duration - (time.time() - start))))
            rows = rec.since(last)
            last = time.time()
            st = Counter(r[1] for r in rows)
            errs = sum(v for k, v in st.items() if not k.startswith("2"))
            print(f"[{last - start:5.0f}s] {len(rows) / 5:6.1f} req/s  errors={errs:<3} "
                  f"status: {fmt_counts(st)} | release: {fmt_counts(Counter(r[3] for r in rows))} | "
                  f"pods: {len({r[4] for r in rows})}", flush=True)
    except KeyboardInterrupt:
        print("interrupted", flush=True)
    stop.set()
    for t in threads:
        t.join(timeout=lt["timeout_s"] + 1)
    for c in clients:
        c.close()

    rows = rec.since(0)
    elapsed = time.time() - start
    status = Counter(r[1] for r in rows)
    ok_lat = np.array([r[2] for r in rows if r[1] == "200"]) * 1000
    errors = sum(v for k, v in status.items() if k != "200")
    summary = {
        "url": a.url, "started_at": datetime.fromtimestamp(start, timezone.utc).isoformat(timespec="seconds"),
        "duration_s": round(elapsed, 1), "concurrency": a.concurrency, "requests": len(rows),
        "throughput_rps": round(len(rows) / elapsed, 1) if elapsed else 0.0,
        "status": dict(status), "errors": errors,
        "error_pct": round(100 * errors / len(rows), 3) if rows else 100.0,
        "latency_ms": ({q: round(float(np.percentile(ok_lat, int(q[1:]))), 1) for q in ("p50", "p95", "p99")}
                       | {"max": round(float(ok_lat.max()), 1)}) if ok_lat.size else {},
        "by_release": dict(Counter(r[3] for r in rows)),
        "by_pod": dict(Counter(r[4] for r in rows)),
    }
    print("\n" + json.dumps(summary, indent=2), flush=True)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(summary, indent=2), encoding="utf-8", newline="\n")
    failed = not rows or summary["error_pct"] > a.max_error_pct
    print(f"\nRESULT: {'FAIL' if failed else 'PASS'} - {errors} failed request(s) out of {len(rows)} "
          f"(max allowed {a.max_error_pct}%)", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
