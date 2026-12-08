"""Download the UCI 1158 Morocco smart-meter dataset and extract `Data Morocco.xlsx` to data/raw.

If the download fails, follow docs/guide_manuel/01_telechargement_donnees.md and drop
the Excel file in data/raw manually; this script then only checks that it exists.
"""

from __future__ import annotations

import io
import logging
import sys
import zipfile

import requests

from gridcast.config import load_params, project_path

log = logging.getLogger(__name__)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    cfg = load_params()["data"]["morocco"]
    target = project_path(cfg["raw_file"])
    target.parent.mkdir(parents=True, exist_ok=True)

    if target.exists():
        log.info("%s already present (%d bytes), skipping download", target, target.stat().st_size)
        return 0

    log.info("Downloading %s", cfg["url"])
    try:
        resp = requests.get(cfg["url"], timeout=300)
        resp.raise_for_status()
    except requests.RequestException as exc:
        log.error("Download failed: %s", exc)
        log.error("Manual step: see docs/guide_manuel/01_telechargement_donnees.md")
        return 1

    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        xlsx = [n for n in zf.namelist() if n.lower().endswith(".xlsx")]
        if not xlsx:
            log.error("No .xlsx in archive: %s", zf.namelist())
            return 1
        target.write_bytes(zf.read(xlsx[0]))
    log.info("Saved %s (%d bytes)", target, target.stat().st_size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
