from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Dict, Any

from .contracts import TurnIds, Event


LOGS_DIR = Path("runtime/logs"); LOGS_DIR.mkdir(parents=True, exist_ok=True)
EVENTS_LOG = LOGS_DIR / "events.jsonl"


def new_turn_ids(thread_id: str | None = None) -> TurnIds:
    th = thread_id or uuid.uuid4().hex
    # Python 3.11 does not have uuid7; fall back to uuid4 when unavailable
    gen = getattr(uuid, "uuid7", None)
    if callable(gen):
        tid = str(gen())  # type: ignore[misc]
        aid = str(gen())  # type: ignore[misc]
    else:
        tid = str(uuid.uuid4())
        aid = str(uuid.uuid4())
    return TurnIds(thread_id=th, turn_id=tid, audit_id=aid)


def log_event(ev: Event) -> None:
    try:
        row = {
            "ts": time.time(),
            "type": ev.type,
            "thread_id": ev.ids.thread_id,
            "turn_id": ev.ids.turn_id,
            "audit_id": ev.ids.audit_id,
            "data": ev.data,
        }
        with EVENTS_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    except Exception:
        pass


