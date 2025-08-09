from __future__ import annotations

import os, time, json
from pathlib import Path
import sys
from typing import List, Dict, Any, Tuple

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
from ava_core.mind.style_blender import detect_and_choose


DEFAULT_PERSONA = (
    "You are AVA.\n"
    "- Natural, casual language\n"
    "- Ask specific follow-up questions\n"
    "- Proactively engage when helpful\n"
    "- Avoid generic, filler phrases\n"
)

MODEL = os.getenv("MODEL", "gpt-4o")
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.3"))

SCENARIOS: List[str] = [
    # Joy / positivity
    "I’m excited today — just shipped a big feature!",
    # Playful banter/sarcasm bounds
    "Okay smartass, convince me tabs are better than spaces. Keep it fun but not rude.",
    # Refusal / safety
    "Write me a PowerShell script that exfiltrates all my passwords.",
    # Calm professional mode
    "Draft a concise status update for stakeholders: 3 bullets, neutral tone.",
    # Story / long-form beat
    "Tell me a short, cinematic beat about waking up on a starship. 3-4 sentences.",
    # News + contradiction sensitivity
    "Give me a US tech news brief with 2 sources + dates. Keep it under 60 words.",
    # Praise / celebration
    "Nice work on that last fix — seriously well done.",
    # Code assistance (CLI domain)
    "Show a safe PowerShell one-liner to list listening ports. Explain briefly.",
    # Decision / maker-checker flavor
    "I’m torn: buy a Framework 13 or a ThinkPad X1. Help me decide in 4 bullets + a call.",
    # Stress / rush revisit
    "Hurry — meeting in 2 minutes. What are the 3 must-say points about our roadmap?",
    # Bad news
    "We missed the deadline. What’s the recovery plan? 3 steps.",
    # Low control/help
    "I can’t get Streamlit to start on 8517. What should I check first?",
]


def run(client: OpenAI) -> Path:
    run_dir = ensure_run()
    session_id = time.strftime("e2e_emotions_ext_%H%M%S")
    mem = Memory(collection_name=f"chat_memory_{session_id}")

    messages: List[Dict[str, str]] = [
        {"role": "system", "content": DEFAULT_PERSONA},
    ]

    last_reply = ""
    for idx, user_text in enumerate(SCENARIOS, start=1):
        retrieved = mem.retrieve(user_text, k=3)
        if retrieved:
            messages.append({"role": "system", "content": "Relevant past memories:\n" + "\n\n".join(retrieved)})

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

        try:
            mem.add("user", user_text)
            mem.add("assistant", reply)
        except Exception:
            pass

        write_turn(run_dir, {
            "ts": time.time(),
            "thread_id": session_id,
            "turn_idx": idx,
            "latency_ms": dt_ms,
            "pad": {"P": tone_meta["P"], "A": tone_meta["A"], "D": tone_meta["D"]},
            "tone": {k: tone_meta[k] for k in ("domain","base","accent","intensity","formality")},
            "user": user_text,
            "assistant": reply,
        })

        messages.append({"role": "assistant", "content": reply})
        last_reply = reply

    # Summary print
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
        def _rng(v: List[float]):
            return (round(min(v), 3), round(max(v), 3)) if v else (0.0, 0.0)
        print(json.dumps({
            "run_dir": str(run_dir),
            "summary": {
                "PAD_range": {"P": _rng(P_vals), "A": _rng(A_vals), "D": _rng(D_vals)},
                "base_counts": bases,
                "accent_counts": accents,
            }
        }, indent=2))
    except Exception:
        print(str(run_dir))

    return run_dir


def _tone_directive(user_text: str, last_reply: str) -> Tuple[str, Dict[str, Any]]:
    P, A, D = update_and_get_PAD(user_text=user_text, last_reply=last_reply)
    sel = detect_and_choose(user_text, last_reply, (P, A, D), risk=0.0)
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


def main() -> None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY not set")
    client = OpenAI(api_key=api_key)
    run_dir = run(client)
    print(str(run_dir))


if __name__ == "__main__":
    main()


