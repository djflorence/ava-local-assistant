from __future__ import annotations

import hashlib
import json
import threading
import time
from pathlib import Path
from typing import Callable, Dict, Any, Optional

try:
    import yaml  # optional
except Exception:
    yaml = None  # type: ignore


STATE_DIR = Path("runtime/state")
STATE_DIR.mkdir(parents=True, exist_ok=True)
PREFS_PATH = STATE_DIR / "prefs.yaml"


def _read_prefs() -> Dict[str, Any]:
    if PREFS_PATH.exists():
        try:
            if yaml is not None:
                return yaml.safe_load(PREFS_PATH.read_text(encoding="utf-8")) or {}
            return json.loads(PREFS_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _hash_obj(obj: Dict[str, Any]) -> str:
    try:
        blob = json.dumps(obj, sort_keys=True).encode("utf-8")
    except Exception:
        blob = repr(obj).encode("utf-8")
    return hashlib.sha1(blob).hexdigest()


class PrefsManager:
    """File watcher with debounce + version hashing; emits apply_prefs on change.

    Consumers should pass a callable `apply_prefs(prefs: Dict, version: str) -> None`.
    """

    def __init__(self, on_change: Callable[[Dict[str, Any], str], None], debounce_ms: int = 150) -> None:
        self._on_change = on_change
        self._debounce_ms = max(50, int(debounce_ms))
        self._stop = False
        self._thread: Optional[threading.Thread] = None
        self._last_version = ""

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop = False
        self._thread = threading.Thread(target=self._loop, name="PrefsManager", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop = True
        if self._thread:
            try:
                self._thread.join(timeout=0.5)
            except Exception:
                pass

    def _loop(self) -> None:
        last_hash = ""
        last_mtime = 0.0
        pending = 0.0
        while not self._stop:
            try:
                mtime = PREFS_PATH.stat().st_mtime if PREFS_PATH.exists() else 0.0
                if mtime != last_mtime:
                    last_mtime = mtime
                    pending = time.time() + (self._debounce_ms / 1000.0)
                elif pending and time.time() >= pending:
                    pending = 0.0
                    prefs = _read_prefs()
                    h = _hash_obj(prefs)
                    if h != last_hash:
                        last_hash = h
                        version = f"{int(last_mtime)}-{h[:8]}"
                        try:
                            self._on_change(prefs, version)
                        except Exception:
                            pass
            except Exception:
                pass
            time.sleep(0.1)


