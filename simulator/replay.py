"""Production replay of 2017 (Tetouan), week by week, with an optional heatwave.

The champions are trained on data before `simulator.start` (train.cutoff); the following weeks "arrive" one at a
time in the live store, as if the meters sent them in production:

    data/live/hourly.parquet    load + weather up to the replay clock, + the next day's weather (load empty)
                                -> read by the API (/forecast without date = the replay's tomorrow)
    data/live/features.parquet  features of the observed hours -> read by the drift_check flow
    data/live/state.json        replay clock, heatwave, history of the steps

Every step also moves train.cutoff in params.yaml to the clock (the new data has arrived), so the next retrain
uses it. --heatwave adds +delta_c degC on the heatwave days and the matching load increase: load x (1 + s x delta_c),
s = pct_per_c (% per degC) being a scenario hypothesis. `init` writes to state.json what the data before `start`
say about it (summer-wide slope and day-to-day anomaly slope), for the report.

    python simulator/replay.py init                 # live store at start, train.cutoff = start
    make retrain FORCE=1                            # champions' successors trained before start
    python simulator/replay.py bootstrap            # @champion = those models (production day 1)
    python simulator/replay.py step                 # one more week
    python simulator/replay.py step --weeks 2 --heatwave [--heatwave-delta 8 --heatwave-start 2017-10-16 --heatwave-days 5]
    python simulator/replay.py status
    python simulator/replay.py reset                # remove the live store, clear train.cutoff

Settings: params.yaml > simulator.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gridcast.config import load_params, project_path  # noqa: E402
from gridcast.features.build import TARGET, build_features  # noqa: E402

log = logging.getLogger("gridcast.simulator")


# ---------------------------------------------------------------- pure functions (unit-tested)

def sensitivity_diagnostics(hist: pd.DataFrame, before: pd.Timestamp, hot_day_c: float) -> dict:
    """What the data before `before` say about load vs temperature on hot days (daily means, % per degC).

    seasonal: slope of load on temperature across hot days (mixes heat with the season, e.g. tourism);
    anomaly:  slope of the day-to-day anomalies (deviation from the centred 31-day mean), i.e. the short-term effect.
    """
    d = hist[hist.index < before][[TARGET, "temperature"]].resample("D").mean().dropna()
    hot = d[d.temperature > hot_day_c]
    out = {"hot_days": int(len(hot)), "seasonal_pct_per_c": None, "anomaly_pct_per_c": None}
    if len(hot) < 10:
        return out
    out["seasonal_pct_per_c"] = round(float(100 * np.polyfit(hot.temperature, hot[TARGET], 1)[0]
                                            / hot[TARGET].mean()), 3)
    base = d.rolling(31, center=True, min_periods=15).mean()
    a = (d - base).dropna()
    a = a[d.loc[a.index, "temperature"] > hot_day_c]
    if len(a) >= 10:
        rel = 100 * a[TARGET] / base.loc[a.index, TARGET]
        out["anomaly_pct_per_c"] = round(float(np.polyfit(a.temperature, rel, 1)[0]), 3)
    return out


def apply_heatwave(rows: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp, delta_c: float,
                   pct_per_c: float) -> pd.DataFrame:
    """+delta_c degC and load x (1 + pct_per_c/100 x delta_c) on [start, end). `rows` indexed by timestamp."""
    out = rows.copy()
    hot = (out.index >= start) & (out.index < end)
    out.loc[hot, "temperature"] = out.loc[hot, "temperature"] + delta_c
    out.loc[hot, TARGET] = out.loc[hot, TARGET] * (1 + pct_per_c / 100 * delta_c)
    return out


def live_series(source: pd.DataFrame, clock: pd.Timestamp, heatwave: dict | None) -> pd.DataFrame:
    """One series as seen in production at `clock`: observed hours < clock, + next day's weather (no load)."""
    s = source[source.index < clock + pd.to_timedelta(1, unit="D")].copy()
    s.loc[s.index >= clock, TARGET] = np.nan            # tomorrow: weather forecast only
    if heatwave:
        s = apply_heatwave(s, pd.Timestamp(heatwave["start"]), pd.Timestamp(heatwave["end"]),
                           heatwave["delta_c"], heatwave["pct_per_c"])
    return s


def set_cutoff_text(params_text: str, cutoff: dict[str, str]) -> str:
    """Replace the `cutoff:` line of the train section, keeping every comment of params.yaml."""
    value = "{" + ", ".join(f'{k}: "{v}"' for k, v in cutoff.items()) + "}" if cutoff else "{}"
    new, n = re.subn(r"(?m)^(  cutoff: ).*$", lambda m: m.group(1) + value, params_text, count=1)
    if n != 1:
        raise ValueError("no `  cutoff:` line found in params.yaml (train section)")
    return new


# ---------------------------------------------------------------- live store

class Replay:
    def __init__(self, params: dict):
        self.params = params
        self.cfg = params["simulator"]
        self.dir = project_path(self.cfg["live_dir"])
        self.state_file = self.dir / "state.json"

    # -- io
    def source(self) -> pd.DataFrame:
        return pd.read_parquet(project_path(self.params["serving"]["history_fallback"]))

    def state(self) -> dict:
        if not self.state_file.exists():
            sys.exit("no replay running: python simulator/replay.py init")
        return json.loads(self.state_file.read_text(encoding="utf-8"))

    def _write(self, hourly: pd.DataFrame, state: dict) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        for name, df in (("hourly.parquet", hourly), ("features.parquet", build_features(
                hourly[hourly.series_id.isin(self.cfg["series"])], self.params))):
            tmp = self.dir / f".{name}.tmp"
            df.to_parquet(tmp, index=False)
            os.replace(tmp, self.dir / name)             # atomic: the API never reads a half-written file
        self.state_file.write_text(json.dumps(state, indent=2), encoding="utf-8", newline="\n")
        self._set_cutoff({sid: state["clock"][:10] for sid in self.cfg["series"]})

    def _set_cutoff(self, cutoff: dict[str, str]) -> None:
        p = ROOT / "params.yaml"
        p.write_text(set_cutoff_text(p.read_text(encoding="utf-8"), cutoff), encoding="utf-8", newline="\n")
        log.info("params.yaml train.cutoff = %s", cutoff or "{}")

    def build(self, clock: pd.Timestamp, heatwave: dict | None) -> pd.DataFrame:
        src = self.source()
        parts = [src[~src.series_id.isin(self.cfg["series"])]]   # other series: unchanged
        for sid in self.cfg["series"]:
            g = src[src.series_id == sid].set_index("timestamp").sort_index()
            parts.append(live_series(g, clock, heatwave).reset_index())
        return pd.concat(parts, ignore_index=True)[src.columns]

    # -- commands
    def init(self, start: str | None) -> None:
        start_ts = pd.Timestamp(start or self.cfg["start"])
        src = self.source()
        diag = {sid: sensitivity_diagnostics(src[src.series_id == sid].set_index("timestamp").sort_index(),
                                             start_ts, self.cfg["heatwave"]["hot_day_c"]) for sid in self.cfg["series"]}
        end = str(src[src.series_id.isin(self.cfg["series"])].timestamp.max())
        state = {"start": str(start_ts), "clock": str(start_ts), "source_end": end, "weeks": 0,
                 "heatwave": None, "sensitivity_diagnostics": diag, "steps": []}
        self._write(self.build(start_ts, None), state)
        log.info("Live store ready in %s: production starts %s (data until %s)", self.dir, start_ts.date(), end[:10])
        log.info("Load vs temperature before %s (%% per degC, hot days): %s", start_ts.date(), diag)
        log.info("Next: make retrain FORCE=1, then python simulator/replay.py bootstrap")

    def step(self, weeks: int, heatwave: dict | None) -> dict:
        st = self.state()
        if heatwave and not st["heatwave"] and pd.Timestamp(heatwave["start"]) < pd.Timestamp(st["clock"]):
            sys.exit(f"heatwave start {heatwave['start']} is before the replay clock {st['clock']}: "
                     "past observations cannot change (reset, or choose a later --heatwave-start)")
        if heatwave and not st["heatwave"]:
            st["heatwave"] = heatwave
            log.info("Heatwave scheduled: %s -> %s, +%.1f degC, load +%.1f %%", heatwave["start"], heatwave["end"],
                     heatwave["delta_c"], heatwave["pct_per_c"] * heatwave["delta_c"])
        clock, end = pd.Timestamp(st["clock"]), pd.Timestamp(st["source_end"]) + pd.to_timedelta(1, unit="h")
        if clock >= end:
            sys.exit(f"replay finished: all data until {st['source_end']} has been replayed")
        new_clock = min(clock + pd.to_timedelta(7 * int(weeks), unit="D"), end)
        hourly = self.build(new_clock, st["heatwave"])
        week = hourly[(hourly.series_id.isin(self.cfg["series"])) & (hourly.timestamp >= clock)
                      & (hourly.timestamp < new_clock)]
        hw = st["heatwave"]
        hot_hours = 0 if not hw else int(((week.timestamp >= pd.Timestamp(hw["start"]))
                                          & (week.timestamp < pd.Timestamp(hw["end"]))).sum() // len(self.cfg["series"]))
        info = {"from": str(clock), "to": str(new_clock), "hours": int(len(week) // len(self.cfg["series"])),
                "heatwave_hours": hot_hours, "mean_temperature": round(float(week.temperature.mean()), 2),
                "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        st.update(clock=str(new_clock), weeks=st["weeks"] + weeks)
        st["steps"].append(info)
        self._write(hourly, st)
        log.info("Replayed %s -> %s (%d h%s); clock = %s; API tomorrow = %s", clock.date(), new_clock.date(),
                 info["hours"], f", {hot_hours} h of heatwave" if hot_hours else "", new_clock,
                 new_clock.date())
        return info

    def bootstrap(self) -> dict[str, str]:
        """On day 1 of production, the champion is by definition the model trained before `start`.

        After `init` + a retrain, the gates compare MAPEs computed on different backtest months and may keep the
        champion trained on the whole year (which has already seen the replayed weeks). This sets @champion to the
        @challenger trained before `start`, explicitly and with a tag; quality gates apply to every later retrain.
        """
        from gridcast.registry.client import get_client, model_name, version_by_alias
        st = self.state()
        reg, client = self.params["registry"], get_client(self.params)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        done = {}
        for sid in self.cfg["series"]:
            name = model_name(self.params, sid)
            ch = version_by_alias(client, name, reg["challenger_alias"])
            champ = version_by_alias(client, name, reg["champion_alias"])
            if champ is not None and pd.Timestamp(champ.tags.get("train_end", "2100")) < pd.Timestamp(st["clock"]):
                done[sid] = f"v{champ.version} (already trained before {st['clock'][:10]})"
                continue
            if ch is None or pd.Timestamp(ch.tags.get("train_end", "2100")) >= pd.Timestamp(st["clock"]):
                sys.exit(f"{name}: no challenger trained before {st['clock'][:10]} - run the retrain first "
                         "(make retrain FORCE=1)")
            client.set_registered_model_alias(name, reg["champion_alias"], ch.version)
            client.set_model_version_tag(name, ch.version, "promoted_at", now)
            client.set_model_version_tag(name, ch.version, "promoted_by", "simulator-bootstrap")
            if champ is not None:
                client.set_model_version_tag(name, champ.version, "retired_at", now)
            client.delete_registered_model_alias(name, reg["challenger_alias"])
            done[sid] = f"v{ch.version} (train_end {ch.tags.get('train_end')})"
            log.info("%s@%s -> v%s (trained until %s)", name, reg["champion_alias"], ch.version, ch.tags.get("train_end"))
        return done

    def status(self) -> None:
        st = self.state()
        print(json.dumps({k: v for k, v in st.items() if k != "steps"}, indent=2))
        for s in st["steps"]:
            print(f"  {s['from'][:10]} -> {s['to'][:10]}  {s['hours']:4d} h  T={s['mean_temperature']:5.1f} degC"
                  f"  heatwave {s['heatwave_hours']:3d} h")

    def reset(self) -> None:
        if self.dir.exists():
            shutil.rmtree(self.dir)
        self._set_cutoff({})
        log.info("Live store removed; the API and drift_check fall back to data/processed")


def heatwave_from_args(a, cfg: dict) -> dict | None:
    if not a.heatwave:
        return None
    start = pd.Timestamp(a.heatwave_start or cfg["start"])
    days = a.heatwave_days if a.heatwave_days is not None else cfg["days"]
    delta = a.heatwave_delta if a.heatwave_delta is not None else cfg["delta_c"]
    pct = a.heatwave_pct if a.heatwave_pct is not None else cfg["pct_per_c"]
    return {"start": str(start), "end": str(start + pd.to_timedelta(int(days), unit="D")), "delta_c": float(delta),
            "pct_per_c": float(pct)}


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    params = load_params()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_init = sub.add_parser("init")
    p_init.add_argument("--start", help=f"default {params['simulator']['start']}")
    p_step = sub.add_parser("step")
    p_step.add_argument("--weeks", type=int, default=1)
    p_step.add_argument("--heatwave", action="store_true", help="schedule the heatwave (params.yaml > simulator.heatwave)")
    p_step.add_argument("--heatwave-start")
    p_step.add_argument("--heatwave-days", type=int)
    p_step.add_argument("--heatwave-delta", type=float, help="degC added to the temperature")
    p_step.add_argument("--heatwave-pct", type=float, help="load increase in %% per degC (scenario)")
    sub.add_parser("bootstrap", help="@champion = model trained before the start (after init + retrain)")
    sub.add_parser("status")
    sub.add_parser("reset")
    a = ap.parse_args()
    r = Replay(params)
    if a.cmd == "init":
        r.init(a.start)
    elif a.cmd == "step":
        r.step(a.weeks, heatwave_from_args(a, params["simulator"]["heatwave"]))
    elif a.cmd == "bootstrap":
        r.bootstrap()
    elif a.cmd == "status":
        r.status()
    else:
        r.reset()


if __name__ == "__main__":
    main()
