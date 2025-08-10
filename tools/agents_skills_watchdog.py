from __future__ import annotations
from pathlib import Path
from typing import Dict, Any, List
import json, time, collections

LOG_DIR = Path("runtime/logs/agents"); LOG_DIR.mkdir(parents=True, exist_ok=True)
ERRS = LOG_DIR / "skills_errors.jsonl"
REPORT = LOG_DIR / "skills_watchdog.json"


def read_errors(limit: int = 5000) -> List[Dict[str, Any]]:
    if not ERRS.exists():
        return []
    out: List[Dict[str, Any]] = []
    try:
        with ERRS.open("r", encoding="utf-8", errors="ignore") as f:
            for i, line in enumerate(f):
                if i > limit:
                    break
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except Exception:
                    continue
    except Exception:
        return []
    return out


def summarize() -> Dict[str, Any]:
    rows = read_errors()
    by_skill = collections.Counter(r.get("skill") for r in rows)
    by_type = collections.Counter(r.get("error_type") for r in rows)
    report = {
        "ts": time.time(),
        "total": len(rows),
        "by_skill": dict(by_skill),
        "by_type": dict(by_type),
    }
    try:
        REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    except Exception:
        pass
    return report


def main() -> int:
    summarize()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


