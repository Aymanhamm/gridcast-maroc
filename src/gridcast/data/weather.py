"""Open-Meteo client: historical archive (training) and forecast (inference).

`python -m gridcast.data.weather` fetches the archive for every series whose
`weather_source` is `open-meteo`, over the date range of its cleaned load,
and writes one parquet per city to data/external/weather/.
"""

from __future__ import annotations

import logging
import time

import pandas as pd
import requests

from gridcast.config import load_params, project_path

log = logging.getLogger(__name__)


def _request(url: str, query: dict, om: dict) -> dict:
    last_exc: Exception | None = None
    for attempt in range(1, om["retries"] + 1):
        try:
            resp = requests.get(url, params=query, timeout=om["timeout_s"])
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as exc:
            last_exc = exc
            log.warning("Open-Meteo attempt %d/%d failed: %s", attempt, om["retries"], exc)
            time.sleep(om["retry_backoff_s"] * attempt)
    raise RuntimeError(f"Open-Meteo request failed after {om['retries']} attempts") from last_exc


def _to_frame(payload: dict, mapping: dict[str, str]) -> pd.DataFrame:
    hourly = payload["hourly"]
    df = pd.DataFrame({"timestamp": pd.to_datetime(hourly["time"])})
    for api_name, name in mapping.items():
        df[name] = hourly[api_name]
    # clock changes can produce duplicate local timestamps
    return df.groupby("timestamp", as_index=False).mean()


def fetch_archive(lat: float, lon: float, start: str, end: str, params: dict | None = None) -> pd.DataFrame:
    om = (params or load_params())["open_meteo"]
    query = {
        "latitude": lat, "longitude": lon, "start_date": start, "end_date": end,
        "hourly": ",".join(om["hourly_vars"]), "timezone": om["timezone"],
        "wind_speed_unit": om["wind_speed_unit"],
    }
    return _to_frame(_request(om["archive_url"], query, om), om["hourly_vars"])


def fetch_forecast(lat: float, lon: float, start: str, end: str, params: dict | None = None) -> pd.DataFrame:
    om = (params or load_params())["open_meteo"]
    query = {
        "latitude": lat, "longitude": lon, "start_date": start, "end_date": end,
        "hourly": ",".join(om["hourly_vars"]), "timezone": om["timezone"],
        "wind_speed_unit": om["wind_speed_unit"],
    }
    return _to_frame(_request(om["forecast_url"], query, om), om["hourly_vars"])


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    params = load_params()
    load = pd.read_parquet(project_path(params["data"]["load_hourly_file"]))
    out_dir = project_path(params["data"]["weather_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)

    # one request per city, covering the union of its series' ranges
    cities: dict[str, dict] = {}
    for sid, cfg in params["series"].items():
        if cfg["weather_source"] != "open-meteo":
            continue
        ts = load.loc[load.series_id == sid, "timestamp"]
        c = cities.setdefault(cfg["city"], {"lat": cfg["lat"], "lon": cfg["lon"],
                                           "start": ts.min(), "end": ts.max()})
        c["start"], c["end"] = min(c["start"], ts.min()), max(c["end"], ts.max())

    for city, c in cities.items():
        start, end = c["start"].strftime("%Y-%m-%d"), c["end"].strftime("%Y-%m-%d")
        log.info("Fetching archive weather for %s (%s, %s) %s -> %s", city, c["lat"], c["lon"], start, end)
        df = fetch_archive(c["lat"], c["lon"], start, end, params)
        df["city"] = city
        df.to_parquet(out_dir / f"{city}.parquet", index=False)
        log.info("  %d hourly rows, NaN: %s", len(df), df.isna().sum().to_dict())


if __name__ == "__main__":
    main()
