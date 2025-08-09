
# AVA Conversationalist — 5-Second API Tier + Voice **(+ Style Blender)**
**Integrated with Consciousness v3**  
**Version:** v0.4.3 • **Date:** 2025-08-08 • **Owner:** David / AVA Core  
**Target:** Windows 11, Python 3.11 • **Audio/RTC:** Not required (Voice Access for input)

> v0.4.3 merges v0.4.2 (Conversationalist + Voice + Consciousness integration) with a **Tone Blender** that adapts AVA’s tone to **mood (PAD)** and **subject matter**—without extra latency. Everything is feature-flagged and reversible.

---

## 0) Executive Summary (what changed vs v0.4.2)
- Added **Style/Tone Blender** (`modules/mind/style_blender.py`) that chooses a **base tone + one accent** with **intensity (0–3)** and **formality**, shaped by **domain** (code/plan/decision/bad_news/etc.) and **PAD mood**.  
- Finalize step now injects a **~40-token `TONE:` directive** (concrete rules: sentence length, hedging, risks section, alternatives policy, emoji/snark caps).  
- Keeps clarifier ambiguity score + mood-shaped threshold and the rest of the 5-second pipeline **unchanged**.  
- Adds a small **preferences YAML** (your defaults included below) and env flags.  
- Logging/metrics extended: `{base, accent, intensity, domain, PAD}` per turn.  
- **Voice engines finalized:** **OpenAI TTS** primary with **SAPI fallback** (system default). 2s timeout → fallback; failures are silent; AVA never reads full replies in External mode.

**Latency:** unchanged (selection is local + deterministic); still **p95 ≤ 5.0s**.  
**Safety:** tone cannot override guardrails; high-risk turns auto-add a Skeptical accent.

---

## 1) Architecture (delta)
```
modules/
  convo/
    ... (unchanged: rerank, clarifier, selfcheck, nli_lite, graph, examples)
  mind/
    style_adapter.py     # legacy PAD→stance (kept for fallback)
    style_blender.py     # NEW: base+accent selection, intensity, smoothing
  voice/
    ... (unchanged: signals + optional TL;DR)
runtime/
  logs/
    tone.log             # NEW: per-turn tone directive + PAD + domain
```
**Call-site change:** In the finalize step, call `style_blender.choose_tone(domain, PAD, risk, prefs, last_state)` and inject the returned `TONE:` directive into the prompt header before drafting **or** as a post-draft edit block (both are supported; default = header injection).

---

## 2) Per-Turn Pipeline (unchanged timings; added tone step)
**T+0 ms** → preprocess; update summary + graph; launch **draft / rerank / clarifier / example** in parallel.  
**T+1.5–2.4 s** → if clarifier lands, send that; else fold anchors/example.  
**T+2.4–3.8 s** → self-check if risky; optional alt-draft reconcile.  
**T+3.8–5.0 s** → NLI-lite if time; **Style Blender** selects tone; finalize; micro-summary; **queue voice** (signals/summary).

**Degrade gracefully:** no tone step may delay send; if blender fails, fall back to PAD stance.

---

## 3) Style/Tone Blender (how it decides)
- **Inputs:** `domain` (detected each turn), `PAD={P,A,D}`, `risk` score, `prefs` (user defaults), `last_state` (EMA for smoothing).  
- **Outputs:** `base` tone, optional `accent`, `intensity 0–3`, `formality`, and a compact **ToneDirective**.

### 3.1 Domains (simple, fast)
`code_cli, planning, decision, bad_news, help_request, brainstorm, social`

### 3.2 Palette (base + one accent max)
`direct, friendly, professional, playful, empathetic, coaching, skeptical, diplomatic, technical, terse, storyteller, socratic`

### 3.3 Rules (defaults)
- **Domain → accent (force):**  
  `code_cli→technical 0.8`, `planning→professional 0.5`, `decision→socratic 0.5`, `bad_news→skeptical 0.8`, `help_request→empathetic 0.6`, `brainstorm→playful 0.6`, `social→friendly 0.4`  
- **Mood shaping (adds to accent scores):**  
  `+0.5·max(0,−P)→empathetic`, `+0.5·max(0,1−D)→diplomatic`, `+0.4·risk→skeptical`, `+0.3·max(0,A)→terse`, `+0.3·max(0,−A)→storyteller`  
- **Base override:** keep your base tone; override only if `domain_force ≥ 0.7` and base isn’t compatible.  
- **Intensity:** `round(clamp(1 + 1.5·risk + 0.5·A, 0, 3))`, smoothed (EMA; step ≤ 1/turn).  
- **Hysteresis:** prevent flip-flop of base/accent within 3 turns.  
- **Safety:** on high risk, **Skeptical** accent may replace **Playful**/**Storyteller**.

### 3.4 What the model sees (example; ≤40 tokens)
```
TONE:
Base=Friendly; Accent=Technical; Intensity=2; Formality=Neutral.
Short sentences. Offer options only if ambiguous.
Add a “Risks & Assumptions” section. One emoji max; avoid slang.
END TONE
```

---

## 4) Default Conversation Preferences (your picks)
```yaml
tone_profile:
  base: friendly
  formality: neutral
  lock_base_for_thread: true
  max_accents: 1
  intensity_step_max: 1

tone_rules:
  emoji: sparingly
  snark: medium
  risk_callouts: section
  offer_alternatives: on_ambiguous

auto_switching:
  on_high_risk: skeptical
  on_user_frustration: empathetic
  on_code_or_cli: technical
  on_bad_news: empathetic

followup_chips: ["more_detail", "add_risks", "give_examples"]

code_defaults:
  language: powershell
  platform_assumptions: windows
  safety_preview_first: true

micro_example_domains:
  - windows_file_ops
  - powershell_safety
  - excel_fixes
  - office_exports
  - vscode_tasks
  - planning_next_steps
```

> You can change these at runtime via a small `/prefs` command or a settings pane; they serialize to `runtime/state/prefs.yaml`.

---

## 5) Env Flags (new/updated)
```env
# Style blender
BLEND_ENABLE=true
TONE_BASE=friendly
TONE_ACCENT_AUTO=true
TONE_FORMALITY=neutral          # casual|neutral|formal
TONE_INTENSITY_MAX=3
BLEND_STEP_MAX=1
LOCK_BASE_FOR_THREAD=true

# Conversationalist core (unchanged)
CONVO_GLOBAL_SOFT_BUDGET_MS=4200
CONVO_P95_HARD_BUDGET_MS=5000
CONVO_AMBIGUITY_THRESHOLD=0.55
CONVO_CLARIFIER_TIMEOUT_MS=1000
CONVO_SELFCHECK_TIMEOUT_MS=1000
CONVO_NLI_TIMEOUT_MS=700
CONVO_RERANK_TIMEOUT_MS=900
CONVO_ANCHOR_MAX=3
CONVO_EXAMPLE_MAXTOK=60

# Voice behavior (External reader + signals/TL;DR only)
VOICE_MODE=External
VOICE_TLDR_ENABLED=true
VOICE_TLDR_MIN_WORDS=180
VOICE_MAX_SECONDS=6
VOICE_DND_DEFAULT=false

# Engines: primary + fallback (system default SAPI)
VOICE_ENGINE_PRIMARY=openai
VOICE_ENGINE_FALLBACK=sapi
VOICE_TIMEOUT_MS=2000
VOICE_FAIL_SILENT=true
# Optional: leave empty to use Windows default
VOICE_SAPI_VOICE_ID=
```

---

## 6) Acceptance Targets (added for tone)
- **Consistency:** base tone changes **≤1** time per 10-turn thread unless domain_force ≥ 0.7.  
- **Perceived quality:** human eval prefers blended tone ≥ **75%** vs. PAD-only baseline on 100 mixed turns.  
- **Risk communication:** ≥ **90%** of risky turns include a “Risks & Assumptions” section.  
- **Latency:** still p95 ≤ **5.0s** (tone selection ≤1 ms).

---

## 7) Tests
- **Unit:** domain detection → expected accent/base; intensity smoothing; hysteresis; risk overrides.  
- **Golden chats:** same prompts rendered with PAD-only vs. Blender; confirm structure and tone diffs.  
- **A/B log:** measure clarifier rate, option coverage, and user “helpful” ratings pre/post blender.

---

## 8) Roll-in Steps (small PR)
1) Add `style_blender.py` + config (`runtime/state/prefs.yaml`).  
2) Wire finalize step to include `TONE:` directive; keep flag to fall back to `style_adapter`.  
3) Extend Debug tab to show `{domain, PAD, base, accent, intensity}` per turn.  
4) Ship 10 golden conversations to spot regressions.  
5) Flip `BLEND_ENABLE=true` by default after 48h soak if metrics green.

---

## 9) Everything else from v0.4.2 (unchanged)
- **Clarifier & ambiguity** (with mood-shaped threshold), **self-check**, **NLI-lite**, **anchors/graph/summaries**, and **voice (signals + optional TL;DR)** remain exactly as specced in v0.4.2.  
- Feature flags and guardrails are intact; no added dependencies.
