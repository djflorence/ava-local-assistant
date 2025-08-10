from __future__ import annotations
from pathlib import Path
from typing import Dict, Any, List
import json, time


LOG_DIR = Path("runtime/logs/agents"); LOG_DIR.mkdir(parents=True, exist_ok=True)
REPORT = LOG_DIR / "memory_gardener.jsonl"


def _append(row: Dict[str, Any]) -> None:
    try:
        with REPORT.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _canary_roundtrip() -> bool:
    try:
        from modules import memory as mem
        col = mem.Memory("mem_gardener_canary")
        text = f"canary::{int(time.time())}"
        col.add("system", text)
        hits = col.retrieve("canary", k=3)
        ok = any(text in h for h in hits)
        _append({"ts": time.time(), "kind": "canary_roundtrip", "ok": ok})
        return ok
    except Exception as e:
        _append({"ts": time.time(), "kind": "canary_roundtrip", "ok": False, "error": f"{type(e).__name__}: {e}"})
        return False


def scan_reflections(max_keep: int = 3) -> Dict[str, Any]:
    try:
        from modules import memory as mem
        col = mem.get_or_create_collection("mem_reflections")
        res = col.get(include=["documents", "ids"]) or {}
        docs = res.get("documents") or []
        ids = res.get("ids") or []
        if docs and isinstance(docs[0], list):
            docs = docs[0]; ids = ids[0]
        n_total = len(docs)
        keep = min(n_total, max_keep)
        _append({"ts": time.time(), "kind": "reflections_scan", "total": n_total, "keep": keep})
        return {"total": n_total, "keep": keep}
    except Exception as e:
        _append({"ts": time.time(), "kind": "reflections_scan", "error": f"{type(e).__name__}: {e}"})
        return {"total": 0, "keep": 0}


def main() -> int:
    ok = _canary_roundtrip()
    scan_reflections()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())


