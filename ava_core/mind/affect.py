from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Tuple


STATE_DIR = Path("runtime/state"); STATE_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR = Path("runtime/logs"); LOGS_DIR.mkdir(parents=True, exist_ok=True)
MOOD_STATE = STATE_DIR / "mood.json"
MOOD_LOG = LOGS_DIR / "mood.log"


NEG_CUES = re.compile(r"\b(frustrated|annoyed|mad|angry|upset|broken|doesn't work|waste)\b", re.I)
# Light positive cues to lift Pleasure
POS_CUES = re.compile(r"\b(great|awesome|amazing|excited|love|fantastic|yay|nice)\b", re.I)
RUSH_CUES = re.compile(r"\b(hurry|quick|fast|now|urgent|asap)\b", re.I)
LOW_CTRL_CUES = re.compile(r"\b(help|stuck|can't|how do i)\b", re.I)


def _load() -> dict:
    try:
        return json.loads(MOOD_STATE.read_text(encoding="utf-8")) if MOOD_STATE.exists() else {}
    except Exception:
        return {}


def _save(d: dict) -> None:
    try:
        MOOD_STATE.write_text(json.dumps(d), encoding="utf-8")
    except Exception:
        pass


def update_and_get_PAD(user_text: str = "", last_reply: str = "") -> Tuple[float, float, float]:
    """Cheap PAD-lite estimator with EMA smoothing.

    P increases on positive sentiment, decreases on NEG_CUES.
    A increases on RUSH_CUES, decreases otherwise slowly.
    D decreases on LOW_CTRL_CUES.
    """
    s = _load()
    P = float(s.get("P", 0.0))
    A = float(s.get("A", 0.0))
    D = float(s.get("D", 1.0))
    alpha = 0.25

    text = (user_text or "") + " " + (last_reply or "")
    # Sensitivity bump: stronger reaction to frustration/rush/low-control
    if NEG_CUES.search(text):
        p_delta = -0.45
    elif "thank" in text.lower() or POS_CUES.search(text):
        p_delta = 0.2
    else:
        p_delta = 0.0
    a_delta = 0.35 if RUSH_CUES.search(text) else -0.05
    d_delta = -0.3 if LOW_CTRL_CUES.search(text) else 0.0

    P_new = max(-1.0, min(1.0, (1 - alpha) * P + alpha * (P + p_delta)))
    A_new = max(0.0, min(1.0, (1 - alpha) * A + alpha * (A + a_delta)))
    D_new = max(0.0, min(1.0, (1 - alpha) * D + alpha * (D + d_delta)))

    s.update({"P": P_new, "A": A_new, "D": D_new, "ts": time.time()})
    _save(s)
    try:
        with MOOD_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": s["ts"], "P": P_new, "A": A_new, "D": D_new}) + "\n")
    except Exception:
        pass
    return P_new, A_new, D_new


