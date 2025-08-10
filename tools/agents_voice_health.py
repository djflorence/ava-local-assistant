from __future__ import annotations
from pathlib import Path
from typing import Dict, Any
import json, time, re

LOG_DIR = Path("runtime/logs/agents"); LOG_DIR.mkdir(parents=True, exist_ok=True)
REPORT = LOG_DIR / "voice_health.jsonl"
UI_LOG = Path("ava_logs/run.log")


def _append(row: Dict[str, Any]) -> None:
    try:
        with REPORT.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except Exception:
        pass


def check_last_tts_bytes() -> Dict[str, Any]:
    # Heuristic: look for a recent line "TTS bytes=<n> model=..."
    if not UI_LOG.exists():
        return {"ok": False, "reason": "no_ui_log"}
    try:
        tail = UI_LOG.read_text(encoding="utf-8", errors="ignore").splitlines()[-400:]
        patt = re.compile(r"TTS bytes=(\d+) model=(\S+) voice=(\S+)")
        for line in reversed(tail):
            m = patt.search(line)
            if m:
                n = int(m.group(1))
                model = m.group(2)
                voice = m.group(3)
                ok = n > 0
                row = {"ts": time.time(), "kind": "tts_tail", "ok": ok, "bytes": n, "model": model, "voice": voice}
                _append(row)
                return row
        _append({"ts": time.time(), "kind": "tts_tail", "ok": False, "reason": "pattern_not_found"})
        return {"ok": False, "reason": "pattern_not_found"}
    except Exception as e:
        _append({"ts": time.time(), "kind": "tts_tail", "ok": False, "error": f"{type(e).__name__}: {e}"})
        return {"ok": False, "reason": "exception"}


def main() -> int:
    res = check_last_tts_bytes()
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())


