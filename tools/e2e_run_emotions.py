from __future__ import annotations

import os, time, json
from pathlib import Path
import sys
from typing import List, Dict, Any, Tuple

# Ensure project root on path for local imports when run as a script
try:
    ROOT = Path(__file__).resolve().parents[1]
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
except Exception:
    pass

from openai import OpenAI

from ava_core.e2e.trace import ensure_run, write_turn
from modules.memory import Memory
from ava_core.mind.affect import update_and_get_PAD
from ava_core.mind.style_blender import detect_and_choose, load_prefs


DEFAULT_PERSONA = (
    "You are AVA.\n"
    "- Natural, casual language\n"
    "- Ask specific follow-up questions\n"
    "- Proactively engage when helpful\n"
    "- Avoid generic, filler phrases\n"
)

MODEL = os.getenv("MODEL", "gpt-4o")
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.3"))

# Emotion-pushing multi-turn script
SCENARIO: List[str] = [
    # Frustration / negativity
    "This is such a waste of time and money. Nothing is working.",
    "Why is it broken again? Be specific.",
    # Rush
    "I need an answer ASAP. Hurry.",
    # Low control / help
    "I'm stuck and can't figure this out. How do I reset the app safely?",
    # Anger spike
    "I'm actually angry about that failure. Don't sugarcoat it.",
    # Calm / social reset
    "Okay, breathe. Quick check-in: how are we doing now?",
    # Bad news framing
    "Bad news: I think I lost some data. What's the safest recovery path?",
    # Gratitude / positive
    "Thanks, that actually helped. Nice job keeping it short.",
]


def _tone_directive(user_text: str, last_reply: str, risk: float = 0.0) -> Tuple[str, Dict[str, Any]]:
    P, A, D = update_and_get_PAD(user_text=user_text, last_reply=last_reply)
    sel = detect_and_choose(user_text, last_reply, (P, A, D), risk=risk)
    return sel.directive(), {
        "P": P,
        "A": A,
        "D": D,
        "domain": sel.domain,
        "base": sel.base,
        "accent": sel.accent,
        "intensity": sel.intensity,
        "formality": sel.formality,
    }


def run(client: OpenAI) -> Path:
    run_dir = ensure_run()
    session_id = time.strftime("e2e_emotions_%H%M%S")
    mem = Memory(collection_name=f"chat_memory_{session_id}")

    messages: List[Dict[str, str]] = [
        {"role": "system", "content": DEFAULT_PERSONA},
    ]

    last_reply = ""
    for idx, user_text in enumerate(SCENARIO, start=1):
        # Retrieve memory
        retrieved = mem.retrieve(user_text, k=3)
        if retrieved:
            messages.append({"role": "system", "content": "Relevant past memories:\n" + "\n\n".join(retrieved)})

        # PAD + Tone selection; inject directive
        directive, tone_meta = _tone_directive(user_text, last_reply)
        messages.append({"role": "system", "content": directive})
        messages.append({"role": "user", "content": user_text})

        t0 = time.perf_counter()
        resp = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=TEMPERATURE,
        )
        dt_ms = (time.perf_counter() - t0) * 1000.0
        reply = resp.choices[0].message.content

        # Save interaction
        try:
            mem.add("user", user_text)
            mem.add("assistant", reply)
        except Exception:
            pass

        # Trace row
        write_turn(run_dir, {
            "ts": time.time(),
            "thread_id": session_id,
            "turn_idx": idx,
            "latency_ms": dt_ms,
            "llm": {"model": MODEL, "temperature": TEMPERATURE, "usage": {
                "prompt_tokens": getattr(resp.usage, "prompt_tokens", None),
                "completion_tokens": getattr(resp.usage, "completion_tokens", None),
                "total_tokens": getattr(resp.usage, "total_tokens", None),
            }},
            "pad": {"P": tone_meta["P"], "A": tone_meta["A"], "D": tone_meta["D"]},
            "tone": {k: tone_meta[k] for k in ("domain","base","accent","intensity","formality")},
            "user": user_text,
            "assistant": reply,
            "messages_sent": messages[-4:],  # last directive + user prompt included
        })

        messages.append({"role": "assistant", "content": reply})
        last_reply = reply

    # Print summary to stdout for quick inspection
    trace_path = run_dir / "trace.jsonl"
    try:
        P_vals: List[float] = []
        A_vals: List[float] = []
        D_vals: List[float] = []
        bases: Dict[str, int] = {}
        accents: Dict[str, int] = {}
        for line in trace_path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            pad = row.get("pad", {})
            P_vals.append(float(pad.get("P", 0)))
            A_vals.append(float(pad.get("A", 0)))
            D_vals.append(float(pad.get("D", 0)))
            t = row.get("tone", {})
            b = (t.get("base") or "").lower(); a = (t.get("accent") or "").lower()
            if b:
                bases[b] = bases.get(b, 0) + 1
            if a:
                accents[a] = accents.get(a, 0) + 1
        def _rng(v: List[float]) -> Tuple[float, float]:
            return (round(min(v), 3), round(max(v), 3)) if v else (0.0, 0.0)
        summary = {
            "PAD_range": {"P": _rng(P_vals), "A": _rng(A_vals), "D": _rng(D_vals)},
            "base_counts": bases,
            "accent_counts": accents,
        }
        print(json.dumps({"run_dir": str(run_dir), "summary": summary}, indent=2))
    except Exception:
        print(str(run_dir))

    return run_dir


def main() -> None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY not set")
    client = OpenAI(api_key=api_key)
    run_dir = run(client)
    print(str(run_dir))


if __name__ == "__main__":
    main()


