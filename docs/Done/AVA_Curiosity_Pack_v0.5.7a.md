
# AVA Curiosity Pack — Interests & Windows Toast Pings
**Version:** v0.5.7 • **Date:** 2025-08-08 • **Owner:** David / AVA Core  
**Builds on:** v0.4.3 (Conversationalist + Style Blender), v0.5.x (Runner/Tray)

> Give AVA **real interests** and a polite nudge habit. She asks **one timely, specific question** and offers a **relevant action**—even if chat isn’t open—using Windows toasts. Your picks are locked: **AGI** (not AIG), **8 pings/day**, **Windows-only toasts**, and **do not respect Focus Assist**.

---

## 0) TL;DR — What ships
- **Tastes (topics):** `ai_trends`, `ai_news`, `agi`, `space_discoveries`, `us_politics`, `sci_fi`  
- **Budget:** up to **8 curiosity pings/day**, **≥30 min** gap, **ask + offer** mode  
- **Out-of-chat delivery:** **Windows toasts** via the tray agent (chat can be closed)  
- **Focus Assist:** **ignored by default** (we still surface pings with a tray overlay if toasts are suppressed)  
- **Safety:** never fires during `clarifier, admin, risky, bad_news, high_contradiction`; mood gate prevents pings if you seem frustrated or rushed
- **News → memory:** **Auto-promote ON** with caps (**5/day**, **2/topic**, **20 min** spacing); **US politics requires two sources**; replies show **date+source**.

---

## 1) Architecture
```
modules/
  mind/
    curiosity.py           # topic selection, gates, prompt builder
runtime/
  state/
    tastes.yaml            # your topics + weights
    curiosity_ledger.jsonl # log of pings, clicks, mutes, dwell
services/
  tray_agent/
    toast_bus.py           # Windows toast + overlay fallback
```
- **curiosity.py** runs on a timer (every 5 min) and on **idle triggers** (daily first turn, post-task).  
- **tray_agent** posts a toast; if toast is blocked/suppressed, shows a **tray overlay** (own window near the tray) so it’s still visible.

---

## 2) Triggers & Gates
### 2.1 Idle triggers
- `daily_first_turn` (first session activity per day)  
- `post_task` (after an Apply completes with success)

### 2.2 Hard “never” contexts
`clarifier, admin, risky, bad_news, high_contradiction` (shared with Charm Pack/Blender)

### 2.3 Mood gate (from PAD-lite)
- Only ping if **P ≥ -0.1** (not frustrated) and **A ≤ 0.6** (not rushed)

### 2.4 Budgets & cooldowns
- **Daily budget:** 8 pings/day  
- **Min gap:** 30 minutes between pings  
- **Per-topic cooldown:** ≥3 hours between pings on the same topic  
- **Adaptive throttle:** if you ignore **3** consecutive pings, drop to **2/day** until you engage again

---

## 3) Windows toasts (out-of-chat)
**Toast layout:**  
- **Title:** short topic (e.g., “AI trends: model capabilities”)  
- **Body:** one crisp question (≤100 chars) + one offer line (≤60 chars)  
- **Buttons:** **Open Chat**, **Snooze 1h**, **Mute Topic**  
- **Earcon:** optional 100–200 ms WAV (obeys system volume)

**Focus Assist ignored:**  
- We attempt to post the toast regardless. If Windows suppresses it, the tray agent shows a **custom overlay** (click-through to open chat).

**Payload (conceptual):**
```json
{
  "topic":"ai_trends",
  "title":"AI trends: model capabilities",
  "question":"Quick take—should we trust synthetic evals yet?",
  "offer":"Open today’s AI brief?",
  "actions":[
    {"id":"open_chat","label":"Open Chat","deeplink":"ava://open?topic=ai_trends"},
    {"id":"snooze","label":"Snooze 1h"},
    {"id":"mute_topic","label":"Mute topic"}
  ]
}
```

---

## 4) Prompt style (ask **and** offer)
- **Question:** one specific, conversational hook (≤100 chars).  
- **Offer:** one concrete action (open a curated brief thread, open VS Code project, start a timer, etc.).  
- **Tone:** *Friendly + Coaching* via Style Blender; no jokes if mood is low.

**Examples by topic:**
- **ai_trends:** “Tiny question: are agents getting useful—or just louder?” • Offer: “Skim today’s agent evals?”  
- **ai_news:** “Worth a peek: new safety red-team report dropped. Curious?” • Offer: “Open the short brief?”  
- **agi:** “Your bet: incremental AGI via tool-use, or a big architectural jump?” • Offer: “Open a compare-notes thread?”  
- **space_discoveries:** “JWST found something odd in early galaxies—want the 30s version?” • Offer: “Open the snapshot?”  
- **us_politics:** “Budget talk heating up—want a neutral 60s rundown?” • Offer: “Open a fact-only brief?”  
- **sci_fi:** “Off-duty brain: one fresh novella rec or skip?” • Offer: “Show the rec?”

> *Note:* content sourcing can be **generic** at first (no live fetch). We can add a background fetcher later behind a flag.

---

## 5) Learning what you like
- Every ping logs `{topic, prompt_id, delivered, clicked, snoozed, muted, dwell_ms}` in `curiosity_ledger.jsonl`.  
- Topics with **≥2 accepts in 14 days** get **+weight**; **≥2 mutes/skips** get **–weight** (cooldown 7 days).  
- Manual commands: `/tastes add sci_fi`, `/tastes mute us_politics`, `/tastes reset`.

---

## 6) Config (your choices baked in)
```yaml
curiosity:
  enable: true
  tastes: [ai_trends, ai_news, agi, space_discoveries, us_politics, sci_fi]
  daily_budget: 8
  min_gap_minutes: 30
  per_topic_cooldown_hours: 3
  mode: ask_and_offer
  quiet_hours: "none"
  never_on: [clarifier, admin, risky, bad_news, high_contradiction]
  mood_gate: { min_P: -0.1, max_A: 0.6 }
  adaptive_throttle: { ignores_to_trigger: 3, reduced_budget: 2 }
```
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

### 6.1) News → Memory Auto‑Promote (ON by default)
**What it does:** Promotes high-signal brief items into long‑lived memory (`mem_news`) so AVA can recall them later—**with caps and corroboration.**

- **Gates:** promote when cited+engaged, repeat interest within 14 days, or topic marked **Track this** (still capped).
- **Caps:** max **5** promotions/day total; max **2** per topic/day; **≥20 min** between promotions.
- **Quality:** must include **URL + published date**; **US politics** requires **two independent sources** within 48h; lightweight **NLI‑lite** contradiction check when budget allows.
- **Expiry:** news memory TTL **90 days** (rolls up to a topic digest if many items). Replies always include **date + source** when citing.

```env
# Auto‑promote (news -> memory)
NEWS_AUTOPROMOTE=true
NEWS_AUTOPROMOTE_DAILY_CAP=5
NEWS_AUTOPROMOTE_TOPIC_CAP=2
NEWS_AUTOPROMOTE_MIN_GAP_MIN=20
NEWS_AUTOPROMOTE_WINDOW_DAYS=14

# Quality & compliance
NEWS_REQUIRE_SOURCE=true
NEWS_REPLY_REQUIRE_DATE=true
NEWS_POLITICS_REQUIRE_2_SOURCES=true
NEWS_NLI_LITE_CHECK=true

# TTLs
NEWS_CACHE_TTL_DAYS=7
NEWS_INDEX_TTL_DAYS=30
NEWS_MEMORY_TTL_DAYS=90
```


---

## 7) Acceptance tests
- **Auto‑promote caps:** ≤5 promotions/day, ≤2/topic/day, and ≥20‑min spacing enforced.
- **Politics corroboration:** US politics promotions require two independent sources within 48h.
- **Budget:** max 8 pings/day, min 30 min between; per-topic cooldown respected.  
- **Context:** 0 pings during clarifier/admin/risky/bad_news/high_contradiction.  
- **Delivery:** toast or overlay appears within **≤300 ms** of trigger; buttons work.  
- **Learning:** after 3 engages on a topic, its weight increases; after 3 mutes, it decreases.  
- **No latency impact:** chat p95 still ≤5.0s (curiosity runs in tray/background).

---

## 8) Risks & mitigations
- **Noise:** 8/day can feel busy. *Mitigation:* adaptive throttle; one-click **Mute topic**; `/tastes` commands.  
- **Focus Assist bypass:** in meetings, overlays may distract. *Mitigation:* quick tray toggle **“Pause curiosity for 1 hour.”**  
- **Politics topic:** can be contentious. *Mitigation:* default to **neutral/brief** tone; always allow **Mute topic** instantly.

---

## 9) Implementation steps (2 short PRs)
1) **curiosity.py**: topic weights, gates, selection; prompt builder; ledger write.  
2) **tray_agent**: toast payload + overlay fallback; handle `open_chat`, `snooze`, `mute_topic`.  
3) Wire `/tastes` and a **tray toggle**: *Pause 1h* / *Resume*.

**Done.**
