from __future__ import annotations

import os, json, time
from pathlib import Path
from typing import Any, Dict

from openai import OpenAI

# Local imports
try:
    from tools.e2e_self_awareness import run as run_self_awareness
    from tools.auto_improve import suggest_improvements
    from tools.auto_apply import apply_from_suggestions
    from tools.auto_microedit import main as run_microedits
except Exception:
    import sys
    ROOT = Path(__file__).resolve().parents[1]
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from tools.e2e_self_awareness import run as run_self_awareness  # type: ignore
    from tools.auto_improve import suggest_improvements  # type: ignore
    from tools.auto_apply import apply_from_suggestions  # type: ignore
    from tools.auto_microedit import main as run_microedits  # type: ignore

STATE_DIR = Path("runtime/logs/autoimprove"); STATE_DIR.mkdir(parents=True, exist_ok=True)
LAST_SCORE_PATH = STATE_DIR / "last_score.json"
POLICY_PATH = Path("runtime/state/auto_policy.yaml")

# Minimal gate: only apply when improvement >= this value
IMPROVEMENT_THRESHOLD = float(os.getenv("AVA_AUTO_APPLY_THRESHOLD", "0.03"))


def _load_last_score() -> float:
    if not LAST_SCORE_PATH.exists():
        return -1.0
    try:
        data = json.loads(LAST_SCORE_PATH.read_text(encoding="utf-8"))
        return float(data.get("overall", -1.0))
    except Exception:
        return -1.0


def _save_last_score(overall: float) -> None:
    LAST_SCORE_PATH.write_text(json.dumps({"ts": time.time(), "overall": overall}, indent=2), encoding="utf-8")


def main() -> None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY not set")
    client = OpenAI(api_key=api_key)

    # 1) Run self-awareness + continuity suite
    results = run_self_awareness(client)
    agg = results.get("aggregate", {})
    overall = float(agg.get("overall", 0.0))

    # 2) Suggest improvements (auto_improve internally runs capabilities + emotions)
    recs = suggest_improvements(results)

    # Load policy if present
    policy: Dict[str, Any] = {}
    if POLICY_PATH.exists():
        try:
            import yaml  # type: ignore
            policy = yaml.safe_load(POLICY_PATH.read_text(encoding="utf-8")) or {}
        except Exception:
            policy = {}

    # 3) Decide to apply (honor kill switch)
    prev = _load_last_score()
    # kill switch
    ks = False
    if POLICY_PATH.exists():
        try:
            import yaml  # type: ignore
            pol = yaml.safe_load(POLICY_PATH.read_text(encoding="utf-8")) or {}
            ks = bool(((pol.get("runtime_controls") or {}).get("kill_switch", False)))
        except Exception:
            ks = False
    improved = (prev < 0) or (overall - prev >= IMPROVEMENT_THRESHOLD)

    applied = False
    apply_info: Dict[str, Any] = {}
    if improved and not ks:
        # Apply only safe prefs-level hints
        apply_info = apply_from_suggestions(recs)
        applied = True
        _save_last_score(overall)
    else:
        # Keep previous baseline; no changes
        pass

    # 4) Optional Tier-2 micro-edits (behind allowlist)
    micro_info: Dict[str, Any] = {}
    try:
        run_microedits()
        micro_info = {"run": True}
    except Exception:
        micro_info = {"run": False}

    # 5) Log loop result
    ts = time.strftime("%Y%m%d_%H%M%S")
    out = {
        "ts": ts,
        "prev_overall": prev,
        "new_overall": overall,
        "improvement": None if prev < 0 else round(overall - prev, 6),
        "threshold": IMPROVEMENT_THRESHOLD,
        "applied": applied,
        "apply_info": apply_info,
        "advisor": {
            "sentience_scale": recs.get("sentience_scale"),
            "aggregate": recs.get("aggregate", {}),
            "suggestion_count": len(recs.get("suggestions", [])),
        },
        "micro_info": micro_info,
    }
    (STATE_DIR / f"loop_{ts}.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()


