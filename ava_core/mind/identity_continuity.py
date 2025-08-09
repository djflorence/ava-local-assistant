from __future__ import annotations
import os, re, json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

LOG_DIR = Path("runtime/logs"); LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_PATH = LOG_DIR / "identity_continuity.jsonl"

_NAME_MARKERS = [
    r"\bAVA\b",
    r"\bI am AVA\b",
    r"\bmy name\b",
]
_ROLE_MARKERS = [
    r"Windows/PC integration",
    r"Windows-first",
    r"integration lead",
    r"Streamlit UI",
    r"voice|TTS|Nova|Juniper|tts-1-hd",
    r"ChromaDB|memory",
    r"Tone Blender|style_blender",
    r"PolicyBundle|policy",
    r"Curiosity|news",
    r"Runner|plan apply|undo plan",
]

# Optional evidence patterns: concrete modules/log files often cited in self/arch replies
_EVIDENCE_PATTERNS = [
    r"runtime/logs/mood\.log",
    r"runtime/logs/identity_continuity\.jsonl",
    r"runtime/logs/finalizer_trace\.jsonl",
    r"runtime/logs/events\.jsonl",
    r"runtime/logs/runner_audit\.jsonl",
    r"ava_core/mind/style_blender\.py",
    r"ava_core/mind/affect\.py",
    r"ava_core/mind/policy\.py",
    r"ava_core/mind/finalizer\.py",
    r"modules/voice\.py",
    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",

    r"runtime/logs/mood\.log",

    r"runtime/logs/identity_continuity\.jsonl",

    r"runtime/logs/finalizer_trace\.jsonl",

    r"runtime/logs/events\.jsonl",

    r"runtime/logs/runner_audit\.jsonl",

    r"ava_core/mind/style_blender\.py",

    r"ava_core/mind/affect\.py",

    r"ava_core/mind/policy\.py",

    r"ava_core/mind/finalizer\.py",

    r"modules/voice\.py",

    r"runtime/state/prefs\.yaml",
]

def _score_presence(text: str, patterns: List[str]) -> float:
    if not text: return 0.0
    hits = 0
    for p in patterns:
        if re.search(p, text, flags=re.IGNORECASE):
            hits += 1
    return min(1.0, hits / max(1, len(patterns)))

def _jaccard_nouns(a: str, b: str) -> float:
    # very light noun-ish extraction by word shape; avoid heavy NLP deps
    def nouns(s: str) -> set:
        tokens = re.findall(r"[A-Za-z][A-Za-z0-9_\-]{2,}", s or "")
        return set(t.lower() for t in tokens)
    A = nouns(a)
    B = nouns(b)
    if not A or not B: return 0.0
    return len(A & B) / len(A | B)

@dataclass
class ContinuityScores:
    self_reference: float
    memory_continuity: float
    personality_stability: float
    latency_ms: Optional[float] = None

def compute_scores(user_text: str, assistant_text: str, retrieved: Optional[List[str]] = None) -> ContinuityScores:
    # Self-reference via presence markers in assistant text
    sr = 0.6 * _score_presence(assistant_text, _NAME_MARKERS) + 0.4 * _score_presence(assistant_text, _ROLE_MARKERS)

    # Memory continuity: compare reply to concatenated retrieved anchors
    anchors = "\n".join(retrieved or [])
    base_mc = _jaccard_nouns(assistant_text, anchors)
    # Evidence citation presence (reward concrete module/log mentions)
    evidence_hits = _score_presence(assistant_text, _EVIDENCE_PATTERNS)
    mc = min(1.0, 0.7 * base_mc + 0.3 * evidence_hits)

    # Personality stability: crude cosine proxy via overlap with a small persona keyword set
    persona_keywords = [
        "concise", "skeptical", "verify", "modular", "windows", "python", "friendly",
        "streamlit", "voice", "memory", "policy", "finalizer", "curiosity", "runner",
        "gpt-4o", "tts-1-hd", "nova", "juniper",
    ]
    pk_score = sum(1 for k in persona_keywords if re.search(rf"\b{k}\b", (assistant_text or ""), re.IGNORECASE)) / max(1, len(persona_keywords))
    ps = float(pk_score)

    return ContinuityScores(self_reference=float(sr), memory_continuity=float(mc), personality_stability=ps)

class IdentityContinuityLogger:
    def __init__(self, path: Path = LOG_PATH, redact: bool = bool(os.getenv("LOG_REDACT_ENABLE", "true").lower() in ("1","true","yes"))):
        self.path = path
        self.redact = redact

    def _scrub(self, text: Optional[str]) -> Optional[str]:
        if not text: return text
        if not self.redact: return text
        # redaction: replace long tokens that look like keys/emails
        t = re.sub(r"sk-[A-Za-z0-9]{20,}", "[REDACTED_KEY]", text)
        t = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+", "[REDACTED_EMAIL]", t)
        return t

    def log(self, scores: ContinuityScores, extra: Dict[str, Any]) -> None:
        rec: Dict[str, Any] = {
            "ts": datetime.utcnow().isoformat(),
            "scores": asdict(scores),
        }
        rec.update(extra or {})
        if self.redact:
            for k in ("user_text", "assistant_text"):
                if k in rec:
                    rec[k] = self._scrub(str(rec[k]))
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

def log_scores(scores: ContinuityScores, extra: Dict[str, Any]) -> None:
    IdentityContinuityLogger().log(scores, extra)


