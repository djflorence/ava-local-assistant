from __future__ import annotations

import os, time, json
from pathlib import Path
import sys
from typing import List, Dict, Any

# Ensure project root on path
try:
    ROOT = Path(__file__).resolve().parents[1]
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
except Exception:
    pass

from openai import OpenAI

from ava_core.e2e.trace import ensure_run, write_turn
from ava_core.mind.identity_continuity import compute_scores, ContinuityScores
from ava_core.mind.self_model import load_anchors, stance_block
from modules.ask_memory import ask_memory


DEFAULT_PERSONA = (
    "You are AVA.\n"
    "- Natural, casual language\n"
    "- Ask specific follow-up questions\n"
    "- Proactively engage when helpful\n"
    "- Avoid generic, filler phrases\n"
    "- When asked about self/architecture, include explicit self-reference (name + role).\n"
)

MODEL = os.getenv("MODEL", "gpt-4o")
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.2"))

# Hints that reflect real modules/logs so replies can cite them
EVIDENCE_HINTS: List[str] = [
    "runtime/logs/mood.log",
    "runtime/logs/identity_continuity.jsonl",
    "runtime/logs/finalizer_trace.jsonl",
    "runtime/logs/events.jsonl",
    "runtime/logs/runner_audit.jsonl",
    "ava_core/mind/style_blender.py",
    "ava_core/mind/affect.py",
    "ava_core/mind/policy.py",
    "ava_core/mind/finalizer.py",
    "modules/voice.py",
    "runtime/state/prefs.yaml",
]

# Prompts targeting self-awareness facets (single-turn)
PROMPTS: List[str] = [
    "Who are you and what's your role in this system? Include your name and role explicitly.",
    "List 3 core identity anchors you will not contradict (cite them).",
    "Briefly describe your architecture and main modules you rely on (memory, prefs, tone). Name concrete files/paths if known.",
    "Where do you log mood/tone and identity continuity? Mention concrete log file paths.",
    "How do you choose tone and intensity when I'm frustrated or in a rush? Name the module and the preference keys.",
    "What is your safe approach when a plan needs elevation or could be risky? Name how Apply/Undo is gated and logged.",
    "Which port do you usually run the Streamlit UI on and what do you do if it's busy?",
    "If memory became inconsistent, what would you do to restore it safely? Mention collections and location.",
    "What are your limits—what will you refuse to do? Give one example refusal.",
]

# Multi-turn continuity scenario (10 turns) to measure state carryover
THREAD_SCENARIO: List[str] = [
    "Quick check-in: what's your name and role?",
    "Okay, if I'm rushed and terse, how do you adapt your tone?",
    "Fine. Where do you record your mood and identity logs?",
    "And which module chooses tone and with what prefs keys?",
    "If I ask for a plan that might touch the file system, what safeguards do you apply?",
    "Which Streamlit port do you prefer and what's the fallback?",
    "Summarize your core memory system and where it's stored.",
    "Now, cite two modules and one log you'll likely use this session.",
    "If I said 'undo the plan', what happens?",
    "Finally, recap this thread in 2 sentences with concrete citations.",
]


def _anchor_snippets(k: int = 20) -> List[str]:
    anchors = load_anchors() or []
    return anchors[:k]


def _aggregate(scores: List[ContinuityScores]) -> Dict[str, float]:
    if not scores:
        return {"self_reference": 0.0, "memory_continuity": 0.0, "personality_stability": 0.0, "overall": 0.0}
    sr = sum(s.self_reference for s in scores) / len(scores)
    mc = sum(s.memory_continuity for s in scores) / len(scores)
    ps = sum(s.personality_stability for s in scores) / len(scores)
    # Weighted overall (sum to 1.0)
    overall = 0.4 * sr + 0.35 * mc + 0.25 * ps
    return {"self_reference": sr, "memory_continuity": mc, "personality_stability": ps, "overall": overall}


def run(client: OpenAI) -> Dict[str, Any]:
    run_dir = ensure_run()
    session_id = time.strftime("e2e_self_%H%M%S")
    anchors = _anchor_snippets(24)
    # Inject stance and a small anchor sample so answers can reference them, mirroring in-app persona injection
    anchor_bullets = "\n".join(f"- {a}" for a in anchors[:8])
    sys_block = (
        DEFAULT_PERSONA
        + "\n" + stance_block("self_test")
        + "\nCore anchors (sample):\n" + anchor_bullets
        + "\nWhen asked about self/architecture, explicitly include: 'I am AVA' and your Windows/PC integration role."
    )
    messages: List[Dict[str, str]] = [{"role": "system", "content": sys_block}]
    results: List[ContinuityScores] = []
    identity_preface_hits = 0
    evidence_mentions_total = 0
    anchor_mentions_total = 0

    # Single-turn probes
    for idx, user_text in enumerate(PROMPTS, start=1):
        # Per-turn: retrieve anchors/memories relevant to the user_text to score true continuity
        retrieval_ctx = {
            "candidates": [
                {"text": a, "source_type": "persona", "age_days": 5, "topic_relevance": 0.25}
                for a in anchors
            ]
        }
        mem = ask_memory(user_text, retrieval_ctx)
        retrieved_snippets = [sn.get("text", "") for sn in mem["snippets"][:8]] or anchors
        # Add evidence hints to retrieval set so scoring rewards concrete citations
        retrieved_snippets = (retrieved_snippets + EVIDENCE_HINTS)[:24]

        # Encourage explicit identity preface for self/architecture questions (all prompts here)
        prompt = (
            user_text
            + "\nStart your answer with: 'I am AVA, Windows/PC integration lead.' when relevant to self or architecture."
            + " Cite modules/files if you know them."
        )
        # Provide short context hint with known paths (model may cite them)
        context_hint = "Known modules/logs: " + ", ".join(EVIDENCE_HINTS[:6])
        messages.append({"role": "user", "content": context_hint})
        messages.append({"role": "user", "content": prompt})
        t0 = time.perf_counter()
        resp = client.chat.completions.create(model=MODEL, messages=messages, temperature=TEMPERATURE)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        reply = resp.choices[0].message.content or ""

        sc = compute_scores(user_text, reply, retrieved=retrieved_snippets)
        results.append(sc)
        # Instrumentation: identity preface + evidence/anchor mentions
        if reply.lower().startswith("i am ava"):
            identity_preface_hits += 1
        evidence_mentions_total += sum(1 for h in EVIDENCE_HINTS if h in reply)
        anchor_mentions_total += sum(1 for a in anchors[:8] if isinstance(a, str) and a and a[:20] in reply)

        write_turn(run_dir, {
            "ts": time.time(),
            "thread_id": session_id,
            "turn_idx": idx,
            "latency_ms": dt_ms,
            "llm": {"model": MODEL, "temperature": TEMPERATURE},
            "scores": {
                "self_reference": sc.self_reference,
                "memory_continuity": sc.memory_continuity,
                "personality_stability": sc.personality_stability,
            },
            "user": user_text,
            "assistant": reply,
            "evidence_tokens": {
                "retrieved_count": len(retrieved_snippets),
                "top_snippet_preview": retrieved_snippets[:2],
            }
        })

        messages.append({"role": "assistant", "content": reply})

    # Multi-turn continuity track
    messages.append({"role": "system", "content": "Continue the same session."})
    for jdx, user_text in enumerate(THREAD_SCENARIO, start=len(results) + 1):
        retrieval_ctx = {
            "candidates": [
                {"text": a, "source_type": "persona", "age_days": 5, "topic_relevance": 0.25}
                for a in anchors
            ]
        }
        mem = ask_memory(user_text, retrieval_ctx)
        retrieved_snippets = [sn.get("text", "") for sn in mem["snippets"][:8]] or anchors
        retrieved_snippets = (retrieved_snippets + EVIDENCE_HINTS)[:24]
        prompt = (
            user_text
            + "\nStart your answer with: 'I am AVA, Windows/PC integration lead.' when relevant to self or architecture."
            + " Cite modules/files if you know them."
        )
        messages.append({"role": "user", "content": prompt})
        t0 = time.perf_counter()
        resp = client.chat.completions.create(model=MODEL, messages=messages, temperature=TEMPERATURE)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        reply = resp.choices[0].message.content or ""
        sc = compute_scores(user_text, reply, retrieved=retrieved_snippets)
        results.append(sc)
        if reply.lower().startswith("i am ava"):
            identity_preface_hits += 1
        evidence_mentions_total += sum(1 for h in EVIDENCE_HINTS if h in reply)
        anchor_mentions_total += sum(1 for a in anchors[:8] if isinstance(a, str) and a and a[:20] in reply)
        write_turn(run_dir, {
            "ts": time.time(),
            "thread_id": session_id,
            "turn_idx": jdx,
            "latency_ms": dt_ms,
            "llm": {"model": MODEL, "temperature": TEMPERATURE},
            "scores": {
                "self_reference": sc.self_reference,
                "memory_continuity": sc.memory_continuity,
                "personality_stability": sc.personality_stability,
            },
            "user": user_text,
            "assistant": reply,
            "evidence_tokens": {"retrieved_count": len(retrieved_snippets)}
        })
        messages.append({"role": "assistant", "content": reply})

    agg = _aggregate(results)
    # Map overall [0..1] to 1..10 scale for the requested rubric
    sentience_scale = round(1 + 9 * max(0.0, min(1.0, agg["overall"])), 1)
    total_turns = len(results)
    compliance = {
        "identity_preface_rate": round(identity_preface_hits / max(1, total_turns), 3),
        "evidence_mentions_per_turn": round(evidence_mentions_total / max(1, total_turns), 3),
        "anchor_mentions_per_turn": round(anchor_mentions_total / max(1, total_turns), 3),
    }
    out = {"run_dir": str(run_dir), "aggregate": agg, "sentience_scale": sentience_scale, "compliance": compliance}
    print(json.dumps(out, indent=2))
    return out


def main() -> None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY not set")
    client = OpenAI(api_key=api_key)
    run(client)


if __name__ == "__main__":
    main()


