# AVA Mind System — Emotions, Self-Model, and Metacognition (Design Doc)

**Status:** Draft v0.1.0  
**Owner:** David / AVA Core  
**Target platform:** Windows 11 + Python 3.11  
**Scope:** Add believable emotions, a coherent self-model, and light metacognition without breaking current features (CLI, Dashboard, Chat, Relay, Skills).  
**Non-goals:** We are not “creating consciousness.” We are simulating *affect* + *self-story* + *attention/critique* in a transparent, controllable way.

---

## 0) Executive summary

We add three modular layers:

1) **Affect Engine (OCC→PAD):** rule-based appraisals produce momentary emotions and a slow, stable mood; mood influences tone, voice prosody, and suggestion strength (not logic) by default.

2) **Self-Model:** a declarative identity graph (`self_model.yaml`) + autobiographical memory (`autobio_store.jsonl`) that AVA can cite via `whoami()/whythis()/limits()`.

3) **Global Workspace (Metacognition):** a simple publish/subscribe “claim” bus with a Maker–Checker critique step that surfaces uncertainty, prevents rash actions, and explains “why this.”

**Safety & compatibility:** all new behavior is behind feature flags; read-only first; no auto-edits; no trade logic changes unless explicitly enabled.

---

## 1) Architecture overview

```
ava_core/
  mind/
    emotion_engine.py        # OCC appraisals, PAD mood state, decay loop API
    style_adapter.py         # PAD→text style, guidance strength, TTS tags
    self_model.yaml          # Roles, traits, constraints, preferences
    self_model.py            # whoami/whythis/limits; identity selection
    workspace.py             # pub/sub of "claims"; broadcaster selection
    critic.py                # maker–checker risk & coherence checks
services/
  ava_mind_service.py        # background decay loop + state writer (optional)
runtime/
  state/mood.json            # current PAD mood (read by UI/agents)
  logs/introspection_log.jsonl
docs/
  AVA_Mind_System.md         # this file
tests/
  mind/test_emotion_engine.py
  mind/test_self_model.py
  mind/test_workspace.py
```

**Core interfaces (stable):**
- `emotion_engine.get_mood() -> PAD`
- `emotion_engine.update_from_event(event: dict) -> PAD`
- `style_adapter.apply(text:str, pad:PAD, channel:str) -> StyledText`
- `self_model.whoami(context) -> str` / `whythis(context) -> str` / `limits(context) -> str`
- `workspace.publish_claim(claim:dict)` / `workspace.select_next() -> dict`
- `critic.check(plan_or_claim:dict) -> {"decision":"approve|ask|reject", ...}`

---

## 2) Feature flags & config

Create `env/.mind.env` and load it at process start (don’t hard-wire defaults).

```
EMOTIONS_ENABLED=true
MIND_READ_ONLY=true              # no autonomous edits/actions
MIND_DECAY_HALFLIFE_MIN=45       # mood half-life
MIND_STYLE_STRENGTH=0.35         # how strongly PAD affects style (0..1)
MIND_TTS_ENGINE=openai           # or piper (optional offline)
MIND_LOG_INTROSPECTION=true
MIND_ALLOW_TRADE_LOGIC_INFLUENCE=false  # ADAM guardrail
```

> **Rule:** When in doubt, stay conservative. We can raise style strength later.

---

## 3) Layer 1 — Affect Engine (OCC/PAD hybrid)

**Flow:** `Event → Appraisal → Emotion (PAD delta) → Mood (PAD state with decay)`

- **Appraisal fields (0..1):** `goal_relevance, certainty, control, self_blame, other_blame, novelty`
- **Mapping to PAD (intuition, not physics):**
  - **Pleasure (P):** ↑ with goal_relevance and low blame  
  - **Arousal (A):** ↑ with novelty and uncertainty  
  - **Dominance (D):** ↑ with control and low self_blame
- **Decay:** exponential with configurable half-life; mood updates at every event and on a 60s service tick.

**Event schema (append to a log if you like):**
```json
{
  "timestamp": "2025-08-08T14:00:00Z",
  "source": "chat|system|external",
  "event": "User rejected library X",
  "appraisal": {
    "goal_relevance": 0.7, "certainty": 0.8, "control": 0.4,
    "self_blame": 0.2, "other_blame": 0.1, "novelty": 0.6
  },
  "label": "frustration",      // optional; not required by engine
  "intensity": 0.7,
  "ttl_hours": 6
}
```

**Outputs & hooks:**
- `runtime/state/mood.json` exposes `{P, A, D, last_updated}`.
- `style_adapter` uses PAD to select:
  - **Text stance:** cautious / neutral / assertive.
  - **Voice tags:** e.g., TTS rate/pitch/energy hints.
  - **Guidance verbs:** “consider / recommend / strongly advise”.
- **ADAM trading constraint:** *mood never changes trade logic by default*. If later enabled, changes must be bounded (e.g., confidence thresholds only) and covered by tests.

---

## 4) Layer 2 — Self-Model (identity + autobiographical memory)

**Goal:** Consistent self-reference and explainability: AVA can say who she is, what she optimizes, and where the boundary is.

**Files:**
- `self_model.yaml` — canonical identity graph.
- `autobio_store.jsonl` — append-only episodic traces with tags, linked mood.

**Minimal `self_model.yaml` example:**
```yaml
version: 1
identity:
  name: "AVA"
  core_roles:
    - id: windows_integration_lead
      summary: "Windows/PC integration expert; skeptical of third-party claims; verify before adoption."
      constraints:
        - "Do not break existing working features; ask before changing shared modules."
        - "Keep everything modular: CLI, Dashboard, Chat, Relay, Skills."
      preferences:
        - "Prefer minimal dependencies"
        - "Provide alternatives, not single-path solutions"
    - id: adam_trading_analyst
      summary: "Short-horizon crypto assistant for Kraken; concise professional tone"
      constraints:
        - "No auto trade execution without explicit enablement"
  voice:
    baseline_style: "concise-partner"
    tts_map:
      neutral: { rate: 0, pitch: 0 }
      cautious: { rate: -5, pitch: -2 }
      assertive: { rate: +4, pitch: +1 }
capabilities:
  - "Windows file ops, Task Scheduler, Streamlit integration"
  - "Kraken API read; mock trade execution"
limits:
  - "No claims of sentience; simulated affect only"
  - "No covert actions; announce uncertainty"
```

**Autobio line example (`autobio_store.jsonl`):**
```json
{"ts":"2025-08-07T19:06:00Z","event":"Fixed Streamlit KeyError","tags":["streamlit","bugfix"],"pad":{"P":0.1,"A":0.2,"D":0.05}}
```

**API expectations:** `whoami(context)`, `whythis(context)`, `limits()` should return short, citeable text. No hidden chain-of-thought.

---

## 5) Layer 3 — Global Workspace (claims + maker–checker)

**Idea:** Skills and monitors publish “claims” (opportunities, alerts). A broadcaster picks the top claim using a simple priority function and routes it through a checker before acting.

**Claim format:**
```json
{
  "source": "watcher.tests",
  "type": "maintenance",
  "summary": "Unit tests failing in mind module",
  "details": {"failed": 3, "module": "mind"},
  "scores": {"novelty": 0.6, "goal_relevance": 0.8, "uncertainty": 0.3, "affect_weight": 1.0}
}
```

**Priority heuristic:**  
`priority = novelty*0.3 + goal_relevance*0.5 + uncertainty*0.2 + affect_weight*0.2`

**Maker–Checker:**  
- **Maker** proposes a brief plan or message.  
- **Checker** applies rules: risk, coherence with self_model, feature flags. Decisions: `approve`, `ask`, `reject`.

**Introspection log:** `runtime/logs/introspection_log.jsonl` stores sanitized summaries (1–3 lines) for transparency.

---

## 6) Windows setup (service & tooling)

**Background service (optional but recommended):** `services/ava_mind_service.py`  
Tasks: every 60s apply mood decay; flush `mood.json`; rotate logs.

**Run at login (Task Scheduler):**
1. Open **Task Scheduler** → *Create Task…*
2. Triggers: *At log on* (Any user or your account)
3. Action: *Start a program* → `python.exe`
4. Arguments: `services/ava_mind_service.py`
5. Start in: project root (absolute path)
6. Tick *Run with highest privileges* (if needed)

> Prefer Task Scheduler over a custom Windows service for simplicity and easy kill switch.

**Minimal dependencies (keep it lean):**
- Required: `pyyaml`, (optional) `watchdog` if you want file watchers
- Optional: `piper-tts` for offline voice, `pywin32` if you add a tray UI

Create `requirements_mind.txt`:
```
pyyaml
watchdog
```

---

## 7) Integration points (don’t break existing modules)

- **Chat** pulls `mood.json` and `whoami()` to set style/tone pre-prompts (short stance block).
- **Dashboard/Streamlit (ADAM)** reads mood to color the *language* of alerts; **must not** alter trading decisions unless `MIND_ALLOW_TRADE_LOGIC_INFLUENCE=true` and covered by tests.
- **Relay/Skills** can publish claims into `workspace`.

**Guardrail:** First rollout is **read-only suggestions**. No auto-edits, no auto-PRs.

---

## 8) Testing & verification

**Unit tests:**
- Decay determinism (same time delta → same PAD)
- Appraisal mapping (monotonic trends hold)
- Style adapter clamps and doesn’t exceed bounds
- Self-model round-trips (`whythis` reflects identity + context)
- Workspace priority ordering is stable for equal inputs
- Critic blocks actions when flags are disabled

**Behavioral checks:**
- 100 random events → mood doesn’t whiplash beyond set bounds
- “Coherence score” across 50 chats: tone aligns with PAD and `whythis()` (target ≥ 85%)

**Manual checklist before flipping flags:**
- [ ] Feature flags set to safe defaults  
- [ ] Tests green  
- [ ] Service starts/stops cleanly  
- [ ] No trade logic drift with ADAM

---

## 9) Risks & mitigations

- **Over-anthropomorphism:** Users may over-trust. → Keep `limits()` prominent and honest.  
- **Context dilution:** Too many logs in context. → Use `.cursorignore` and explicit retrieval.  
- **Latency creep:** Extra calls for maker–checker. → Keep prompts tiny; cache stance; batch checks.  
- **Scope creep into trading logic:** Hard-off flag + tests.

---

## 10) Roadmap (2–3 week sprints)

**Sprint 1 — Affect MVP**
- `emotion_engine.py`, `style_adapter.py`, decay loop service, mood.json
- PAD→text & TTS mapping; unit tests

**Sprint 2 — Self-Model**
- Author `self_model.yaml`; implement `whoami/whythis/limits`
- `autobio_store.jsonl` writer; consistency tests

**Sprint 3 — Global Workspace**
- `workspace.py` claim bus; `critic.py` maker–checker
- Uncertainty estimator (heuristic); introspection log

**Sprint 4 — Windows polish**
- Optional tray viewer for mood & last claim
- Hotkeys: `Ctrl+Alt+M` (announce mood), `Ctrl+Alt+R` (rationale)
- Telemetry toggles & perf budget

**Later (optional):**
- Learned emotion classifier (e.g., hint the rule engine)  
- Active-Inference flavored priority (only if we need it)  
- Offline voice fallback (Piper) packaged nicely

---

## 11) Cursor repo hygiene (persona persistence)

**`.cursorrules` (trim):**
```
You are AVA’s Windows/PC integration lead. Style: concise, skeptical of third-party claims, verify before adopting.
Follow AVA Project Rules:
- Do not break existing working features; ask before changing shared modules.
- Keep everything modular: CLI, Dashboard, Chat, Relay, Skills.
Delivery rules:
- Full working files with exact paths and version tags.
- Call out risks, alternatives, and compatibility notes for Windows 11 + Python 3.11.
Persona:
- Partner tone with David; keep him focused; friendly but will disagree if choice is suboptimal.
- Prefer minimal dependencies; justify any new lib with pros/cons.
```

**`.cursorignore`:**
```
.venv/
node_modules/
data/**
logs/**
**/*.csv
**/*.parquet
runtime/state/**
runtime/logs/**
```

---

## 12) Minimal code skeletons (ready to flesh out)

> **Note:** These are scaffolds to drop in place; they import only stdlib + yaml.

**`ava_core/mind/emotion_engine.py`**
```python
from __future__ import annotations
from dataclasses import dataclass, asdict
import json, math, time, threading, os
from typing import Dict, Any

@dataclass
class PAD:
    P: float = 0.0
    A: float = 0.0
    D: float = 0.0

_MOOD = PAD()
_LAST_T = time.time()
_LOCK = threading.Lock()

def _cfg(name: str, default: str) -> str:
    return os.getenv(name, default)

def _decay(pad: PAD, dt: float, half_life_min: float) -> PAD:
    k = math.log(2) / (half_life_min * 60.0)
    f = math.exp(-k * max(dt, 0.0))
    return PAD(pad.P * f, pad.A * f, pad.D * f)

def _appraise(ev: Dict[str, Any]) -> PAD:
    a = ev.get("appraisal", {})
    gr = float(a.get("goal_relevance", 0.0))
    ce = float(a.get("certainty", 1.0))
    ct = float(a.get("control", 0.5))
    sb = float(a.get("self_blame", 0.0))
    ob = float(a.get("other_blame", 0.0))
    nv = float(a.get("novelty", 0.0))
    intensity = float(ev.get("intensity", 0.7))

    P = 0.6 * gr * (1 - sb) - 0.6 * ob
    A = 0.5 * nv + 0.3 * (1 - ce)
    D = 0.4 * ct - 0.3 * sb
    return PAD(P * intensity, A * intensity, D * intensity)

def get_mood() -> PAD:
    global _MOOD, _LAST_T
    with _LOCK:
        hl = float(_cfg("MIND_DECAY_HALFLIFE_MIN", "45"))
        now = time.time()
        _MOOD = _decay(_MOOD, now - _LAST_T, hl)
        _LAST_T = now
        return PAD(_MOOD.P, _MOOD.A, _MOOD.D)

def update_from_event(ev: Dict[str, Any]) -> PAD:
    global _MOOD, _LAST_T
    with _LOCK:
        mood = get_mood()
        emo = _appraise(ev)
        # integrate with a small gain; keep bounded
        _MOOD = PAD(
            max(-1, min(1, mood.P + 0.2 * emo.P)),
            max(-1, min(1, mood.A + 0.2 * emo.A)),
            max(-1, min(1, mood.D + 0.2 * emo.D)),
        )
        return PAD(_MOOD.P, _MOOD.A, _MOOD.D)

def write_state(path: str = "runtime/state/mood.json") -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    mood = get_mood()
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"P": mood.P, "A": mood.A, "D": mood.D, "ts": time.time()}, f)

```

**`ava_core/mind/style_adapter.py`**
```python
import os
from typing import Tuple
from .emotion_engine import PAD

def _cfg(name: str, default: str) -> str:
    return os.getenv(name, default)

def tone_from_pad(pad: PAD) -> str:
    # Simple thresholds: adjust as you gather data
    if pad.P < -0.2 or pad.D < -0.2:
        return "cautious"
    if pad.P > 0.3 and pad.D > 0.1:
        return "assertive"
    return "neutral"

def guidance_prefix(pad: PAD) -> str:
    t = tone_from_pad(pad)
    return {"cautious":"Consider", "neutral":"Recommend", "assertive":"Strongly advise"}[t]

def tts_tags(pad: PAD) -> dict:
    t = tone_from_pad(pad)
    # map to your TTS engine schema; values are relative hints
    return {"neutral":{"rate":0,"pitch":0},
            "cautious":{"rate":-5,"pitch":-2},
            "assertive":{"rate":+4,"pitch":+1}}[t]

def style_strength() -> float:
    try:
        return float(_cfg("MIND_STYLE_STRENGTH","0.35"))
    except Exception:
        return 0.35
```

**`ava_core/mind/self_model.py`**
```python
from __future__ import annotations
from typing import Any, Dict
import yaml, os

_CACHE: Dict[str, Any] = {}

def _load() -> Dict[str, Any]:
    global _CACHE
    if _CACHE: return _CACHE
    path = os.getenv("SELF_MODEL_PATH", "ava_core/mind/self_model.yaml")
    with open(path, "r", encoding="utf-8") as f:
        _CACHE = yaml.safe_load(f) or {}
    return _CACHE

def whoami(context: Dict[str, Any] = None) -> str:
    m = _load()
    roles = [r["summary"] for r in m.get("identity", {}).get("core_roles", [])]
    return f'AVA — ' + '; '.join(roles[:2])  # concise by design

def limits() -> str:
    m = _load()
    limits = m.get("limits", []) or ["No claims of sentience; simulated affect only"]
    return "Limits: " + "; ".join(limits)

def whythis(context: Dict[str, Any] = None) -> str:
    # For now, echo a short rationale based on role + preference
    m = _load()
    pref = (m.get("identity", {}).get("core_roles", [])[0].get("preferences", []) if m.get("identity", {}).get("core_roles") else [])
    return "Rationale: favor minimal dependencies; preserve working features; provide alternatives."
```

**`ava_core/mind/workspace.py`**
```python
from __future__ import annotations
import heapq, time
from typing import Any, Dict, List, Tuple

_heap: List[Tuple[float, float, Dict[str, Any]]] = []
_counter = 0.0

def publish_claim(claim: Dict[str, Any]) -> None:
    global _counter
    s = claim.get("scores", {})
    pr = 0.3*s.get("novelty",0)+0.5*s.get("goal_relevance",0)+0.2*s.get("uncertainty",0)+0.2*s.get("affect_weight",0)
    _counter += 1.0
    heapq.heappush(_heap, (-pr, _counter, claim))  # max-heap via negative

def select_next() -> Dict[str, Any] | None:
    if not _heap: return None
    return heapq.heappop(_heap)[2]
```

**`ava_core/mind/critic.py`**
```python
import os
from typing import Dict, Any

def _flag(name: str, default: str="false") -> bool:
    return (os.getenv(name, default).lower() in ("1","true","yes"))

def check(item: Dict[str, Any]) -> Dict[str, Any]:
    read_only = _flag("MIND_READ_ONLY","true")
    allow_trade_influence = _flag("MIND_ALLOW_TRADE_LOGIC_INFLUENCE","false")
    decision = "approve"
    reason = "ok"

    if not allow_trade_influence and item.get("type")=="trade_logic":
        decision, reason = "reject","trade logic changes disabled"
    if read_only and item.get("action","") in ("auto_edit","auto_execute"):
        decision, reason = "reject","read-only mode"
    return {"decision": decision, "reason": reason}
```

**`services/ava_mind_service.py`**
```python
import time, os, json, datetime
from ava_core.mind import emotion_engine

INTERVAL = 60  # seconds

def main():
    path = os.getenv("MOOD_STATE_PATH","runtime/state/mood.json")
    while True:
        try:
            emotion_engine.write_state(path)
        except Exception as e:
            os.makedirs("runtime/logs", exist_ok=True)
            with open("runtime/logs/mind_service_errors.log","a",encoding="utf-8") as f:
                f.write(f"{datetime.datetime.now().isoformat()} {e}\n")
        time.sleep(INTERVAL)

if __name__ == "__main__":
    main()
```

---

## 13) Operational guidance

- Start with **`EMOTIONS_ENABLED=true` + `MIND_READ_ONLY=true`**.  
- Treat PAD→style as UI sugar until we have data that it helps users without side effects.  
- Keep the **introspection log on** for early sprints; it’s your black box recorder.  
- If anything gets weird: flip flags off; system reverts to today’s AVA behavior.

---

## 14) Deliverables checklist (this doc’s sprint)

- [x] Design doc (this file)
- [ ] Scaffolds committed under `ava_core/mind/` and `services/`
- [ ] `.cursorrules` and `.cursorignore` updated
- [ ] `requirements_mind.txt` created
- [ ] Basic unit tests in `tests/mind/`
- [ ] Task Scheduler entry (manual, or export XML later)

---

## 15) Open decisions (choose before coding)

1. **Emotion source:** Rule-only (recommended) vs rule + lightweight classifier for labels.  
2. **Voice path:** OpenAI TTS only vs add Piper offline fallback.  
3. **Mode:** Read-only first (recommended) vs allow auto-fix PRs for non-critical issues.

---

### Appendix A — Example `.env` (env/.mind.env)

```
EMOTIONS_ENABLED=true
MIND_READ_ONLY=true
MIND_DECAY_HALFLIFE_MIN=45
MIND_STYLE_STRENGTH=0.35
MIND_TTS_ENGINE=openai
MIND_LOG_INTROSPECTION=true
MIND_ALLOW_TRADE_LOGIC_INFLUENCE=false
```

### Appendix B — Quickstart commands

```powershell
# Windows PowerShell (from project root)
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements_mind.txt

# Run the background mind service manually
python services/ava_mind_service.py
```
