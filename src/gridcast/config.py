"""Load project configuration from params.yaml."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@lru_cache(maxsize=1)
def load_params(path: str | os.PathLike | None = None) -> dict[str, Any]:
    """Read params.yaml (path overridable with GRIDCAST_PARAMS)."""
    params_path = Path(path or os.environ.get("GRIDCAST_PARAMS", PROJECT_ROOT / "params.yaml"))
    with open(params_path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def project_path(relative: str) -> Path:
    """Resolve a repo-relative path from params.yaml."""
    return PROJECT_ROOT / relative
