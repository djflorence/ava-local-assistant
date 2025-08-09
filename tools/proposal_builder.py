from __future__ import annotations

import os, json, time, textwrap
from pathlib import Path
from typing import Any, Dict

# Ensure project root on path
import sys
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Local imports
try:
    from tools.auto_improve import suggest_improvements
    from tools.e2e_self_awareness import run as run_self_awareness
    from tools.e2e_capabilities import run as run_capabilities
    from tools.e2e_run_emotions import run as run_emotions
    from openai import OpenAI
except Exception as e:
    raise

OUT_DIR = Path("runtime/logs/autoimprove/proposals"); OUT_DIR.mkdir(parents=True, exist_ok=True)


def _now_ts() -> str:
    return time.strftime("%Y%m%d_%H%M%S")


def _mk_md(proposal: Dict[str, Any]) -> str:
    s: list[str] = []
    s.append(f"# AVA Improvement Proposal — {proposal['id']}")
    s.append("")
    s.append(f"Generated: {proposal['generated_at']}")
    s.append("")
    s.append("## Summary")
    s.append(proposal.get("summary", ""))
    s.append("")
    s.append("## Current Metrics (high‑level)")
    s.append("```")
    s.append(json.dumps(proposal.get("metrics", {}), indent=2))
    s.append("```")
    s.append("")
    s.append("## Safe Knob Changes (auto‑apply eligible)")
    for item in proposal.get("applyable_knobs", []):
        s.append(f"- {item}")
    if not proposal.get("applyable_knobs"):
        s.append("- (none)")
    s.append("")
    s.append("## Micro‑edits (gated)")
    for item in proposal.get("micro_edits", []):
        s.append(f"- {item}")
    if not proposal.get("micro_edits"):
        s.append("- (none)")
    s.append("")
    s.append("## Candidate Features (bigger items)")
    for item in proposal.get("features", []):
        s.append(f"- {item}")
    if not proposal.get("features"):
        s.append("- (none)")
    s.append("")
    s.append("## Risks & Rollback")
    s.append("- All changes behind feature flags; prefs backed up automatically.")
    s.append("- Auto‑apply restricted to prefs only; micro‑edits require allowlist.")
    return "\n".join(s)


def main() -> None:
    # Run suites to collect fresh results
    # Construct OpenAI client explicitly for the self-awareness suite
    try:
        client = OpenAI()
    except Exception:
        client = None  # Will fail fast below if unset
    self_res = run_self_awareness(client)  # requires a real client
    cap_res = run_capabilities()
    emo_res = {}
    try:
        emo_res = run_emotions()
    except Exception:
        emo_res = {"ok": False, "reason": "emotions suite unavailable"}

    # Let the advisor generate concrete suggestions across suites
    advisor_input = {
        "self_awareness": self_res,
        "capabilities": cap_res,
        "emotions": emo_res,
    }
    suggestions = suggest_improvements(advisor_input)

    # Heuristics to propose larger features based on gaps
    features: list[str] = []
    metrics = {
        "self_awareness": self_res.get("aggregate", {}),
        "capabilities": cap_res,
        "emotions": emo_res,
    }

    mem_hit = cap_res.get("memory", {}).get("hit_rate", 0.0)
    if mem_hit < 0.85:
        features.append("Memory dossier builder: topic‑dossier generation with consolidate + provenance UI")
    skills_pass = cap_res.get("skills", {}).get("pass_rate", 0.0)
    if skills_pass < 0.95:
        features.append("Skills reliability upgrades: structured error reporting + retry/circuit breaker")
    if not emo_res or not emo_res.get("ok", True):
        features.append("Tone dashboard: small P80/P95 charts for mood + directive visibility in Debug tab")

    # Assemble proposal
    ts = _now_ts()
    proposal: Dict[str, Any] = {
        "id": f"proposal_{ts}",
        "generated_at": ts,
        "summary": "Targeted prefs tweaks + micro‑edits to raise self‑awareness and memory hit‑rate; consider feature scaffolds where metrics lag.",
        "metrics": metrics,
        "applyable_knobs": suggestions.get("applyable_knobs", []),
        "micro_edits": suggestions.get("micro_edits", []),
        "features": features,
    }

    # Write markdown and a machine‑readable sidecar
    md = _mk_md(proposal)
    (OUT_DIR / f"{proposal['id']}.md").write_text(md, encoding="utf-8")
    (OUT_DIR / f"{proposal['id']}.json").write_text(json.dumps(proposal, indent=2), encoding="utf-8")

    # Also drop a suggestions sidecar compatible with auto_apply
    sug_path = Path("runtime/logs/autoimprove") / f"suggestions_{ts}.json"
    sug_path.write_text(json.dumps(suggestions, indent=2), encoding="utf-8")

    print(f"Wrote proposal {proposal['id']}")


if __name__ == "__main__":
    main()


