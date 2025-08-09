
# AVA v0.6.2 — **Integrated Plan** (6s Budget, Typed Policy, Mood, Maker–Checker Preview, Curiosity & Memory)
**Date:** 2025-08-08 • **Owner:** David / AVA Core  
**Targets:** Windows 11, Python 3.11 • **SLO:** P80 ≤ **6.0s** overall; complex turns allowed up to P95 ≤ **7.5s** (hard cap 10s)  
**Builds on:** v0.4.3 Conversationalist + Style Blender; v0.5.x PC Control (Runner + Drivers); v0.5.4–0.5.7 Charm/Engagement/Curiosity; v0.6–0.6.1 Core Glue

> One doc to make AVA feel like **one brain**—and smarter. We wire a tiny orchestrator, **typed policy**, **mood**, **dry‑run previews**, and **curiosity with auto‑promoted news memory**. All feature‑flagged. No RTC needed.


---

## 0) Executive Summary
- **Latency/SLO:** Raise budget to **6.0s**; **P80** overall at 6.0s; “complex” turns (≤20%) get elastic headroom (**P95 7.5s**, hard cap 10s). Optional **progressive send** for very heavy replies.
- **Typed Policy:** `safe_context()` now returns a **PolicyBundle** with **Banter/Nudge/Toast/Admin/Budget/Affect** directives (not just booleans).
- **Mood Engine (PAD-lite):** cheap affect state (P,A,D) feeds tone, humor, nudges, UI emphasis.
- **Maker–Checker safety:** **Runner `preview_plan()` required** before Apply (blast radius, diffs, elevation, undo). Preflight when we suggest an action.
- **Curiosity (Windows toasts):** AVA has **actual interests**; **8/day** pings, ask+offer, tray overlay if Focus Assist silences toasts. **Auto‑promote news to memory** with caps (5/day, 2/topic) and **two‑source rule for US politics**.
- **Memory:** `ask_memory()` scores sources, detects conflicts, and **always prints date+source** for news.
- **Voice:** OpenAI TTS primary + **SAPI fallback** (system default); **External** mode (signals/TL;DR only).


---

## 1) SLOs & Elasticity
**Global SLO:** **P80 ≤ 6.0s** (overall).  
**Class split:**  
- **Standard turns (~80%)** → target **P95 ≤ 6.0s**.  
- **Complex turns (≤20%)** → allow **P95 ≤ 7.5s**, **P99 ≤ 10s**, **hard cap 10s**.

**ComplexityScore** (0..1): pre‑finalize heuristic  
`+0.25` Runner preflight present • `+0.20` NLI+Self‑check both needed • `+0.20` Anchors≥4 or (RAG+mem_news) • `+0.15` long/empathetic (>350 tokens) • `+0.20` multi‑driver suggest.  
Complex if `score ≥ 0.60` (clamped to ≤20% of traffic).

**Progressive send (optional):** send exec answer by ~5.5s, then post the preflight/trace by ~9s if we predict >7.5s.

**Flags**
```env
LATENCY_SLO_P80_MS=6000
LATENCY_SLO_P95_MS_COMPLEX=7500
LATENCY_SLO_P99_MS=10000
ELASTIC_BUDGET_ENABLE=true
ELASTIC_COMPLEXITY_THRESHOLD=0.60
ELASTIC_COMPLEX_MAX_FRACTION=0.20
ELASTIC_HARD_CAP_MS=10000
PROGRESSIVE_SEND_ENABLE=true
PROGRESSIVE_SEND_DEADLINE_MS=5500
PROGRESSIVE_FOLLOWUP_DEADLINE_MS=9000
```


---

## 2) Architecture (thin glue, strong seams)
```
ava_core/
  conductor.py        # async event hub + TurnContext
  contracts.py        # Events, IDs, Directives dataclasses
  policy.py           # safe_context(ctx) -> PolicyBundle (typed)
  prefs.py            # unified prefs loader + live reload (profiles)

modules/
  convo/              # Conversationalist; consumes ToneDirective/UIChips
  mind/               # style_blender, mood (affect), charm, curiosity
  runner/             # service; preview_plan(); emits audit events
  ui/                 # maker_checker renderer; goal/contract; chips

runtime/
  state/prefs.yaml    # one schema (tone/fun/voice/curiosity/...)
  cache/briefs/       # daily topic briefs (news)
  index/news.chroma   # optional ephemeral index
  logs/               # events.jsonl, metrics.json, runner_audit.jsonl, mood.log
```

**IDs everywhere:** `thread_id`, `turn_id`, `event_id`, `audit_id`, `memory_id` (UUIDv7).


---

## 3) PolicyBundle (typed directives)
```python
@dataclass
class BanterDirective:
    allow: bool; max_intensity: int; allowed_flavors: list[str]; tokens_max: int; sarcasm_allowed: bool

@dataclass
class NudgeDirective:
    allow: bool; budget_remaining: int; min_gap_minutes: int; next_allowed_at: float

@dataclass
class ToastDirective:
    allow: bool; respect_focus_assist: bool; overlay_fallback: bool

@dataclass
class AdminDirective:
    allow: bool; require_maker_checker: bool; elevation_required: bool

@dataclass
class BudgetDirective:
    nli_enabled: bool; selfcheck_enabled: bool; fun_enabled: bool; curiosity_enabled: bool

@dataclass
class AffectDirective:
    P: float; A: float; D: float; low_P: bool; high_A: bool; low_D: bool; conf: float

@dataclass
class PolicyBundle:
    banter: BanterDirective; nudge: NudgeDirective; toast: ToastDirective
    admin: AdminDirective; budget: BudgetDirective; affect: AffectDirective
```
**Mapping rules (default):**
- `clarifier|admin|risky|bad_news|high_contradiction` → `banter.allow=False`.  
- Admin/elevated → `require_maker_checker=True` (+ elevation if needed).  
- Curiosity allowed only if mood gate (P ≥ −0.1, A ≤ 0.6) **and** budget>0.  
- Auto‑degrade: **NLI → Self‑check → Fun → Curiosity** when rolling P95 drifts.  
- Toasts allowed; **Focus Assist ignored** for curiosity (overlay fallback on).


---

## 4) Mood Engine (PAD‑lite)
- **Signals:** text cues (frustration/urgency/confidence), outcomes (success/error/undo), latency spikes, context flags; optional manual `/mood` overrides.
- **Smoothing:** EMA α=0.25, hysteresis at thresholds, decay toward 0 over ~8 turns.
- **Effects:**
  - Style Blender → empathetic on low‑P; terse on high‑A; guidance on low‑D.
  - Charm → suppress banter on low‑P or risky contexts.
  - Curiosity → requires P ≥ −0.1 and A ≤ 0.6.
  - Maker–Checker → clearer risk copy + Undo emphasis on low‑D.

**Flags**
```env
AFFECT_ENABLE=true
AFFECT_EMA_ALPHA=0.25
AFFECT_LOW_P_THRESHOLD=-0.2
AFFECT_HIGH_A_THRESHOLD=0.6
AFFECT_LOW_D_THRESHOLD=-0.2
AFFECT_DECAY_TURNS=8
```


---

## 5) Per‑Turn Timeline (6s, parallelized)
**T+0–300 ms**  preprocess, update summary/graph, update mood; launch **draft/rerank/examples/clarifier**.  
**T+0.3–2.2 s** draft streams; clarifier may fire; start **Runner preflight** if we’ll suggest an action.  
**T+2.2–4.4 s** fold anchors (≤4), examples; **self‑check** risk‑gated (≤1.2s); build **Decision Trace** (2 bullets).  
**T+4.4–5.5 s** **NLI‑lite** (≤1.0s) on 2–3 claims; resolve memory conflicts. Style blend with mood. Maker–Checker card (use preflight if ready).  
**T+5.5–6.0 s** polish (news date+source, mini example ≤15 tokens), chips, voice signals, log, **send**.  
**Degrade order:** NLI → self‑check → extra anchor → mini example.  
**Progressive send:** if ETA >7.5s, ship answer at ~5.5s and follow with preflight/trace.


---

## 6) Memory & News (conflict‑aware)
**ask_memory(query, ctx) → MemoryAnswer**  
- **Trust:** persona(1.0) > reflections(0.9) > mem_news(0.8) > recent_cache(0.6) > local_rag(0.5).  
- **Score:** +recency bonus, +topical relevance, +engagement bonus.  
- **Conflicts:** personal facts win over news; external claims—newer **mem_news** wins if sourced; **US politics** needs **two sources within 48h**. NLI‑lite pairs disagreements and returns both.  
- **Reply rule:** when citing news, **print date + source**.

**Auto‑promote to memory (ON):**
- Promote when **cited+engaged**, **repeat interest (14d)**, or topic **Track this** (caps apply).  
- **Caps:** ≤5/day total, ≤2/topic/day, ≥20‑min spacing; TTL 90d; roll‑up digests for bursts.  
- **Paths:** cache briefs (7d), optional index (30d), `mem_news` (90d).


---

## 7) Curiosity (Windows toasts; interests on)
Topics: **AI trends, AI news, AGI, space discoveries, US politics, sci‑fi**.  
Budget: **8/day**, ≥30‑min gap, per‑topic cooldown 3h; **ask + offer** style.  
**Windows only**; **Focus Assist ignored** → tray overlay fallback; buttons: **Open Chat / Snooze 1h / Mute topic**.  
Adaptive throttle to 2/day if 3 pings ignored.

**Flags**
```env
CURIOSITY_ENABLE=true
CURIOSITY_TASTES=ai_trends,ai_news,agi,space_discoveries,us_politics,sci_fi
CURIOSITY_BUDGET_PER_DAY=8
CURIOSITY_MIN_GAP_MIN=30
CURIOSITY_TOPIC_COOLDOWN_HR=3
CURIOSITY_MODE=ask_and_offer
CURIOSITY_QUIET_HOURS=none
CURIOSITY_RESPECT_FOCUS_ASSIST=false
CURIOSITY_ADAPTIVE_THROTTLE=true
CURIOSITY_ADAPTIVE_IGNORES=3
CURIOSITY_ADAPTIVE_FALLBACK_BUDGET=2
```


---

## 8) Maker–Checker & Runner (safety first)
**preview_plan(plan) → PlanPreview** (required)  
- Steps, **blast radius**, **diffs** (create/modify/move/delete), **elevation** badge, **undo_plan**, consent level, ETA.  
- UI: **Apply disabled** until preview arrives; shows audit_id; one‑click **Undo**.

**Preflight:** when we propose one dominant action, start preview in parallel so Apply feels instant.

**Flags**
```env
RUNNER_PREVIEW_REQUIRED=true
RUNNER_PREVIEW_TIMEOUT_MS=800
RUNNER_PREFLIGHT_ON_SUGGESTED_ACTION=true
```


---

## 9) Conversation, Tone, Charm
- **Style Blender:** Base tone + one accent; **ToneDirective** injected (≤40 tokens). Mood tweaks snark/terse/empathetic.  
- **Charm (v0.5.5):** guarded humor; **semantic relevance gate**; sarcasm **experimental**; template cooldowns + shadow‑mode A/B.  
- **Engagement (concrete):** Warm‑Start, Magic Paste, App Chips, Win Toast + Undo (as enabled).


---

## 10) Voice (unchanged behavior, explicit env)
OpenAI TTS primary; **SAPI fallback** (system default). External mode = signals/TL;DR only; no doubles; 2s timeout.

```env
VOICE_MODE=External
VOICE_TLDR_ENABLED=true
VOICE_TLDR_MIN_WORDS=180
VOICE_MAX_SECONDS=6
VOICE_DND_DEFAULT=false
VOICE_ENGINE_PRIMARY=openai
VOICE_ENGINE_FALLBACK=sapi
VOICE_TIMEOUT_MS=2000
VOICE_FAIL_SILENT=true
VOICE_SAPI_VOICE_ID=
```


---

## 11) Unified Prefs & Live Reload
Single `runtime/state/prefs.yaml` with **profiles** (`serious`, `playful`, `focus`).  
**Live reload:** Conductor debounces 150ms and emits `prefs.changed(prefs, version)`.  
Modules implement `apply_prefs(prefs, version)` (idempotent, non‑blocking, scoped). Conversationalist re‑reads at **finalize**; Runner at **plan render**.


---

## 12) Observability & Auto‑degrade
Events: `turn, nudge_sent, toast_click, plan_applied, undo, news_promoted, banter_shown, policy_denied`.  
Metrics: P50/P80/P95/P99 for **All/Standard/Complex**, chip CTR, nudge accept, promotions/day, Undo count, Tone base+accent.

Auto‑degrade chain when slow: **NLI → Self‑check → Fun → Curiosity**; banner lists what was disabled and why.


---

## 13) Env Block (consolidated highlights)
```env
# Budgets / SLO
CONVO_P95_HARD_BUDGET_MS=6000
CONVO_GLOBAL_SOFT_BUDGET_MS=5200
LATENCY_SLO_P80_MS=6000
LATENCY_SLO_P95_MS_COMPLEX=7500
LATENCY_SLO_P99_MS=10000
ELASTIC_BUDGET_ENABLE=true
ELASTIC_COMPLEXITY_THRESHOLD=0.60
ELASTIC_COMPLEX_MAX_FRACTION=0.20
ELASTIC_HARD_CAP_MS=10000
PROGRESSIVE_SEND_ENABLE=true
PROGRESSIVE_SEND_DEADLINE_MS=5500
PROGRESSIVE_FOLLOWUP_DEADLINE_MS=9000

# Checks / anchors
CONVO_AMBIGUITY_THRESHOLD=0.55
CONVO_CLARIFIER_TIMEOUT_MS=1200
CONVO_SELFCHECK_TIMEOUT_MS=1200
CONVO_NLI_TIMEOUT_MS=1000
CONVO_RERANK_TIMEOUT_MS=900
CONVO_ANCHOR_MAX=4

# Mood
AFFECT_ENABLE=true
AFFECT_EMA_ALPHA=0.25
AFFECT_LOW_P_THRESHOLD=-0.2
AFFECT_HIGH_A_THRESHOLD=0.6

# Maker–Checker / Runner
RUNNER_PREVIEW_REQUIRED=true
RUNNER_PREVIEW_TIMEOUT_MS=800
RUNNER_PREFLIGHT_ON_SUGGESTED_ACTION=true

# Memory / News
MEM_CONFLICT_CHECK=true
NEWS_AUTOPROMOTE=true
NEWS_AUTOPROMOTE_DAILY_CAP=5
NEWS_AUTOPROMOTE_TOPIC_CAP=2
NEWS_AUTOPROMOTE_MIN_GAP_MIN=20
NEWS_AUTOPROMOTE_WINDOW_DAYS=14
NEWS_REQUIRE_SOURCE=true
NEWS_REPLY_REQUIRE_DATE=true
NEWS_POLITICS_REQUIRE_2_SOURCES=true
NEWS_NLI_LITE_CHECK=true
NEWS_CACHE_TTL_DAYS=7
NEWS_INDEX_TTL_DAYS=30
NEWS_MEMORY_TTL_DAYS=90

# Curiosity (Windows toasts, ignore Focus Assist)
CURIOSITY_ENABLE=true
CURIOSITY_TASTES=ai_trends,ai_news,agi,space_discoveries,us_politics,sci_fi
CURIOSITY_BUDGET_PER_DAY=8
CURIOSITY_MIN_GAP_MIN=30
CURIOSITY_TOPIC_COOLDOWN_HR=3
CURIOSITY_MODE=ask_and_offer
CURIOSITY_QUIET_HOURS=none
CURIOSITY_RESPECT_FOCUS_ASSIST=false
CURIOSITY_ADAPTIVE_THROTTLE=true
CURIOSITY_ADAPTIVE_IGNORES=3
CURIOSITY_ADAPTIVE_FALLBACK_BUDGET=2

# Voice (OpenAI primary, SAPI fallback)
VOICE_MODE=External
VOICE_TLDR_ENABLED=true
VOICE_TLDR_MIN_WORDS=180
VOICE_MAX_SECONDS=6
VOICE_DND_DEFAULT=false
VOICE_ENGINE_PRIMARY=openai
VOICE_ENGINE_FALLBACK=sapi
VOICE_TIMEOUT_MS=2000
VOICE_FAIL_SILENT=true
VOICE_SAPI_VOICE_ID=
```


---

## 14) Acceptance Criteria
- **Latency:** Overall **P80 ≤ 6.0s**; Standard **P95 ≤ 6.0s**; Complex **P95 ≤ 7.5s**; **hard cap ≤ 10s**; Complex share ≤ 20%.
- **Policy:** Typed directives honored (banter intensity, flavors, budgets); logs show bundle each turn.
- **Mood:** low‑P suppresses banter 100/100; high‑A shortens sentences; UI emphasis adapts on low‑D.
- **Maker–Checker:** no Apply without preview; blast radius/diffs/elevation/undo shown; Undo works for FS ops.
- **Curiosity:** ≤8/day; ≥30‑min gap; overlay fallback used when toasts suppressed; mute/snooze work.
- **Memory/News:** news citations include date+source; US politics promotions require two sources; auto‑promote caps enforced.
- **Observability:** Dashboard shows All/Standard/Complex P50/80/95/99; alerts when SLO breached.
- **Rollback:** single flag disables orchestrator; system still functions.


---

## 15) Rollout Plan (2–3 PRs)
**PR1 — Core & Mood**
- `policy.PolicyBundle`, `conductor`, `prefs` live‑reload, mood engine + logs.
- Wire `safe_context(ctx)` → bundle; expose legacy booleans for transition.

**PR2 — Maker–Checker & Memory**
- Runner `preview_plan()`; UI gating; preflight on suggested action.
- `ask_memory()` scoring + conflict resolution; news date+source rule.

**PR3 — Curiosity polish (if needed)**
- Toast overlay fallback; auto‑promote caps; daily “New in memory” digest.

**Soak 48h.** Auto‑degrade if p95 drifts; trim complex ratio if it creeps past 20%.


---

### Appendix A — Schemas (for implementers)
```python
class MemoryAnswer(TypedDict):
    snippets: list[dict]   # ('text', 'source_type', 'url', 'date', 'score')
    best: dict
    conflicts: list[tuple[dict,dict]]

@dataclass
class PlanPreview:
    steps: list[dict]; blast_radius: str; diffs: list[dict]
    elevation_required: bool; undo_plan: list[dict]; consent: str; est_duration_ms: int
```

**Done.** This is the one doc your other team can ship against—clean seams, clear flags, strong tests, easy rollback.
