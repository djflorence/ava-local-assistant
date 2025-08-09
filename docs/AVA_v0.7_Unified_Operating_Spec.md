
# AVA v0.7 — Unified Operating Spec (All-in-One)
**Date:** 2025-08-08 • **Owner:** David / AVA Core  
**Targets:** Windows 11, Python 3.11 • **SLO:** P80 ≤ **6.0s** overall; complex turns allowed up to P95 ≤ **7.5s** (hard cap 10s)  
**Builds on:** v0.4.3 Conversationalist + Style Blender; v0.5.x Runner/Drivers; v0.5.4–0.5.7 Charm/Curiosity; v0.6.x Core Glue

> One document that ties everything together: orchestrator, typed policy, mood, flexible finalizers, Maker–Checker preview, curiosity with news memory, shared UI, live reload, and observability. Feature-flagged, auditable, and reversible.

---

## 0) Executive Summary
- **Latency/SLO:** Global **P80 ≤ 6.0s**; “complex” turns (≤20%) have **P95 ≤ 7.5s** and **hard cap 10s**. Optional **progressive send**.  
- **Typed Policy:** `safe_context()` returns a **PolicyBundle** (Banter/Nudge/Toast/Admin/Budget/**Affect**).  
- **Mood:** PAD-lite engine feeds tone, humor, nudges, and UI emphasis (cheap + deterministic).  
- **Flexible Finalizers:** Auditable `finalizer_policy.yaml` picks *how* we answer (Plan, News Brief, Answer, Chips, Clarifier, Progressive).  
- **Safety:** **Runner `preview_plan()` is required** before Apply; plan finalizer gated by self-check (or low-radius exception).  
- **Curiosity:** Windows toasts with overlay fallback; **8/day**; **ask+offer**; **auto-promote news to memory** with caps + two-source rule (US politics).  
- **Memory:** `ask_memory()` scores sources, resolves conflicts, and **always prints date+source** for news.  
- **UI:** Shared **Maker–Checker**, **Goal/Contract**, **Chips**, **News Brief** components with health gating.  
- **Live reload:** unified `prefs.yaml` with profiles; debounced `prefs.changed` + idempotent `apply_prefs()` pattern.  
- **Observability:** standard events/metrics; **degrade chain** when slow (NLI → Self-check → Fun → Curiosity).

---

## 1) Architecture (thin glue, strong seams)
```
ava_core/
  conductor.py        # async event hub + TurnContext
  contracts.py        # Events, IDs, Directives dataclasses
  policy.py           # safe_context(ctx) -> PolicyBundle
  prefs.py            # unified prefs loader + live reload + profiles

modules/
  convo/              # draft/rerank/clarifier/examples/self-check/NLI; finalize via finalizer_choice
  mind/               # style_blender, mood (affect), charm, curiosity
  runner/             # preview_plan(); apply/undo; emits audit events
  ui/                 # maker_checker renderer; goal/contract; chips; news brief

runtime/
  state/prefs.yaml            # unified prefs
  state/finalizer_policy.yaml # auditable decision tree
  cache/briefs/               # daily topic briefs (news)
  index/news.chroma           # optional ephemeral index
  logs/                       # events.jsonl, metrics.json, runner_audit.jsonl, mood.log, finalizer_trace.jsonl
```
**IDs:** `thread_id`, `turn_id`, `event_id`, `audit_id`, `memory_id` (UUIDv7).

---

## 2) Policy & Directives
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
**Rules:** risky/clarifier/bad_news/contradiction → `banter.allow=False`; plans require Maker–Checker; curiosity needs mood gate (P ≥ −0.1, A ≤ 0.6) and budget > 0; toasts allowed with overlay fallback; degrade chain: **NLI → Self-check → Fun → Curiosity**.

---

## 3) Mood Engine (PAD-lite)
- **Signals:** text cues, outcomes (success/error/undo), latency spikes, context flags; optional `/mood` override.  
- **Smoothing:** EMA α=0.25; hysteresis; decay over ~8 turns.  
- **Effects:** empathetic on low-P; terse on high-A; guidance on low-D; humor suppressed on low-P; curiosity only if P/A within gates.

Env:
```env
AFFECT_ENABLE=true
AFFECT_EMA_ALPHA=0.25
AFFECT_LOW_P_THRESHOLD=-0.2
AFFECT_HIGH_A_THRESHOLD=0.6
AFFECT_LOW_D_THRESHOLD=-0.2
AFFECT_DECAY_TURNS=8
```

---

## 4) Finalizer Choice (auditable policy)
**Finalizers:** `EXEC_ANSWER`, `CLARIFIER`, `PLAN_MAKER_CHECKER`, `NEWS_BRIEF`, `ACTION_CHIPS`, `PROGRESSIVE`.

`runtime/state/finalizer_policy.yaml`
```yaml
version: 1
priority_order: [CLARIFIER, PLAN_MAKER_CHECKER, NEWS_BRIEF, ACTION_CHIPS, EXEC_ANSWER, PROGRESSIVE]
rules:
  - id: need_clarifier
    if: ["ctx.flags.clarifier == true"]
    choose: CLARIFIER

  - id: safe_plan
    if_all:
      - "ctx.risk <= 0.35"
      - "policy.admin.require_maker_checker == true"
      - "ui.health.maker_checker == 'ok'"
      - "runner.preview.ready == true"
      - "policy.budget.selfcheck_enabled == true"
    choose: PLAN_MAKER_CHECKER
    else_if:
      - id: small_plan_when_selfcheck_off
        if_all:
          - "policy.budget.selfcheck_enabled == false"
          - "runner.preview.ready == true"
          - "runner.preview.blast_radius == 'low'"
          - "runner.preview.elevation_required == false"
        choose: PLAN_MAKER_CHECKER

  - id: news_brief_safe
    if_all:
      - "memory.has_news == true"
      - "ui.health.news_brief == 'ok'"
      - "policy.budget.nli_enabled == true"
      - "memory.news_topics != ['us_politics'] or memory.politics_two_sources == true"
    choose: NEWS_BRIEF

  - id: action_chips_when_app_known
    if_all:
      - "ui.health.chips == 'ok'"
      - "ctx.app.known == true"
    choose: ACTION_CHIPS

  - id: default_exec
    choose: EXEC_ANSWER

  - id: progressive_if_late
    if_all:
      - "eta_ms > 7500"
      - "env.PROGRESSIVE_SEND_ENABLE == true"
    choose: PROGRESSIVE
```

**Trace log:** `runtime/logs/finalizer_trace.jsonl` per turn.

Env:
```env
UI_HEALTH_POLL_SEC=60
FINALIZER_TRACE_ENABLE=true
FINALIZER_REQUIRE_SELFCHECK_FOR_PLAN=true
FINALIZER_REQUIRE_NLI_FOR_NEWS=true
FINALIZER_ALLOW_LOW_RADIUS_PLAN_WHEN_SELFCHECK_OFF=true
FINALIZER_LOW_RADIUS_DEFINITION=create_only,workspace_scope,size_lt_5mb
```

---

## 5) Maker–Checker & Runner (safety-first)
**Runner client:**
```python
@dataclass
class PlanPreview:
    steps: list[dict]; blast_radius: str; diffs: list[dict]
    elevation_required: bool; undo_plan: list[dict]; consent: str; est_duration_ms: int

def preview_plan(plan: dict) -> PlanPreview: ...
```

**Renderer rules:** Apply disabled until preview; show blast radius/diffs/elevation/undo/consent; log `audit_id`; Undo uses `undo_plan`.  
**Preflight:** for dominant action, start `preview_plan()` in parallel (≤800ms target).

Env:
```env
RUNNER_PREVIEW_REQUIRED=true
RUNNER_PREVIEW_TIMEOUT_MS=800
RUNNER_PREFLIGHT_ON_SUGGESTED_ACTION=true
```

---

## 6) Memory & News
**ask_memory(query, ctx)** returns `{snippets, best, conflicts}`.  
- **Trust:** persona(1.0) > reflections(0.9) > mem_news(0.8) > recent_cache(0.6) > local_rag(0.5).  
- **Score:** +recency, +topical relevance, +engagement.  
- **Conflicts:** personal facts beat news; external claims—newer mem_news wins if sourced; **US politics** needs 2 sources in 48h; NLI-lite pairs disagreements.  
- **Reply rule:** when citing news, **print date + source**.

**Auto-promote (ON by default):** promote when cited+engaged, repeat interest (14d), or topic tracked; **caps** 5/day, 2/topic/day, 20-min spacing; TTL 90d; roll-up digests for bursts.

Env:
```env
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
```

---

## 7) Curiosity (Windows toasts; interests wired)
Topics: `ai_trends, ai_news, agi, space_discoveries, us_politics, sci_fi`.  
Budget: **8/day**, ≥30-min gap, 3h per-topic cooldown; **ask+offer**; overlay fallback when Focus Assist suppresses toasts; buttons: **Open Chat**, **Snooze 1h**, **Mute topic**; adaptive throttle to 2/day if 3 ignores.

Env:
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

## 8) Conversation, Tone, Charm & Engagement
- **Style Blender:** base tone + one accent; **ToneDirective** injected (≤40 tokens); mood adjusts snark/terse/empathetic.  
- **Charm Pack (v0.5.5):** humor with guardrails; **semantic relevance gate**; sarcasm experimental; cooldowns; shadow-mode A/B.  
- **Engagement (concrete):** Warm-Start, Magic Paste, App Chips, Win Toast + Undo (flags as needed).

---

## 9) Voice
OpenAI TTS **primary**, SAPI **fallback** (system default). External mode (signals/TL;DR only), 2s timeout, fail-silent.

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

## 10) Unified Prefs & Live Reload
Single `prefs.yaml` with profiles (`serious`, `playful`, `focus`).  
Conductor **debounces 150ms** and emits `prefs.changed(prefs, version)`.  
Modules implement `apply_prefs(prefs, version)` (idempotent, non-blocking, scoped). Conversationalist re-reads at **finalize**; Runner at **plan render**.

Env:
```env
PREFS_DEBOUNCE_MS=150
PREFS_LIVE_RELOAD=true
```

---

## 11) Observability & Degrade Chain
Events: `turn, nudge_sent, toast_click, plan_applied, undo, news_promoted, banter_shown, policy_denied`.  
Metrics: **P50/P80/P95/P99** for **All/Standard/Complex**, chip CTR, nudge accept, promotions/day, Undo count, Tone base+accent.  
Degrade chain when slow: **NLI → Self-check → Fun → Curiosity**; banner lists what was disabled.

Env:
```env
DEGRADE_CHAIN=NLI,SELFCHECK,FUN,CURIOSITY
DEGRADE_P95_MS=6000
```

---

## 12) Per-Turn Timeline (6s, parallelized)
- **0–300ms:** preprocess, mood update, launch draft/rerank/examples/clarifier.  
- **0.3–2.2s:** draft streams; clarifier may fire; begin Runner preflight if suggesting an action.  
- **2.2–4.4s:** fold anchors (≤4), examples; self-check (≤1.2s) if risky; build Decision Trace.  
- **4.4–5.5s:** NLI-lite (≤1.0s) on 2–3 claims; resolve memory conflicts; blend tone; build finalizer.  
- **5.5–6.0s:** polish (news date+source, tiny example), chips, voice signals; **send**.  
- **Progressive send:** if ETA > 7.5s, send exec now, follow with preflight/trace by 9s.

---

## 13) Acceptance Criteria (summary)
- **Latency:** All **P80 ≤ 6.0s**; Standard **P95 ≤ 6.0s**; Complex **P95 ≤ 7.5s**; **hard cap 10s**; Complex ≤20%.  
- **Policy:** Typed directives honored (intensity/flavors/budgets); finalizer trace logged each turn.  
- **Mood:** low-P suppresses banter; high-A shortens sentences; low-D boosts guidance/Undo emphasis.  
- **Finalizers:** Plan requires self-check (or low-radius exception); News Brief requires NLI; Chips only when app known; Progressive sends on time.  
- **Maker–Checker:** no Apply without preview; blast radius/diffs/elevation/undo shown; Undo works.  
- **Curiosity:** ≤8/day; ≥30-min gap; overlay fallback used; mute/snooze function.  
- **Memory:** news citations include date+source; US politics promotions require two sources; caps enforced.  
- **UI Health:** components pass smoke/snapshot tests; degraded components are skipped by picker.  
- **Rollback:** single flag disables orchestrator; system continues.

---

## 14) Rollout (2–3 PRs)
**PR1 — Core & Mood**: Conductor, PolicyBundle, prefs live-reload, PAD-lite + logs.  
**PR2 — Maker–Checker & Memory**: Runner `preview_plan()`, UI gating, preflight; `ask_memory()` scoring + conflicts; news citation rule.  
**PR3 — Finalizers/UI readiness**: decision tree YAML + trace logs; UI smoke/snapshot tests; progressive send.
**Soak 72h.** Monitor SLO & policy_denied counts; tweak policy YAML without code changes.

---

### Appendix A — Env (consolidated)
```env
# Budgets / SLO / Degrade / Progressive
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
DEGRADE_CHAIN=NLI,SELFCHECK,FUN,CURIOSITY
DEGRADE_P95_MS=6000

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
AFFECT_LOW_D_THRESHOLD=-0.2
AFFECT_DECAY_TURNS=8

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

# Curiosity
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

# Voice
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

# Finalizers / UI Health
UI_HEALTH_POLL_SEC=60
FINALIZER_TRACE_ENABLE=true
FINALIZER_REQUIRE_SELFCHECK_FOR_PLAN=true
FINALIZER_REQUIRE_NLI_FOR_NEWS=true
FINALIZER_ALLOW_LOW_RADIUS_PLAN_WHEN_SELFCHECK_OFF=true
FINALIZER_LOW_RADIUS_DEFINITION=create_only,workspace_scope,size_lt_5mb
```
