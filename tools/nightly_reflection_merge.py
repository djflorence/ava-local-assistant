from __future__ import annotations
from pathlib import Path
from typing import List
import time

LOG_DIR = Path("runtime/logs"); LOG_DIR.mkdir(parents=True, exist_ok=True)
MERGE_LOG = LOG_DIR / "reflection_merge.log"

def _safe_append(line: str, max_bytes: int = 512_000) -> None:
    try:
        if not MERGE_LOG.exists():
            MERGE_LOG.touch()
        # Truncate file if oversized (keep last 2000 lines)
        if MERGE_LOG.exists() and MERGE_LOG.stat().st_size > max_bytes:
            try:
                data = MERGE_LOG.read_text(encoding="utf-8", errors="ignore").splitlines()[-2000:]
                MERGE_LOG.write_text("\n".join(data) + "\n", encoding="utf-8")
            except Exception:
                # If read fails, just overwrite with a header
                MERGE_LOG.write_text("reflection_merge trimmed\n", encoding="utf-8")
        with MERGE_LOG.open("a", encoding="utf-8") as f:
            f.write(line.rstrip("\n") + "\n")
    except Exception:
        # Silent: this tool should never raise
        pass

def load_reflections() -> List[str]:
    """Fetch reflection docs; tolerate missing DB and return empty on error."""
    try:
        from modules import memory as mem_mod
        col = mem_mod.get_or_create_collection("mem_reflections")
        res = col.get(include=["documents"]) or {}
        docs = res.get("documents") or []
        if docs and isinstance(docs[0], list):
            docs = docs[0]
        return [d for d in docs if isinstance(d, str)]
    except Exception:
        return []

def merge_and_age(max_keep_per_topic: int = 3) -> int:
    """Very simple merge: keep most recent K reflections, drop older extras.

    This stub only records counts to MERGE_LOG (no destructive deletes yet).
    """
    try:
        docs = load_reflections()
        kept = min(len(docs), max_keep_per_topic)
        _safe_append(f"{int(time.time())}: reflections_kept={kept} total_seen={len(docs)}")
        return kept
    except Exception:
        # Never emit tracebacks; keep audit clean
        _safe_append(f"{int(time.time())}: merge_error=1")
        return 0

if __name__ == "__main__":
    merge_and_age()


