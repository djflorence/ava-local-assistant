from __future__ import annotations

from pathlib import Path
from typing import Dict, Any, Optional
import json, time, datetime


BASE_DIR = Path("runtime/logs/e2e")
BASE_DIR.mkdir(parents=True, exist_ok=True)


def _now_dirname(ts: Optional[float] = None) -> str:
    dt = datetime.datetime.fromtimestamp(ts or time.time())
    return dt.strftime("%Y%m%d_%H%M%S")


def ensure_run(run_dir: Optional[str] = None) -> Path:
    """Ensure and return a run directory path under runtime/logs/e2e.

    If run_dir is None, create a new timestamped directory.
    """
    if run_dir:
        p = Path(run_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p
    p = BASE_DIR / _now_dirname()
    p.mkdir(parents=True, exist_ok=True)
    return p


def write_turn(run_path: Path, row: Dict[str, Any]) -> None:
    try:
        trace = run_path / "trace.jsonl"
        with trace.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    except Exception:
        pass


