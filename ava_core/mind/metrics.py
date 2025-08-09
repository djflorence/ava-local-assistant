from __future__ import annotations

import json
import time
from pathlib import Path
from typing import List


LOGS_DIR = Path("runtime/logs"); LOGS_DIR.mkdir(parents=True, exist_ok=True)
METRICS_JSON = LOGS_DIR / "metrics.json"


def record_latency_ms(dt_ms: float) -> None:
    try:
        data = {}
        if METRICS_JSON.exists():
            data = json.loads(METRICS_JSON.read_text(encoding="utf-8"))
        arr: List[float] = data.get("latencies", []) if isinstance(data.get("latencies"), list) else []
        arr.append(float(dt_ms))
        # keep last 500
        arr = arr[-500:]
        data["latencies"] = arr
        data["updated_ts"] = time.time()
        METRICS_JSON.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except Exception:
        pass


def pctl(values: List[float], pct: float) -> float:
    if not values:
        return 0.0
    arr = sorted(values)
    k = int(max(0, min(len(arr) - 1, round((pct / 100.0) * (len(arr) - 1)))))
    return float(arr[k])


def read_p80_p95() -> tuple[float, float]:
    try:
        if not METRICS_JSON.exists():
            return 0.0, 0.0
        data = json.loads(METRICS_JSON.read_text(encoding="utf-8"))
        vals = [float(x) for x in data.get("latencies", [])]
        return pctl(vals, 80.0), pctl(vals, 95.0)
    except Exception:
        return 0.0, 0.0


