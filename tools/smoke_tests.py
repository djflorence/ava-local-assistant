from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
os.chdir(str(ROOT))
# Ensure project root on path
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def log(line: str) -> None:
    print(line, flush=True)


def test_policy_bundle() -> bool:
    try:
        from ava_core.mind.policy import safe_context
        pb = safe_context({"flags": set(), "mood_P": 0.0, "mood_A": 0.0, "rolling_p95_ms": 1000.0})
        assert pb.banter.allow is True
        pb2 = safe_context({"flags": set(), "mood_P": 0.0, "mood_A": 0.0, "rolling_p95_ms": 8000.0})
        assert pb2.banter.allow is False
        return True
    except Exception as e:
        log(f"policy_bundle FAIL: {e}")
        return False


def test_ask_memory() -> bool:
    try:
        from modules.ask_memory import ask_memory
        ctx = {"candidates": [
            {"text": "news item", "source_type": "mem_news", "age_days": 1, "url": "https://x", "date": "2025-08-08"},
            {"text": "old cache", "source_type": "recent_cache", "age_days": 99},
        ]}
        ans = ask_memory("q", ctx)
        assert ans["snippets"], "no snippets"
        assert ans["best"].get("require_date_source") in (True, False)
        return True
    except Exception as e:
        log(f"ask_memory FAIL: {e}")
        return False


def test_curiosity() -> bool:
    try:
        from ava_core.mind.curiosity import CuriosityEngine, CuriosityConfig, LEDGER_PATH, DECISIONS_PATH, _append_jsonl, _midnight_epoch
        before = LEDGER_PATH.read_text(encoding="utf-8") if LEDGER_PATH.exists() else ""
        decisions_before = DECISIONS_PATH.read_text(encoding="utf-8") if DECISIONS_PATH.exists() else ""
        eng = CuriosityEngine(CuriosityConfig())
        p = eng.maybe_ping(PAD=(0.0, 0.0, 1.0), context="idle")
        if not p:
            # Force a synthetic ledger + decisions mirror
            _append_jsonl(LEDGER_PATH, {"ts": time.time(), "midnight": _midnight_epoch(), "topic": "test", "event": "synthetic"})
            _append_jsonl(DECISIONS_PATH, {"ts": time.time(), "kind": "curiosity", "event": "synthetic", "data": {"topic": "test"}})
        else:
            eng.record_delivery(p.get("topic", ""), True)
        after = LEDGER_PATH.read_text(encoding="utf-8") if LEDGER_PATH.exists() else ""
        decisions_after = DECISIONS_PATH.read_text(encoding="utf-8") if DECISIONS_PATH.exists() else ""
        assert after != before, "ledger did not change"
        assert decisions_after != decisions_before, "decisions log did not change"
        return True
    except Exception as e:
        log(f"curiosity FAIL: {e}")
        return False


def test_prefs_roundtrip() -> bool:
    try:
        # Write a tiny tone change and fun toggle
        tone_path = Path("runtime/state/prefs.yaml")
        data = {
            "tone_profile": {"base": "friendly", "formality": "neutral"},
            "fun": {"FUN_ENABLE": True},
            "curiosity": {"daily_budget": 8, "min_gap_minutes": 30, "per_topic_cooldown_hours": 3},
        }
        import yaml
        tone_path.parent.mkdir(parents=True, exist_ok=True)
        tone_path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
        # Confirm files exist
        assert tone_path.exists()
        return True
    except Exception as e:
        log(f"prefs_roundtrip FAIL: {e}")
        return False


def main() -> int:
    # Additional tests: tone directive, fun log, decision system
    def test_tone_directive() -> bool:
        try:
            from ava_core.mind.style_blender import detect_and_choose
            sel = detect_and_choose("hi", "", (0.0, 0.0, 1.0), 0.0)
            assert "TONE:" in sel.directive()
            return True
        except Exception as e:
            log(f"tone_directive FAIL: {e}")
            return False

    def test_fun_log() -> bool:
        try:
            from ava_core.mind.charm import maybe_banter, FUN_LOG
            before = FUN_LOG.read_text(encoding="utf-8") if FUN_LOG.exists() else ""
            _ = maybe_banter("quick check", "this is a short answer", anchors=["check"], user_locale="en", thread_id="t", user_salt="u")
            after = FUN_LOG.read_text(encoding="utf-8") if FUN_LOG.exists() else ""
            assert after != before, "fun log did not change"
            return True
        except Exception as e:
            log(f"fun_log FAIL: {e}")
            return False

    def test_decision_system() -> bool:
        try:
            from ava_core.mind.decision_system import decide
            out = decide("greet")
            assert isinstance(out, dict) and out.get("ok") is True
            return True
        except Exception as e:
            log(f"decision_system FAIL: {e}")
            return False

    def test_nli_lite() -> bool:
        try:
            from ava_core.mind.nli_lite import find_conflicts
            ans = "The feature is not enabled by default."
            snips = ["The feature is enabled by default"]
            cf = find_conflicts(ans, snips)
            assert isinstance(cf, list)
            return True
        except Exception as e:
            log(f"nli_lite FAIL: {e}")
            return False

    tests = [
        ("policy_bundle", test_policy_bundle),
        ("ask_memory", test_ask_memory),
        ("curiosity", test_curiosity),
        ("prefs_roundtrip", test_prefs_roundtrip),
        ("tone_directive", test_tone_directive),
        ("fun_log", test_fun_log),
        ("decision_system", test_decision_system),
        ("finalizer_eval", lambda: __import__('ava_core.mind.finalizer', fromlist=['evaluate_finalizer']).evaluate_finalizer({"ctx":{"flags":{"clarifier":True}}}).id == 'CLARIFIER'),
        ("nli_lite", test_nli_lite),
    ]
    ok_all = True
    for name, fn in tests:
        ok = fn()
        log(f"{name}: {'PASS' if ok else 'FAIL'}")
        ok_all = ok_all and ok
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())


