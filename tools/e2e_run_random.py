from __future__ import annotations

import os, time, json, random
from pathlib import Path
import sys
from typing import List, Dict, Any
from openai import OpenAI

# Ensure project root on sys.path
try:
    ROOT = Path(__file__).resolve().parent.parent
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
except Exception:
    pass

from ava_core.e2e.trace import ensure_run, write_turn
from modules.memory import Memory

DEFAULT_PERSONA = (
    "You are AVA.\n"
    "- Natural, casual language\n"
    "- Ask specific follow-up questions\n"
    "- Proactively engage when helpful\n"
    "- Avoid generic, filler phrases\n"
)

MODEL = os.getenv("MODEL", "gpt-4o")
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.3"))

# Library of scenario blocks (each block is a list of user turns)
SCENARIO_LIBRARY: List[List[str]] = [
    ["Plan a 2-day NYC trip with 4 concrete activities and transit tips."],
    ["Summarize this: The mitochondrion is the powerhouse of the cell.", "Add one real-world analogy."],
    ["Let's do one onboarding beat."],
    ["Keep replies short & direct.", "What's a simple dinner idea?", "Add one vegetarian swap."],
    ["Explain SSH keys like I'm new to devops. Keep it under 80 words."],
    ["Give me a 3-bullet US politics update for today with 2 sources and dates."],
    ["I spilled water on my laptop. What should I do first? Keep it practical."],
    ["I asked yesterday about coffee ratios. What's the standard one again?", "Now add iced version guidance."],
    ["Simulate degraded UI health; answer: 'What's your uptime target?'"],
    ["I need a weekend reading list: 3 sci‑fi books with one‑line why each."],
    ["What are 3 ways to speed up a Windows 11 PC? Keep it safe; no registry hacks."],
]

def run_scenario(client: OpenAI, run_dir: Path, session_id: str, user_turns: List[str]) -> None:
    mem = Memory(collection_name=f"chat_memory_{session_id}")
    messages: List[Dict[str, str]] = [
        {"role": "system", "content": DEFAULT_PERSONA}
    ]
    for user_text in user_turns:
        retrieved = mem.retrieve(user_text, k=3)
        if retrieved:
            messages.append({"role": "system", "content": "Relevant past memories:\n" + "\n\n".join(retrieved)})
        messages.append({"role": "user", "content": user_text})

        t0 = time.perf_counter()
        resp = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=TEMPERATURE,
        )
        dt_ms = (time.perf_counter() - t0) * 1000.0
        reply = resp.choices[0].message.content
        usage = {
            "prompt_tokens": getattr(resp.usage, "prompt_tokens", None),
            "completion_tokens": getattr(resp.usage, "completion_tokens", None),
            "total_tokens": getattr(resp.usage, "total_tokens", None),
        }

        # Save interaction to memory
        try:
            mem.add("user", user_text)
            mem.add("assistant", reply)
        except Exception:
            pass

        write_turn(run_dir, {
            "ts": time.time(),
            "thread_id": session_id,
            "turn_id": None,
            "audit_id": None,
            "latency_ms": dt_ms,
            "llm": {"model": MODEL, "temperature": TEMPERATURE, "usage": usage},
            "request_id": getattr(resp, "id", None),
            "finalizer": "EXEC_ANSWER",
            "policy": {"degraded": ("degraded" in user_text.lower())},
            "memory": {"retrieved": len(retrieved or [])},
            "messages_sent": messages,
            "tts": {},
            "user": user_text,
            "assistant": reply,
        })

        messages.append({"role": "assistant", "content": reply})


def main() -> None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY not set")
    client = OpenAI(api_key=api_key)

    run_dir = ensure_run()
    session_id = time.strftime("e2e_rand_%H%M%S")

    k = int(os.getenv("E2E_RANDOM_COUNT", "8"))
    picks = random.sample(SCENARIO_LIBRARY, k=min(k, len(SCENARIO_LIBRARY)))
    for idx, turns in enumerate(picks, start=1):
        run_scenario(client, run_dir, f"{session_id}_{idx}", turns)

    print(str(run_dir))


if __name__ == "__main__":
    main()


