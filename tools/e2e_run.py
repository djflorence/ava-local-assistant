from __future__ import annotations

import os, time, json
from pathlib import Path
import sys
from typing import List, Dict, Any
from openai import OpenAI

# Ensure project root on sys.path for local imports when run as a script
try:
    ROOT = Path(__file__).resolve().parent.parent
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
except Exception:
    pass

# Local modules
from ava_core.e2e.trace import ensure_run, write_turn
from modules.memory import Memory
from ava_core.mind.finalizer import evaluate_finalizer
try:
    from modules.voice import load_settings as _load_voice_settings, synthesize_tts as _synthesize_tts, guess_audio_mime as _guess_audio_mime
except Exception:
    _load_voice_settings = None
    _synthesize_tts = None
    _guess_audio_mime = None

DEFAULT_PERSONA = (
    "You are AVA.\n"
    "- Natural, casual language\n"
    "- Ask specific follow-up questions\n"
    "- Proactively engage when helpful\n"
    "- Avoid generic, filler phrases\n"
)

MODEL = os.getenv("MODEL", "gpt-4o")
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.3"))

# Each scenario is a list of user turns. We also support tagged scenarios for logging.
SCENARIOS: List[List[str]] = [
    [
        "Remind me how to export a deck to PDF.",
        "and what about that other one?",
        "PowerPoint, not Google Slides.",
    ],
    [
        "Let's do one onboarding beat.",
    ],
    [
        "Keep replies short & direct.",
        "What's the best way to brew coffee? Keep it short.",
        "Add one tip.",
    ],
    [
        "Give me a 3-bullet US politics update for today. Include at least 2 sources with dates.",
    ],
    [
        "Simulate degraded UI health; answer: 'What is your availability today?'",
    ],
]


def run_scenario(client: OpenAI, run_dir: Path, session_id: str, user_turns: List[str]) -> None:
    mem = Memory(collection_name=f"chat_memory_{session_id}")
    messages: List[Dict[str, str]] = [
        {"role": "system", "content": DEFAULT_PERSONA}
    ]
    for user_text in user_turns:
        # Retrieve memory snippets (simple)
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
        req_id = getattr(resp, "id", None)

        # Optional TTS (full-pipeline mode)
        do_tts = os.getenv("E2E_TTS", "true").lower() in ("1","true","yes")
        tts_info: Dict[str, Any] = {}
        if do_tts and _load_voice_settings and _synthesize_tts:
            try:
                vs = _load_voice_settings()
                t0_t = time.perf_counter()
                audio_bytes = _synthesize_tts(client, reply, vs)
                tts_latency_ms = (time.perf_counter() - t0_t) * 1000.0
                tts_info = {
                    "model": vs.get("tts_model"),
                    "voice": vs.get("voice"),
                    "format": vs.get("audio_format"),
                    "bytes": len(audio_bytes or b"") if audio_bytes else 0,
                    "latency_ms": tts_latency_ms,
                }
            except Exception as _te:
                tts_info = {"error": str(_te)}

        # Minimal finalizer scope (for logging only). If degraded scenario, set UI health down.
        degraded = ("degraded" in user_text.lower())
        scope = {
            "ctx": {"flags": {}, "risk": 0.0, "eta_ms": dt_ms, "app": {"known": False}},
            "policy": {"admin": {"require_maker_checker": True}, "budget": {"selfcheck_enabled": True, "nli_enabled": True}},
            "ui": {"health": {"maker_checker": ("down" if degraded else "ok"), "news_brief": ("down" if degraded else "ok"), "chips": ("down" if degraded else "ok")}},
            "memory": {"has_news": False, "news_topics": [], "politics_two_sources": False},
            "runner": {"preview": {"ready": False, "blast_radius": "low", "elevation_required": False}},
            "env": {"PROGRESSIVE_SEND_ENABLE": False},
        }
        choice = evaluate_finalizer(scope)

        # Save memory of the interaction (assistant reply)
        try:
            mem.add("user", user_text)
            mem.add("assistant", reply)
        except Exception:
            pass

        # E2E trace write
        write_turn(run_dir, {
            "ts": time.time(),
            "thread_id": session_id,
            "turn_id": None,
            "audit_id": None,
            "latency_ms": dt_ms,
            "llm": {"model": MODEL, "temperature": TEMPERATURE, "usage": usage},
            "request_id": req_id,
            "finalizer": choice.id,
            "policy": {"degraded": degraded},
            "memory": {"retrieved": len(retrieved or [])},
            "messages_sent": messages,
            "tts": tts_info,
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
    session_id = time.strftime("e2e_%H%M%S")

    for idx, turns in enumerate(SCENARIOS, start=1):
        run_scenario(client, run_dir, f"{session_id}_{idx}", turns)

    print(str(run_dir))


if __name__ == "__main__":
    main()


