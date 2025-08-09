from __future__ import annotations

import os, json, time
from pathlib import Path
from typing import Dict, Any, List

from openai import OpenAI

# Local imports (ensure repo root on path if needed)
try:
    from tools.e2e_self_awareness import run as run_self_awareness
    from tools.e2e_capabilities import run as run_capabilities
    from tools.e2e_run_emotions import run as run_emotions
except Exception:
    # Fallback path insert
    import sys
    ROOT = Path(__file__).resolve().parents[1]
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from tools.e2e_self_awareness import run as run_self_awareness  # type: ignore
    from tools.e2e_capabilities import run as run_capabilities  # type: ignore
    from tools.e2e_run_emotions import run as run_emotions  # type: ignore


def suggest_improvements(results: Dict[str, Any], caps: Dict[str, Any] | None = None, emo: Path | Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Derive non-invasive suggestions based on aggregate scores and compliance.

    This is a conservative advisor: it proposes changes but does not apply them.
    """
    agg = results.get("aggregate", {})
    comp = results.get("compliance", {})
    self_ref = float(agg.get("self_reference", 0.0))
    mem_cont = float(agg.get("memory_continuity", 0.0))
    persona = float(agg.get("personality_stability", 0.0))

    suggestions: List[Dict[str, Any]] = []

    # Identity awareness knobs
    if self_ref < 0.6:
        suggestions.append({
            "area": "identity",
            "type": "advice",
            "reason": f"self_reference={self_ref:.3f} < 0.60",
            "proposed": "For self/architecture questions, prepend a brief identity line and cite 1–2 concrete modules/logs."
        })

    # Memory continuity knobs
    if mem_cont < 0.2:
        suggestions.append({
            "area": "memory",
            "type": "advice",
            "reason": f"memory_continuity={mem_cont:.3f} < 0.20",
            "proposed": "Increase anchor retrieval for self-queries (top 5–8 anchors) and include 1–2 evidence paths in context."
        })

    # Persona stability knobs
    if persona < 0.2:
        suggestions.append({
            "area": "tone/persona",
            "type": "prefs_hint",
            "reason": f"personality_stability={persona:.3f} < 0.20",
            "proposed_prefs": {
                "tone_profile": {
                    "lock_base_for_thread": True,
                    "max_accents": 1
                }
            }
        })

    # Compliance diagnostics pass-through
    suggestions.append({
        "area": "diagnostics",
        "compliance": comp,
    })

    # Capabilities suite suggestions
    if caps:
        mem = caps.get("memory", {})
        if mem.get("ok") and float(mem.get("hit_rate", 0.0)) < 0.8:
            suggestions.append({
                "area": "memory",
                "type": "advice",
                "reason": f"memory_hit_rate={mem.get('hit_rate')} < 0.8",
                "proposed": "Increase retrieval k to 5–8 and boost persona/news weights for self/brief queries.",
            })
        sk = caps.get("skills", {})
        if not sk.get("ok"):
            suggestions.append({
                "area": "skills",
                "type": "bughint",
                "reason": sk.get("error") or sk.get("reason"),
                "proposed": "Verify SkillManager.dispatch routing and runner_client stubs; show clear error in UI.",
            })

    return {
        "aggregate": agg,
        "sentience_scale": results.get("sentience_scale"),
        "suggestions": suggestions,
    }


def main() -> None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY not set")
    client = OpenAI(api_key=api_key)

    # Phase 1: run self-awareness suite
    results = run_self_awareness(client)
    caps = run_capabilities()
    # Emotions runner prints its own summary; we call for side effects/logging
    try:
        emo_dir = run_emotions(client)
    except Exception:
        emo_dir = None
    recs = suggest_improvements(results, caps=caps, emo=emo_dir)

    out_dir = Path("runtime/logs/autoimprove"); out_dir.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    out_path = out_dir / f"suggestions_{ts}.json"
    out_path.write_text(json.dumps(recs, indent=2), encoding="utf-8")
    print(json.dumps({
        "saved": str(out_path),
        "sentience_scale": recs.get("sentience_scale"),
        "aggregate": recs.get("aggregate", {}),
        "suggestion_count": len(recs.get("suggestions", [])),
    }, indent=2))


if __name__ == "__main__":
    main()


