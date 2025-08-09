from __future__ import annotations
from pathlib import Path
from typing import List, Sequence
try:
    import yaml  # optional
except Exception:
    yaml = None

SELF_MODEL_PATH = Path(__file__).with_suffix('.yaml')

def load_anchors() -> List[str]:
    try:
        text = SELF_MODEL_PATH.read_text(encoding='utf-8')
    except Exception:
        return []
    # Prefer YAML if available
    if yaml is not None:
        try:
            data = yaml.safe_load(text) or {}
            anchors = data.get('anchors') or []
            return [a for a in anchors if isinstance(a, str) and a.strip()]
        except Exception:
            pass
    # Fallback: naive parse of lines beginning with '- '
    anchors: List[str] = []
    started = False
    for line in text.splitlines():
        if not started and line.strip().startswith('anchors:'):
            started = True
            continue
        if started:
            if line.strip().startswith('- '):
                anchors.append(line.strip()[2:].strip())
            elif line and not line.startswith(' '):
                # next top-level key
                break
    return [a for a in anchors if a]

# -------- Self‑model helpers (compact; token‑aware) --------

def _compact(items: Sequence[str], max_chars: int) -> str:
    out: List[str] = []
    used = 0
    for it in items:
        s = it.strip()
        if not s:
            continue
        if used + len(s) + 2 > max_chars:
            break
        out.append(s)
        used += len(s) + 2
    return "; ".join(out)

def whoami(max_chars: int = 240) -> str:
    anc = load_anchors()
    if not anc:
        return "I am AVA, a Windows-first modular assistant for a single user."
    return _compact(anc[:5], max_chars)

def limits(max_chars: int = 180) -> str:
    bullets = [
        "Evidence-first; avoid assumptions",
        "Prefer minimal deps; Windows 11 + Python 3.11",
        "Don’t change shared modules without approval",
        "Respect token/latency budgets",
    ]
    return _compact(bullets, max_chars)

def why_this(user_text: str, max_chars: int = 160) -> str:
    user_text = (user_text or "").strip()
    if not user_text:
        return "Answer succinctly and verify steps if actions implied."
    base = "Respond succinctly, verify claims, and surface risks as needed for Windows context."
    if len(base) > max_chars:
        return base[: max_chars - 3] + "..."
    return base

def stance_block(user_text: str) -> str:
    w = whoami()
    y = why_this(user_text)
    l = limits()
    return f"Identity: {w}\nWhy this: {y}\nLimits: {l}"


