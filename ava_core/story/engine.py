from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import time

try:
    import yaml  # type: ignore
except Exception:
    yaml = None  # type: ignore


STATE_DIR = Path("runtime/state"); STATE_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR = Path("runtime/logs"); LOGS_DIR.mkdir(parents=True, exist_ok=True)
EPISODE_PATH = Path("ava_core/story/episode_preflight.yaml")


@dataclass
class Beat:
    id: str
    scene: str
    chips: List[str]
    info_goals: List[str]
    allow_free_text: bool = True
    consent_default: str = "vault"  # vault|general|chat|skip


def _load_yaml(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        if yaml is not None:
            return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        pass
    return {}


def load_episode() -> List[Beat]:
    data = _load_yaml(EPISODE_PATH)
    beats: List[Beat] = []
    for i, row in enumerate(data.get("beats", [])):
        beats.append(Beat(
            id=str(row.get("id", f"beat_{i+1}")),
            scene=str(row.get("scene", "")),
            chips=list(row.get("chips", []))[:5],
            info_goals=list(row.get("info_goals", []))[:2],
            allow_free_text=bool(row.get("allow_free_text", True)),
            consent_default=str(row.get("consent_default", "vault")),
        ))
    return beats


def consent_options() -> List[str]:
    return ["Add to Vault", "Add to General", "Just this chat", "Skip"]


def default_confidence(source: str) -> float:
    return 0.9 if source == "chip" else 0.7


def default_ttl_days(store: str) -> int:
    return 540 if store == "vault" else 365


def summarize_free_text(text: str) -> str:
    text = (text or "").strip()
    if len(text) <= 220:
        return text
    return text[:200] + "…"


def to_store(choice: str) -> Tuple[str, bool]:
    if choice.startswith("Add to Vault"):
        return ("vault", False)
    if choice.startswith("Add to General"):
        return ("general", False)
    if choice.startswith("Just this chat"):
        return ("chat", False)
    return ("skip", False)


def build_memory_entries(beat: Beat, chip_value: Optional[str], free_text: Optional[str]) -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = []
    if chip_value:
        entries.append({
            "key": ".".join(beat.info_goals[:1] or ["prefs.misc"]),
            "value": chip_value,
            "source": "onboarding_story",
            "confidence": default_confidence("chip"),
        })
    if free_text:
        entries.append({
            "key": ".".join(beat.info_goals[:1] or ["prefs.misc"]),
            "value": summarize_free_text(free_text),
            "source": "onboarding_story",
            "confidence": default_confidence("free"),
        })
    return entries



