
# AVA Conversationalist — Charm Pack **Safety & Relevance Upgrade**
**Version:** v0.5.5 • **Date:** 2025-08-08 • **Owner:** David / AVA Core  
**Builds on:** v0.5.4 (Charm Pack with Guardrails) + v0.4.3 (Style Blender)

> Goal: keep humor **noticeable** and **safe**, avoid misreads, and cut “forced” jokes. No new API calls, still within **5s p95**.

---

## 0) What changed vs v0.5.4 (tl;dr)
- **Sarcasm is marked *experimental*** in settings and docs; one-tap disable.  
- Added a **semantic relevance gate** (token-light) so banter must be *about* the current topic.  
- **Staleness controls**: rotation, cooldowns, and per-user variety to avoid repeating the same gag.  
- Optional **locale/fluency sensitivity**: tone softens for non‑English or uncertain fluency (overrideable).  
- Set up **A/B “shadow mode”** to test lines silently before we show them.  
- Roadmap hook for **dynamic one-liners** later (tiny local model) without breaking guardrails.

---

## 1) Misinterpretation risk (sarcasm) — mitigations
- **Label & switch:** Sarcasm is **Experimental** in `/prefs`, shown in the UI. Toggle at any time.  
- **Locale/fluency softening (optional):** if `locale != en` or `fluency=uncertain`, switch sarcasm → **playful** and reduce intensity by 1.  
- **Content boundaries:** keep v0.5.4 guardrails (no jokes on clarifiers/admin/risky/bad_news/high_contradiction; no punching down; no personal barbs).

### Flags
```env
FUN_SARCASM_EXPERIMENTAL=true
FUN_SARCASM_DEFAULT=true          # on by default, but clearly labeled
FUN_LOCALE_SAFETY=true            # soften for non-English / uncertain fluency
FUN_INTENSITY_LOCALE_DELTA=-1
```

---

## 2) Semantic relevance gate (prevent “forced” jokes)
**Heuristic, token-light, local:**
- Extract top nouns/verbs from the **final answer** and the **user turn** (simple regex + POS-lite or rule-based split).  
- Compute **overlap score** (Jaccard on lowercased noun/verb sets + anchor keywords).  
- Require: `overlap ≥ 0.2` **or** the template contains a slot we can fill with a current **entity/task** (from conversation graph).  
- If fails, **skip banter**.

### Flags
```env
FUN_RELEVANCE_GATE=true
FUN_RELEVANCE_MIN_JACCARD=0.20
FUN_REQUIRE_SLOT_IF_LOW_SIM=true
```

### Pseudocode
```python
def relevant_enough(user_text, answer_text, anchors, tpl):
    U = key_terms(user_text) | key_terms(anchors)    # nouns/verbs from anchors
    A = key_terms(answer_text)
    j = jaccard(U, A)
    if j >= MIN_JACCARD: return True
    return tpl.has_slot and fillable_from_graph(tpl)
```

---

## 3) Staleness & variety (no “same joke again”)
- **Per-template cooldown:** don’t reuse the same `template_id` within the last **10** shown banters.  
- **Context rotation:** cycle through flavors (`dry`, `playful`, `sarcastic_mild`) respecting your preferences.  
- **Per-user salt:** seed selection with a user salt so repeated scenarios vary over time.

### Flags
```env
FUN_TEMPLATE_COOLDOWN=10
FUN_FLAVOR_ROTATION=true
FUN_SELECTION_SALT=user        # user|thread|random
```

---

## 4) Shadow mode (A/B test safely)
- **Shadow generate:** choose a banter line but **do not show it**; log `kept=false, shadow=true`.  
- Show real banter on **50%** of eligible turns initially; adjust via env.  
- Collect reactions (chips: **Funny**, **Meh**, **Not OK**, **Mute jokes**).

### Flags
```env
FUN_SHADOW_MODE=true
FUN_SHADOW_RATE=0.50
FUN_FEEDBACK_CHIPS=true
```

**Acceptance:** show rate ramps only if ≥80% of feedback is “Funny” or “OK” and 0 “Not OK” in blocked contexts.

---

## 5) Template pack refresh (avoid staleness)
- Add **topic slots** in templates: `{app}`, `{file}`, `{task}`; filled from the conversation graph.  
- Monthly **pack refresh** with review; old lines retired via `deprecated=true`.

**Template example:**
```json
{"id":"succ_003","context":"success","flavor":"dry","intensity_max":2,"text":"{task} finished. I resisted adding confetti. Barely."}
```

---

## 6) Future: dynamic one-liners (safe generation)
**Phase v0.5.6 (optional, behind a flag):**
- Tiny **local** model (distilled small LLM) or constrained API call to generate a one-liner given `{topic, tone, flavor}`.  
- **Guardrails:** max 20 tokens, content filters (no sensitive topics), **relevance gate must pass**, and **shadow mode first**.  
- Falls back to template if time is tight or guardrail fails.

### Flags (future)
```env
FUN_DYNAMIC_ENABLE=false
FUN_DYNAMIC_PROVIDER=local_onnx       # or api
FUN_DYNAMIC_TIMEOUT_MS=120
```

---

## 7) Acceptance tests (additions)
- **Relevance:** with off-topic user turns, banter insertion rate ≤5%.  
- **Variety:** no template repeats within last 10 banters (100/100 trials).  
- **Locale softening:** when `locale!=en`, sarcasm usage drops ≥80% unless user overrides.  
- **Feedback loop:** “Not OK” → disables sarcasm for the thread; “Mute jokes” → `FUN_ENABLE=false` for thread.

---

## 8) Minimal interfaces (updates)
```python
maybe_banter(context, pad, risk, prefs, main_words, user_locale, anchors, graph) -> Optional[str]

# new helpers
relevant_enough(user_text, answer_text, anchors, tpl) -> bool
choose_template(context, flavor, intensity, history, user_salt) -> Template
record_banter_feedback(tag_id, reaction) -> None
```

---

## 9) Default config (merged)
```env
# Core
FUN_ENABLE=true
FUN_INTENSITY_DEFAULT=2
FUN_ALLOW_SARCASM=true
FUN_MAX_TOKENS=20
FUN_MIN_MAIN_WORDS=40
FUN_CONTEXTS_ON=brainstorm,social,success,waiting,light_planning,answer_tag
FUN_CONTEXTS_OFF=clarifier,admin,risky,bad_news,high_contradiction

# Safety & relevance
FUN_SARCASM_EXPERIMENTAL=true
FUN_LOCALE_SAFETY=true
FUN_INTENSITY_LOCALE_DELTA=-1
FUN_RELEVANCE_GATE=true
FUN_RELEVANCE_MIN_JACCARD=0.20
FUN_REQUIRE_SLOT_IF_LOW_SIM=true

# Variety
FUN_TEMPLATE_COOLDOWN=10
FUN_FLAVOR_ROTATION=true
FUN_SELECTION_SALT=user

# A/B
FUN_SHADOW_MODE=true
FUN_SHADOW_RATE=0.50
FUN_FEEDBACK_CHIPS=true
```

---

**Sign-off:** v0.5.5 keeps the charm while cutting misreads and stale jokes: sarcasm is opt-out and clearly labeled, humor must be relevant, lines rotate to avoid repetition, and we can test in shadow before turning it up.
