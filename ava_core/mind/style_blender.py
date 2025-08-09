from __future__ import annotations
import json, os
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Any, Tuple

STATE_DIR = Path("runtime/state"); STATE_DIR.mkdir(parents=True, exist_ok=True)
PREFS_PATH = STATE_DIR / "prefs.yaml"
TONE_STATE_PATH = STATE_DIR / "tone_state.json"
LOG_DIR = Path("runtime/logs"); LOG_DIR.mkdir(parents=True, exist_ok=True)
TONE_LOG = LOG_DIR / "tone.log"

try:
    import yaml  # optional; we fallback to JSON-lines style if missing
except Exception:
    yaml = None  # type: ignore


@dataclass
class ToneSelection:
    domain: str
    P: float
    A: float
    D: float
    risk: float
    base: str
    accent: str
    intensity: int
    formality: str

    def directive(self) -> str:
        return (
            "TONE:\n"
            f"Base={self.base.capitalize()}; Accent={(self.accent.capitalize() if self.accent else 'None')}; "
            f"Intensity={self.intensity}; Formality={self.formality.capitalize()}.\n"
            "Short sentences. Offer options only if ambiguous.\n"
            "Add a ‘Risks & Assumptions’ section when helpful. One emoji max.\n"
            "END TONE"
        )


DEFAULT_PREFS: Dict[str, Any] = {
    "tone_profile": {"base": "friendly", "formality": "neutral", "lock_base_for_thread": True, "max_accents": 1, "intensity_step_max": 2},
    "tone_rules": {"emoji": "sparingly", "snark": "medium", "risk_callouts": "section", "offer_alternatives": "on_ambiguous"},
    "auto_switching": {"on_high_risk": "skeptical", "on_user_frustration": "empathetic", "on_code_or_cli": "technical", "on_bad_news": "empathetic"},
    # Optional bias multipliers applied to accent scores (1.0 is neutral)
    "tone_bias": {"empathetic": 1.0, "terse": 1.0, "skeptical": 1.0, "diplomatic": 1.0, "technical": 1.0, "playful": 1.0},
}


def load_prefs() -> Dict[str, Any]:
    if PREFS_PATH.exists():
        try:
            if yaml is not None:
                return yaml.safe_load(PREFS_PATH.read_text(encoding="utf-8")) or DEFAULT_PREFS
            return json.loads(PREFS_PATH.read_text(encoding="utf-8"))
        except Exception:
            return dict(DEFAULT_PREFS)
    # create on first load
    save_prefs(DEFAULT_PREFS)
    return dict(DEFAULT_PREFS)


def save_prefs(prefs: Dict[str, Any]) -> None:
    try:
        if yaml is not None:
            PREFS_PATH.write_text(yaml.safe_dump(prefs, sort_keys=False), encoding="utf-8")
        else:
            PREFS_PATH.write_text(json.dumps(prefs, indent=2), encoding="utf-8")
    except Exception:
        pass


def _domain_from_text(user_text: str, reply_text: str = "") -> str:
    t = f"{user_text} {reply_text}".lower()
    if any(k in t for k in ("/calc", "powershell", "cmd ", "script", "code")):
        return "code_cli"
    if any(k in t for k in ("plan", "next steps", "roadmap")):
        return "planning"
    if any(k in t for k in ("decide", "decision", "should i")):
        return "decision"
    if any(k in t for k in ("issue", "bug", "error", "bad news")):
        return "bad_news"
    if any(k in t for k in ("help", "how do i", "can you")):
        return "help_request"
    if any(k in t for k in ("idea", "brainstorm", "imagine")):
        return "brainstorm"
    if any(k in t for k in ("hi", "hello", "thanks", "how are you")):
        return "social"
    return "planning"


def _hysteresis(prev: Dict[str, Any], sel: ToneSelection) -> ToneSelection:
    # prevent flip-flop of base/accent within ~3 turns
    try:
        last_base = prev.get("base")
        last_accent = prev.get("accent")
        hold = int(prev.get("hold", 0))
        if last_base and last_base != sel.base and hold < 3:
            sel.base = last_base
            prev["hold"] = hold + 1
        else:
            prev["hold"] = 0
        prev["base"] = sel.base
        prev["accent"] = sel.accent
    except Exception:
        pass
    return sel


def _ema_intensity(prev: Dict[str, Any], new_val: int, step_max: int = 1) -> int:
    try:
        last = int(prev.get("intensity", new_val))
        if abs(new_val - last) > step_max:
            return last + (1 if new_val > last else -1)
        return new_val
    except Exception:
        return new_val


def choose_tone(domain: str, PAD: Tuple[float, float, float], risk: float, prefs: Dict[str, Any]) -> ToneSelection:
    P, A, D = PAD
    base = (prefs.get("tone_profile", {}).get("base") or "friendly").lower()
    accent = ""
    formality = (prefs.get("tone_profile", {}).get("formality") or "neutral").lower()
    # Domain-driven accents
    domain_force = {
        "code_cli": ("technical", 0.8),
        "planning": ("professional", 0.5),
        "decision": ("socratic", 0.5),
        "bad_news": ("skeptical", 0.8),
        "help_request": ("empathetic", 0.6),
        "brainstorm": ("playful", 0.6),
        "social": ("friendly", 0.4),
    }.get(domain, ("", 0.0))
    forced, force_w = domain_force
    scores: Dict[str, float] = {}
    if forced:
        scores[forced] = scores.get(forced, 0.0) + force_w
    # Mood shaping
    scores["empathetic"] = scores.get("empathetic", 0.0) + max(0.0, -P) * 0.7
    scores["diplomatic"] = scores.get("diplomatic", 0.0) + max(0.0, 1 - D) * 0.6
    scores["skeptical"] = scores.get("skeptical", 0.0) + max(0.0, risk) * 0.45
    scores["terse"] = scores.get("terse", 0.0) + max(0.0, A) * 0.5
    scores["storyteller"] = scores.get("storyteller", 0.0) + max(0.0, -A) * 0.3

    # Apply optional bias multipliers from prefs
    bias: Dict[str, Any] = prefs.get("tone_bias", {}) if isinstance(prefs, dict) else {}
    def _m(k: str) -> float:
        try:
            v = float(bias.get(k, 1.0))
            return max(0.0, min(2.0, v))
        except Exception:
            return 1.0
    for k in list(scores.keys()):
        scores[k] = scores.get(k, 0.0) * _m(k)

    # Pick top accent
    if scores:
        accent = max(scores.items(), key=lambda kv: kv[1])[0]
    # Base override if force high
    if forced and force_w >= 0.7 and base not in ("technical", "professional"):
        base = forced

    # Intensity (more responsive to arousal)
    intensity_raw = int(round(max(0.0, min(3.0, 1 + 1.5 * risk + 0.9 * A))))

    # Base override under strong mood signals
    if P <= -0.3:
        base = "empathetic"
    if A >= 0.5 and base not in ("technical", "professional", "empathetic"):
        # allow a brisker style under high arousal
        base = "terse"

    # Persisted smoothing/hysteresis
    try:
        prev = json.loads(TONE_STATE_PATH.read_text(encoding="utf-8")) if TONE_STATE_PATH.exists() else {}
    except Exception:
        prev = {}

    intensity = _ema_intensity(prev, intensity_raw, int(prefs.get("tone_profile", {}).get("intensity_step_max", 1)))
    sel = ToneSelection(domain=domain, P=P, A=A, D=D, risk=risk, base=base, accent=accent, intensity=intensity, formality=formality)
    sel = _hysteresis(prev, sel)

    try:
        TONE_STATE_PATH.write_text(json.dumps({"base": sel.base, "accent": sel.accent, "intensity": sel.intensity, "hold": prev.get("hold", 0)}), encoding="utf-8")
    except Exception:
        pass

    # Log
    try:
        with TONE_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"domain": domain, "PAD": [P, A, D], "risk": risk, "base": sel.base, "accent": sel.accent, "intensity": sel.intensity}) + "\n")
    except Exception:
        pass

    return sel


def detect_and_choose(user_text: str, reply_text: str, PAD: Tuple[float, float, float], risk: float = 0.0) -> ToneSelection:
    prefs = load_prefs()
    domain = _domain_from_text(user_text, reply_text)
    return choose_tone(domain, PAD, risk, prefs)


