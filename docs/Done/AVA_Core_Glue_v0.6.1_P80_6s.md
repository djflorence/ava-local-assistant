
# AVA v0.6.1 — Core Glue Update
**Date:** 2025-08-08 • **Owner:** David / AVA Core  
**Targets:** Windows 11, Python 3.11 • **SLO:** P80 ≤ 6.0s (overall); target P95 ≤ 6.0s for standard turns  
**Builds on:** v0.6 Core Glue (Orchestrator & Contracts)

> Scope: add **typed policy directives**, **ask_memory conflict resolution**, a clear **prefs.changed live‑reload pattern**, and a **Runner dry‑run preview API** for Maker–Checker. Minimal, reversible, and safe.

---

## 0) Delta vs. v0.6 (TL;DR)
- `safe_context()` now returns a **PolicyBundle** (typed directives), not just booleans.
- `ask_memory()` gains a **deterministic scorer** + **contradiction handling** and a strict **news‑citation rule**.
- **Live reload** documented: debounced `prefs.changed` → idempotent `apply_prefs()` pattern with versioning.
- **Runner `preview_plan()`** is mandatory before Apply; Maker–Checker UI blocks until preview arrives.

---

## 1) Policy Output — Typed Directives
```python
# policy.py
from dataclasses import dataclass
from typing import Optional, List

@dataclass
class BanterDirective:
    allow: bool
    max_intensity: int                 # 0..3
    allowed_flavors: List[str]         # e.g., ['dry','playful','sarcastic_mild']
    tokens_max: int                    # e.g., 20
    sarcasm_allowed: bool

@dataclass
class NudgeDirective:
    allow: bool
    budget_remaining: int
    min_gap_minutes: int
    next_allowed_at: float             # epoch seconds

@dataclass
class ToastDirective:
    allow: bool
    respect_focus_assist: bool
    overlay_fallback: bool

@dataclass
class AdminDirective:
    allow: bool
    require_maker_checker: bool
    elevation_required: bool

@dataclass
class BudgetDirective:
    nli_enabled: bool
    selfcheck_enabled: bool
    fun_enabled: bool
    curiosity_enabled: bool

@dataclass
class PolicyBundle:
    banter: BanterDirective
    nudge: NudgeDirective
    toast: ToastDirective
    admin: AdminDirective
    budget: BudgetDirective
```

**Mapping rules (defaults):**
- If `ctx.flags` contains any of `clarifier|admin|risky|bad_news|high_contradiction` → `banter.allow=False`.
- If admin/elevated → `admin.require_maker_checker=True`; `admin.elevation_required=True` when UAC needed.
- Curiosity allowed only if mood gate passes (P ≥ −0.1, A ≤ 0.6) **and** budget > 0.
- Budget auto‑degrades (NLI → selfcheck → fun → curiosity) when rolling p95 > 6.0s.
- Toasts allowed; `respect_focus_assist` follows your env; overlay fallback enabled when toasts are suppressed.

Back‑compat: expose derived booleans for legacy consumers until they migrate.

---

## 2) Unified Memory API — Scoring & Conflict Resolution
**Call:** `ask_memory(query, ctx) -> MemoryAnswer`

**Trust table (base):**
- `persona: 1.0` > `reflections: 0.9` > `mem_news: 0.8` > `recent_cache: 0.6` > `local_rag: 0.5`

**Score (per snippet):**
```
score = trust(source) 
        + recency_bonus(days)         # +0.3 (<7d), +0.15 (<30d), else 0
        + topical_relevance           # 0..0.3 from cosine to query/anchors
        + engagement_bonus            # 0..0.2 if user engaged with this item/topic
```

**Conflict policy:**
- **Personal facts/preferences:** `persona/reflections` win over external news.
- **External claims:** `mem_news` wins over reflections *if newer* and has URL+date.
- **US politics:** require two independent sources within 48h; otherwise downgrade and do not promote (stays in cache).
- When NLI‑lite flags contradiction among top snippets, return both; mark `conflicts`, and prefer the **higher overall score** as `best`.

**Output schema:**
```python
class MemoryAnswer(TypedDict):
    snippets: list[dict]     # text, source_type, url?, date?, score
    best: dict               # chosen snippet
    conflicts: list[tuple[dict,dict]]  # pairs that disagree
```

**Reply rule:** if citing `mem_news` or `recent_cache`, **print date + source**.

---

## 3) Live Reload — prefs.changed Pattern
**Conductor behavior:**
- On incoming file/env change → parse + validate → compute **version hash** → **debounce 150 ms** → emit `prefs.changed(prefs, version)`.

**Module contract:**
```python
# contracts.py
class PrefsConsumer(Protocol):
    def apply_prefs(self, prefs: Prefs, version: str) -> None
```
**Consumer rules:**
- **Idempotent:** keep `last_version`; skip if unchanged.
- **Non‑blocking:** do not rebuild heavy state inline; schedule async tasks.
- **Scoped:** only read your subtree (e.g., Charm reads `fun.*`, Curiosity reads `curiosity.*`).
- **Safe points:** Conversationalist re‑reads at **finalize**; Runner at **plan render**.

**Acceptance:** switching profiles (serious/playful/focus) updates behavior within **one turn** without latency spikes.

---

## 4) Runner Dry‑Run Preview (Maker–Checker)
**Client API (runner_client.py):**
```python
@dataclass
class PlanPreview:
    steps: list[dict]             # e.g., {driver:'powerpoint', action:'export_pdf', args:{...}}
    blast_radius: str             # human summary, e.g., "creates 1 file at …"
    diffs: list[dict]             # {path:'…', op:'create|modify|move|delete', size_delta:+1234}
    elevation_required: bool
    undo_plan: list[dict]         # inverse steps
    consent: str                  # 'low'|'medium'|'high'
    est_duration_ms: int

def preview_plan(plan: dict) -> PlanPreview: ...
```

**Renderer rules:**
- **Apply is disabled** until `preview_plan()` resolves or times out with a safe error.
- Always show **blast radius, diffs, elevation badge, undo summary**, and **consent level**.
- On Apply, log `audit_id`; **Undo** executes `undo_plan`.

**Acceptance:** preview returns in **≤200 ms p95** for supported actions; no Apply without preview (UI + API guard).

---

## 5) Updated Acceptance Criteria (additions)
- **PolicyBundle:** module logs show typed directives received each turn; banter intensity never exceeds `max_intensity`; sarcasm obeys `sarcasm_allowed`.
- **ask_memory:** conflicting snippets are detected and surfaced; replies citing news always include **date+source**.
- **Live reload:** switching profiles updates tone/fun/curiosity within one turn; no long GC pauses or CPU spikes.
- **Maker–Checker:** every Apply preceded by a preview; Undo succeeds for FS ops; elevation prompts occur **only** when preview said so.

---

## 6) Env Flags (new/updated)
```env
POLICY_TYPED_OUTPUT=true
MEM_CONFLICT_CHECK=true
PREFS_DEBOUNCE_MS=150
RUNNER_PREVIEW_REQUIRED=true
RUNNER_PREVIEW_TIMEOUT_MS=800
LATENCY_SLO_P80_MS=6000
DEGRADE_P95_MS=6000```

---

## 7) Minimal Stubs (for implementers)
```python
# policy.py
def safe_context(ctx) -> PolicyBundle:
    # build BanterDirective/NudgeDirective/...
    return PolicyBundle(...)

# memory/resolve_conflicts.py
def resolve(snippets, ctx) -> MemoryAnswer:
    # score, nli-lite, conflicts; enforce date+source rule
    return answer

# runner_client.py
def preview_plan(plan) -> PlanPreview:
    # enumerate steps, compute diffs, consent, undo, elevation
    return PlanPreview(...)
```

**Done.** These tweaks make the core glue precise enough to guide tone, safe enough to trust actions, and consistent enough that modules react correctly when settings change—without touching the 5s budget.
