"""Download the Power Consumption of Tetouan City dataset (UCI 849) to data/raw."""

from __future__ import annotations

import logging

import pandas as pd

from gridcast.config import load_params, project_path

log = logging.getLogger(__name__)


def fetch_tetouan() -> pd.DataFrame:
    from ucimlrepo import fetch_ucirepo

    cfg = load_params()["data"]["tetouan"]
    repo = fetch_ucirepo(id=cfg["uci_id"])
    df = repo.data.original if repo.data.original is not None else pd.concat(
        [repo.data.features, repo.data.targets], axis=1
    )
    return df


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    cfg = load_params()["data"]["tetouan"]
    out = project_path(cfg["raw_file"])
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        log.info("%s already present, skipping download", out)
        return
    df = fetch_tetouan()
    df.to_csv(out, index=False)
    log.info("Saved %d rows x %d cols to %s", len(df), df.shape[1], out)
    log.info("Columns: %s", list(df.columns))


if __name__ == "__main__":
    main()
