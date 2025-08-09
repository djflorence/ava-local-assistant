import time
import re
import json
from dataclasses import dataclass, field, asdict
from typing import Optional, List, Dict, Any

MOODS: List[str] = [
    "neutral", "friendly", "curious", "encouraging",
    "empathetic", "concerned", "confident", "frustrated"
]

@dataclass
class Emotions:
    # Current state
    mood: str = "neutral"
    intensity: float = 0.15   # 0..1
    energy: float = 0.40      # 0..1
    enabled: bool = True

    # Bookkeeping
    last_update: float = field(default_factory=time.time)
    version: str = "1.1"
    # When >0, do not change mood automatically (manual override lock)
    lock_steps: int = 0

    # ---------------- Core dynamics ----------------
    def _decay(self, half_life_s: float = 180.0) -> None:
        """Exponential decay toward baseline so emotions settle over time."""
        now = time.time()
        dt = now - self.last_update
        if dt <= 0:
            return
        factor = 0.5 ** (dt / max(half_life_s, 1.0))
        base_i, base_e = 0.15, 0.40
        self.intensity = base_i + (self.intensity - base_i) * factor
        self.energy = base_e + (self.energy - base_e) * factor

    def update_from_text(self, text: str) -> None:
        """Update state from the user's text using simple keyword cues."""
        if not self.enabled:
            return
        self._decay()
        t = text.lower()
        score = 0.0
        energy_boost = 0.0

        if "!" in text:
            energy_boost += 0.05
        if any(w in t for w in ["great", "awesome", "amazing", "love", "perfect", "nice", "sweet"]):
            score += 0.20
        if any(w in t for w in ["thanks", "thank you", "appreciate"]):
            score += 0.05
        if any(w in t for w in ["stuck", "issue", "error", "crash", "problem", "bug", "annoying", "broken"]):
            score -= 0.25
        if any(w in t for w in ["worried", "concerned", "confused", "lost", "anxious", "overwhelmed"]):
            score -= 0.20
        if any(w in t for w in ["urgent", "asap", "now", "quick"]):
            energy_boost += 0.10
        if re.search(r"\b[A-Z]{3,}\b", text):
            energy_boost += 0.05  # crude caps check

        # update scalars (clamped)
        self.intensity = max(0.05, min(1.0, self.intensity + abs(score) * 0.30 + energy_boost))
        self.energy = max(0.05, min(1.0, self.energy + energy_boost + (0.05 if score > 0 else 0.0)))

        # Respect manual lock for a few turns
        if self.lock_steps > 0:
            self.lock_steps = max(0, self.lock_steps - 1)
        else:
            # choose mood bucket
            if score > 0.15:
                self.mood = "encouraging"
            elif score > 0.05:
                self.mood = "friendly"
            elif score < -0.15:
                self.mood = "concerned"
            elif score < -0.05:
                self.mood = "empathetic"
            else:
                self.mood = "curious" if "?" in text else "neutral"

        self.last_update = time.time()

    def update_from_ai(self, _assistant_text: str) -> None:
        """Slightly dampen after we speak so we do not escalate."""
        self._decay()
        self.intensity = max(0.05, min(1.0, self.intensity * 0.98))
        self.last_update = time.time()

    def set_state(self, mood: str, intensity: Optional[float] = None, energy: Optional[float] = None, lock_steps: int = 2) -> None:
        if mood in MOODS:
            self.mood = mood
        if intensity is not None:
            self.intensity = max(0.0, min(1.0, float(intensity)))
        if energy is not None:
            self.energy = max(0.0, min(1.0, float(energy)))
        self.lock_steps = max(0, int(lock_steps))
        self.last_update = time.time()

    def reset(self) -> None:
        self.mood = "neutral"
        self.intensity = 0.15
        self.energy = 0.40
        self.lock_steps = 0
        self.last_update = time.time()

    def prompt_hint(self) -> str:
        if not self.enabled:
            return ""
        style_map = {
            "neutral": "keep responses clear and balanced.",
            "friendly": "be warm and affirming.",
            "curious": "ask short, targeted follow-ups.",
            "encouraging": "be upbeat and motivating; reinforce progress.",
            "empathetic": "acknowledge feelings briefly before solving.",
            "concerned": "be calm, reassuring, and precise.",
            "frustrated": "assume the user is frustrated; stay concise and professional.",
            "confident": "use decisive but polite language.",
        }
        style = style_map.get(self.mood, "keep responses clear.")
        return (
            f"Emotional context - mood: {self.mood}, intensity: {self.intensity:.2f}, energy: {self.energy:.2f}. "
            f"Subtly adapt tone: {style}"
        )

    # ---------------- Persistence ----------------
    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        # prune non-essential timestamps to keep file clean
        return {
            "mood": self.mood,
            "intensity": self.intensity,
            "energy": self.energy,
            "enabled": self.enabled,
            "version": self.version,
            "lock_steps": self.lock_steps,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Emotions":
        e = cls()
        try:
            e.mood = d.get("mood", e.mood)
            e.intensity = float(d.get("intensity", e.intensity))
            e.energy = float(d.get("energy", e.energy))
            e.enabled = bool(d.get("enabled", e.enabled))
            e.version = str(d.get("version", e.version))
            e.lock_steps = int(d.get("lock_steps", 0))
            e.last_update = time.time()
        except Exception:
            # fall back to safe defaults on any parse issue
            e = cls()
        return e

    def save(self, path: str) -> None:
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.to_dict(), f, ensure_ascii=True, indent=2)
        except Exception:
            # never raise from persistence
            pass

    @classmethod
    def load(cls, path: str) -> "Emotions":
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return cls.from_dict(data)
        except Exception:
            return cls()
