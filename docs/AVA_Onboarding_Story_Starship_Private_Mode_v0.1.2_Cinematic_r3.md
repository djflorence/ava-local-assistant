
# AVA Onboarding Story — v0.1.2 “Starship Private Mode (Cinematic)”
**Date:** 2025-08-08 • **Owner:** David / AVA Core  
**Scope:** Private, sci-fi themed choose-your-own-adventure onboarding that learns tone, habits, interests, and risk posture—**without forms**.  
**Latency Policy:** *Story-only* SLO (cinematic): **P80 ≤ 8.5s**, **P95 ≤ 11.0s**, **hard cap 12s**. Global chat SLOs unchanged.

---

## 0) Executive Summary
- An 8-beat **sci-fi episode** aboard the starship *A.V.A.* where choices (chips + optional free-text) map to **structured memories** and a **Style Fingerprint** that immediately refines AVA’s tone and behavior.
- **Private Mode** by default: per-beat consent — **Add to Vault / Add to General / Just this chat / Skip** — with optional local encryption (DPAPI).
- **Flexible story timing** (Cinematic) only for `STORY_BEAT`: quick first byte + chip render (≤1.2s), then richer narration and smarter question selection using the extra budget.
- Clean integration with the v0.7 stack: new `STORY_BEAT` finalizer, mood/policy gates, unified memory API, and no new heavy deps.

---

## 1) Goals & Non-Goals
**Goals**
- Gather durable prefs (tone, humor, apps, curiosity topics, risk posture, voice) in a **fun** way.
- Build/update a **Style Fingerprint** (brevity, formality, emoji/snark tolerance, example preference, avg sentence length).
- Store via the **unified memory API** (no parallel stores); support a **Private Vault** flag.
- Respect **mood/policy gates**; pause on admin/risky/clarifier contexts.
- Ship in 2 PRs + 72h soak; no regressions to global SLOs.

**Non-Goals (v0.1.2)**
- No live web calls, no TTS narration, no deep branching epics.
- No Maker–Checker; this feature never changes system state outside memory.

---

## 2) User Experience (one episode ≈ 5–8 minutes)
- Each beat shows a short scene + **3–5 chips**; optional free-text box (“say it your way”).  
- Under the beat: **Consent strip** → **Add to Vault** (default for personal), **Add to General**, **Just this chat**, **Skip**.  
- After a write: an **Undo** chip for 30s.  
- End: **Summary Card** lists new/updated memories (both stores) with **Edit** buttons.

**Pause/Resume**
- If gates fail (admin/risky/clarifier/bad_news or mood low-pleasure/high-arousal), episode **pauses** and later offers a **Resume** toast/chip.

---

## 3) Content (sci-fi flavor)
**Episode:** *“Pre-Flight Checks aboard the A.V.A.”* — **8 beats**

1) **Bridge — Role Assignment**  
   Chips: *Explorer / Engineer / Diplomat / Freelancer* → base tone + app affinity.
2) **Armory — Loadout** (pick two)  
   *Excel / VS Code / PowerPoint / Browser / Explorer* → driver priorities.
3) **Comms Bay — Discipline**  
   *Short & direct / Balanced / Detailed* (+ free-text) → brevity/formality/examples.
4) **Crew Lounge — Camaraderie**  
   *Dry quips / Straight-laced / Surprise me* → fun intensity, sarcasm_allowed.
5) **Observation Deck — Quiet Hours**  
   *Mornings / Afternoons / Nights / Varies* → DND, curiosity timing.
6) **Sensor Array — Interests Radar**  
   *AI trends, AGI, Space, US politics, Sci-fi* (weights) → curiosity tastes.
7) **Engineering — Risk Protocol**  
   *Ask first / Low-risk default / I’ll confirm risky stuff* → maker-checker strictness.
8) **Captain’s Ready Room — Personal Log** *(open-ended)*  
   Prompt: *“Personal log: what three things have you been obsessed with lately?”* → interests + style fingerprint.

Authoring rules: prompts ≤ **50 words**, 1–2 **info_goals** per beat, friendly free-text fallback.

---

## 4) Open-Ended “Ask Anything” (coverage-driven)
- Maintain a **question bank** (≈ 80–120 prompts) with domains (bio, routines, prefs, values, don’ts, goals, rewards, creative tastes).  
- Each prompt maps to 1–2 **info_goals** / memory keys.  
- **Coverage engine** picks next prompt from the least-covered domains; goes deeper only by opt-in (“Go deeper”) or if user chose **Add to Vault** twice in a row.

**Sensitivity tiers**
- **Neutral** (apps, tone, general hobbies) → default **General** store.  
- **Personal** (routines, favorites, mild bio) → default **Vault**.  
- **Sensitive** (finance/PII/health/intimate) → **never auto-store**; present **Add to Vault (encrypted)** or **Just this chat**. Free-text gets **redacted summaries** unless “verbatim” is explicitly chosen.

---

## 5) Data Model
**Unified memory write (same API for both stores)**
```
key, value, source="onboarding_story", confidence: 0.5–1.0,
evidence, last_updated, ttl_days,
vault: { enabled: bool, encrypted: bool, access_tag: "private" }
```

**Confidence/TTL defaults**
- Chip → `0.9` (TTL **365d General / 540d Vault**)  
- Free-text inference → `0.7` (TTL **180d General / 365d Vault**)  
- Edited in summary → `1.0` (TTL reset)

**Pinned (General)**
- `tone.brevity`, `tone.formality`, `fun.intensity`, `fun.sarcasm_allowed`  
- `curiosity.tastes`, `voice.tldr_enabled`, `maker_checker.strictness`  
- `work.apps.priority[excel|vscode|powerpoint|browser|explorer]`, `dnd.hours`

**Vault examples (Private)**
- `favorites.music`, `favorites.food`, `topics.avoid`, `pet_peeves`  
- `routines.morning`, `routines.night`, `motivation.rewards`  
- `relationships.communication_style` *(redacted summary unless “verbatim” selected)*

(Optional) Windows DPAPI for `vault.encrypted=true` at rest.

---

## 6) Style Fingerprint (immediate effect)
Fields: `brevity`, `formality`, `emoji_tolerance`, `snark_tolerance`, `example_pref`, `avg_sentence_len`.  
Updates from chips + free-text and feeds **Style Blender** on the **next normal turn** (visible brevity/accents shift).

---

## 7) Finalizer & Gates
- New finalizer: **`STORY_BEAT`**.
- **Picker rule (YAML, high-level):** choose `STORY_BEAT` when `onboarding.enable=true`, `allow_nudge=true`, **mood gate** (P ≥ −0.1, A ≤ 0.6), and **Chips health=ok**; skip on `admin|risky|clarifier|bad_news|high_contradiction`.
- Logs: `story.beat_shown`, `story.choice_made`, `story.memory_write`, `story.undo`, `story.episode_done`, `policy_denied_story`.

---

## 8) Latency & “Cinematic” Timing (story-only)
- **SLO:** **P80 ≤ 8.5s**, **P95 ≤ 11.0s**, **hard cap 12s** (applies only when finalizer=`STORY_BEAT`).  
- **First byte deadline:** **≤ 1.2s** (opening line + chips + consent strip).  
- **Progressive send:** if narration polishing runs long, ship the beat now and follow with the flair line by ~9–11s.  
- **Prefetch:** pick/cache the next beat while waiting for your choice.  
- **Degrade for story:** drop **flair → extra banter → long aside** if we’re near cap; **never** drop consent UI.

**Env flags**
```env
STORY_SLO_P80_MS=8500
STORY_SLO_P95_MS=11000
STORY_HARD_CAP_MS=12000
STORY_PROGRESSIVE_SEND_ENABLE=true
STORY_FIRST_BYTE_DEADLINE_MS=1200
STORY_POLISH_BUDGET_MS=2000
STORY_PREFETCH_NEXT_BEAT=true
```

---

## 9) Privacy Controls
- Default **Private Mode**: story values never leave disk; telemetry records counts, not content.  
- Consent defaults: **Vault** for personal beats (e.g., Personal Log), **General** for neutral prefs.  
- **Undo** (30s) and **Edit** in summary; Vault can be **purged** from a settings panel.  
- Optional: enable `vault_encryption=true` for DPAPI at rest.

---

## 10) Telemetry & Metrics
- Episode completion %, beats/episode, memory writes/episode, undo rate, story P50/80/95, **time-to-first-chip**, progressive follow-up rate, coverage of info_goals.  
- **No content** values in logs; only keys/metadata (store, confidence, ttl).

---

## 11) Acceptance Criteria
- **Completion:** ≥ 6/8 beats finished in ≤ 10 minutes.  
- **Learning:** ≥ 10 memory entries updated (≥ 4 pinned), **confidence ≥ 0.7**.  
- **Immediate effect:** next normal turn reflects new Style Fingerprint (brevity/accents).  
- **Privacy:** Vault respected by default for personal prompts; optional encryption works when enabled; no story content in telemetry.  
- **Latency:** STORY_BEAT **P80 ≤ 8.5s**, **P95 ≤ 11.0s**; **first byte ≤ 1.2s**; hard cap 12s.  
- **Gating:** no beats during admin/risky/clarifier; mood gate respected; resume prompt appears within a reasonable window.

---

## 12) Rollout (2 PRs + soak)
**PR1 — Engine, Content, Vault**
- Add story engine interfaces; episode YAML + question bank; info_goals map.  
- Consent strip, Undo, Summary Card (with Edit).  
- Unified memory writes with `vault.enabled` & optional `vault.encrypted`.  
- Flags off by default: `ONBOARDING_ENABLE=false`.

**PR2 — Finalizer, Style, Cinematic timing**
- Wire `STORY_BEAT` rule; pause/resume; progressive send; prefetch.  
- Hook Style Fingerprint → Style Blender; add story-only SLO flags.  
- Flip `ONBOARDING_ENABLE=true`; **72h soak**.

**Soak checks**
- Coverage trending up; undo rate acceptable; **time-to-first-chip** steady; story SLOs green.

---

## 13) Config (prefs/env)
```yaml
# prefs.yaml
onboarding:
  enable: true
  theme: "sci-fi"
  episode_length: 8
  private_mode: true
  banter_level: "medium"
  vault_encryption: false     # set true to use DPAPI
  allow_open_ended: true
```
```env
FINALIZER_STORY_ENABLE=true
ONBOARDING_ENABLE=true
STORY_DEFAULT_BEATS=8
STORY_MAX_BEATS=10
STORY_RESUME_COOLDOWN_MIN=30
STORY_PRIVATE_MODE=true
STORY_VAULT_ENCRYPTION=false
# Story SLOs
STORY_SLO_P80_MS=8500
STORY_SLO_P95_MS=11000
STORY_HARD_CAP_MS=12000
STORY_PROGRESSIVE_SEND_ENABLE=true
STORY_FIRST_BYTE_DEADLINE_MS=1200
STORY_POLISH_BUDGET_MS=2000
STORY_PREFETCH_NEXT_BEAT=true
```

---

## 14) Deliverables Checklist (for your team)
- [ ] Episode YAML (8 beats) + question bank + info_goals map  
- [ ] Consent strip + Undo + Summary Card (Edit)  
- [ ] Unified memory write with Vault flags (+ optional DPAPI)  
- [ ] `STORY_BEAT` finalizer + policy rule + mood/policy gates  
- [ ] Style Fingerprint → Style Blender hook (next-turn effect)  
- [ ] Story SLO flags + progressive send + prefetch  
- [ ] Telemetry/dashboard tiles (no content logging)  
- [ ] Smoke tests (time-to-first-chip, consent paths, gating, immediate style effect)
