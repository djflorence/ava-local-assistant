from __future__ import annotations

import os, time, json
from pathlib import Path
from typing import Dict, Any, List

# Ensure project root on path
import sys
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ava_core.e2e.trace import ensure_run, write_turn

def _memory_suite() -> Dict[str, Any]:
    """Simple memory retrieval test using the in-project Memory class.
    Adds facts then queries for them; computes a hit rate using retrieve().
    """
    try:
        from modules.memory import Memory  # type: ignore
    except Exception:
        return {"ok": False, "reason": "modules.memory not available"}

    mem = Memory(collection_name=f"capabilities_{int(time.time())}")
    facts = [
        ("ava_role", "AVA is a Windows-first modular assistant for a single user."),
        ("tone", "AVA uses a tone blender to adapt base/accent/intensity."),
        ("logs", "Identity continuity is logged to runtime/logs/identity_continuity.jsonl."),
    ]
    for _, text in facts:
        try:
            mem.add("fact", text)
        except Exception:
            pass

    queries = [
        "What is AVA's platform focus?",
        "How does AVA adjust tone?",
        "Where is identity continuity logged?",
    ]
    hits = 0
    for q in queries:
        try:
            res = mem.retrieve(q, k=5)
        except Exception:
            res = []
        textblob = "\n".join(res or [])
        if any(frag in textblob for _, frag in facts):
            hits += 1
    return {"ok": True, "hit_rate": hits / max(1, len(queries)), "queries": len(queries)}


def _skills_suite() -> Dict[str, Any]:
    """Basic runner-client sanity: preview/apply/undo for a trivial plan.
    Uses stubs; verifies they return without raising.
    """
    try:
        from modules.runner_client import preview_plan, apply_plan, undo_plan  # type: ignore
    except Exception:
        return {"ok": False, "reason": "runner_client not available"}

    plan = {"id": "auto_test", "steps": [{"op": "noop"}], "undo_plan": [{"op": "noop_undo"}]}
    try:
        pv = preview_plan(plan)
        ap = apply_plan(plan)
        up = undo_plan(plan)
        return {
            "ok": True,
            "preview_ok": pv is not None,
            "apply_ok": ap is not None,
            "undo_ok": up is not None,
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


def run() -> Dict[str, Any]:
    run_dir = ensure_run()
    out: Dict[str, Any] = {"run_dir": str(run_dir)}
    out["memory"] = _memory_suite()
    out["skills"] = _skills_suite()
    # Write one summary row for audit
    write_turn(run_dir, {
        "ts": time.time(),
        "thread_id": "capabilities",
        "turn_idx": 0,
        "capabilities": out,
    })
    return out


def main() -> None:
    print(json.dumps(run(), indent=2))


if __name__ == "__main__":
    main()


