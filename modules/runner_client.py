from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict
from pathlib import Path
import json, time, uuid


@dataclass
class PlanPreview:
    steps: List[Dict]
    blast_radius: str
    diffs: List[Dict]
    elevation_required: bool
    undo_plan: List[Dict]
    consent: str
    est_duration_ms: int


def preview_plan(plan: Dict) -> PlanPreview:
    # Minimal stub: summarize a plan dict deterministically
    steps = plan.get("steps", []) if isinstance(plan, dict) else []
    diffs = plan.get("diffs", []) if isinstance(plan, dict) else []
    elevation_required = bool(plan.get("elevation_required", False))
    br = plan.get("blast_radius", "low" if len(diffs) <= 3 else "medium")
    consent = plan.get("consent", "low")
    est = int(plan.get("est_duration_ms", 300))
    undo = plan.get("undo_plan", [])
    return PlanPreview(steps=steps, blast_radius=br, diffs=diffs, elevation_required=elevation_required, undo_plan=undo, consent=consent, est_duration_ms=est)


# --- Apply/Undo stubs with audit logging ---
LOGS_DIR = Path("runtime/logs"); LOGS_DIR.mkdir(parents=True, exist_ok=True)
AUDIT_LOG = LOGS_DIR / "runner_audit.jsonl"


def _audit(event: str, plan: Dict, result: Dict) -> None:
    try:
        row = {
            "ts": time.time(),
            "event": event,
            "plan_id": plan.get("id") or str(uuid.uuid4()),
            "result": result,
        }
        with AUDIT_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    except Exception:
        pass


def apply_plan(plan: Dict) -> Dict:
    # For now, we just log and return a deterministic ok
    res = {"ok": True, "applied_steps": len(plan.get("steps", []))}
    _audit("apply", plan, res)
    return res


def undo_plan(plan: Dict) -> Dict:
    res = {"ok": True, "undone_steps": len(plan.get("undo_plan", []))}
    _audit("undo", plan, res)
    return res


