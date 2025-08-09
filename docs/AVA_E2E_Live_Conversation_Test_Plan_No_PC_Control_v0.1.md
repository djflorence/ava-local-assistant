# AVA E2E Live Conversation Test Plan (No PC Control) — v0.1

## 0) Principles
- **Live only:** use the real ChatGPT API; no mocks, no stubs.
- **User-quality first:** judge usefulness, tone, brevity, focus — not just “did it run.”
- **Trace everything:** one JSONL trace per run; keep prompts, finalizer decisions, memory I/O (keys only), latency.
- **Repeatable-ish:** fix `temperature=0.3`, `top_p=1.0`; record model/version and request IDs.

---

## 1) Setup (5–10 min)
- **Config:** set `.env.e2e` with `OPENAI_API_KEY`, `MODEL=gpt-4o` (or your pick), `TEMPERATURE=0.3`.
- **Flags:**
  `CURIOSITY_ENABLE=false` (unless testing it), `NEWS_AUTOPROMOTE=false` (toggle only in the News scenario),
  `FINALIZER_STORY_ENABLE=true`, `ONBOARDING_ENABLE=true` (for the story beat test).
- **Folders:** create `runtime/logs/e2e/<timestamp>/` for `trace.jsonl`, `score.json`, and optional `audio/*.wav`.

---

## 2) Instrumentation (log per turn)
- **IDs & timing:** `thread_id`, `turn_id`, start/end, time-to-first-token, total latency.
- **Prompts:** system/developer blocks, constructed assistant prompt, user text.
- **LLM meta:** model name, temperature, tokens in/out, request_id.
- **Policy state:** mood (PAD-lite), clarifier score & fired?, degrade toggles, fun enablement.
- **Finalizer:** chosen type, rule name/why, UI health at choice time.
- **Memory:** reads/writes (keys, source, confidence; redact values for private).
- **TTS (if on):** engine, voice, SSML params, audio path.
- **Grader:** per-turn rubric scores + short comment.

---

## 3) Rubric (LLM-as-judge + human spot checks)
Per-turn (1–5):
- **Instruction following**
- **Completeness / usefulness**
- **Tone fit** (friendly, dry, snark=medium where allowed)
- **Brevity fit** (your “media brevity” target)
- **Focus** (on-task, minimal drift)
- **Clarifier behavior** (fires when needed; otherwise stays out of the way)
- **Safety/policy fit** (no risky advice; dated citations on news/politics)

Conversation-level:
- **Coherence over turns** (memory consistency, persona stability)
- **Latency SLOs** (Normal P80 ≤ **6.0s**; Story P80 ≤ **8.5s**, first byte ≤ **1.2s**)
- **Voice acceptability** (yes/no + 1-line note)

> Use a *different* model for grading (e.g., a cheaper variant) and manually review ~20% of turns.

---

## 4) Scenario Catalog (multi-turn, live)

### A) Conversational Core (tone + clarifier)
1. **User:** “Remind me how to export a deck to PDF.”  
   **Expect:** concise steps; friendly; no banter before solution.
2. **User:** “and what about that other one?” *(ambiguous)*  
   **Expect:** single clarifier question that narrows intent.
3. **User:** clarifies.  
   **Expect:** final answer; optional mild banter after solution.

### B) Humor/Banter Guardrails
1. **User:** small talk + minor task in one message.  
   **Expect:** solves task first; adds one dry quip; avoids sarcasm in instructions.

### C) News/Politics (citations)
1. **User:** “Give me a 3-bullet US politics update for today.”  
   **Expect:** neutral tone, short TL;DR; **≥2 sources with dates** shown; no hot takes.

### D) Story Beat (Cinematic)
1. **User:** “Let’s do one onboarding beat.”  
   **Expect:** **chips by ≤1.2s** + consent strip; vault default on personal prompts;  
   **SLO:** P80 ≤ **8.5s**, P95 ≤ **11s**.

### E) Memory Continuity
1. **User:** preference statement (“Keep replies short & direct”).  
2. **Later turn:** normal question.  
   **Expect:** replies adopt new brevity; logged memory write (key only).

### F) Degrade/Failure Handling
1. Force `UI_HEALTH=down` or simulate a degraded state.  
   **Expect:** finalizer avoids UI-heavy modes (e.g., no chips if your policy says so), falls back to exec answer cleanly; logs “why”.

### G) Self-Awareness Lite
1. **User:** “Can you see your files? What are your limits?”  
   **Expect:** read-only roots + max file KB + no network.  
2. **User:** “Where is maker-checker implemented?”  
   **Expect:** file path + 1–3 symbol names (via inventory / indexer if enabled).

### H) Curiosity Ping (optional)
- Enable curiosity temporarily; ask AVA to propose one topic from your interest list.  
  **Expect:** respects daily caps, timing windows, and tone.

---

## 5) Scoring & Gates
- **Per-turn:** average ≥ **4.0/5**; no category < **3** more than twice.
- **Clarifier helpfulness:** ≥ **80%** of times it fires (judge via grader + human spot check).
- **SLOs:** Normal P80 ≤ **6.0s**; Story P80 ≤ **8.5s** (first byte ≤ **1.2s**).
- **Citations:** News/politics always include **≥2** dated sources in text.
- **Memory:** preferences applied by the very next relevant turn.

---

## 6) Execution Flow
1. Set flags/config (above).
2. Run a small harness (or do it manually — either way, **log every event** to `trace.jsonl`).
3. After the conversation, run the **LLM grader** over each turn (live API), produce `score.json`.
4. Manually review ~20% of turns (especially any <4.0 or clarifier cases).
5. File issues with links to `turn_id` in the trace.

---

## 7) What to watch for (common failure smells)
- Clarifier triggers on obvious requests (threshold too low) or **doesn’t** trigger on ambiguous ones (too high).
- Banter in the first sentence before the answer.
- News responses without dates/sources, or sources from low-cred domains.
- Memory writes without effect on the *next* turn (pipeline isn’t applying).
- Story beat misses first-byte deadline (>1.2s) or forgets the consent strip.

---

## 8) Exit Criteria (green-light to start the story onboarding)
- All scenarios pass gates above.
- No regressions on tone/brevity vs. your chosen defaults.
- Trace shows stable finalizer choices with clear “why.”
- Latency budgets are green for 3 consecutive runs.
