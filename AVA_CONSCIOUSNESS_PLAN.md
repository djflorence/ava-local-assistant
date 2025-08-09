## AVA v3 — Self‑Awareness & Consciousness Roadmap

### Objectives
- Establish a modular, low‑risk path toward “Jarvis‑level” self‑awareness.
- Make improvements measurable (scores, logs) and reversible (toggles, rollbacks).
- Keep existing Chat/Skills/Memory stable; no new heavy deps for Phase 1.

### Guiding principles
- Evidence‑first: every feature has a visible metric and a log line.
- Small edits → smoke test; roll back on regressions.
- Modular: new capability lives in its own `modules/*` file with a UI toggle.
- Windows 11 + Python 3.11 friendly; avoid new native deps unless gated.

---

## Phase 1 (3–5 days): Identity continuity, Reflection, Lightweight mood, Persona

### 1) Identity continuity metrics (per turn)
- Compute 3 scores per assistant reply:
  - Self‑reference consistency (name/origin/capability markers)
  - Memory continuity (does the reply cohere with past facts?)
  - Personality stability (tone vs. defined persona traits)
- Write JSONL to `ava_logs/identity_continuity.jsonl` and show latest in Debug tab.

Deliverables
- `modules/identity_continuity.py` with:
  - `compute_scores(user_text, assistant_text, recent_memories) -> Dict[str, float]`
  - `log_scores(scores: Dict, extra: Dict) -> None`
- Debug panel widget to render last 10 rows + export button.

Acceptance checks
- Scores visible each turn (<150 ms extra latency).
- Log rotates daily and caps at ~5 MB/day.

### 2) Reflection → memory (Reflexion‑lite)
- After each reply, synthesize a short reflection: “what I learned / adjust next time”.
- Store to Chroma with tag `reflection` and a slightly higher weight.
- Nightly merge/prune to dedupe near‑identical reflections.

Deliverables
- `modules/reflection.py` with:
  - `make_reflection(last_user, last_assistant) -> str`
  - `save_reflection(text: str, metadata: Dict) -> None`
  - Optional: `nightly_merge_prune()` (invoked manually for now)

Acceptance checks
- Reflection appears in Memory tab and is retrievable via RAG.
- Next relevant turn shows increased recall of reflections.

### 3) Lightweight mood badge
- Start with rule‑based detector (keywords + basic sentiment) → `mood_state` (joy/sad/anger/neutral).
- Inject `mood_state` as tone hints into the system prompt only (no TTS changes).
- Display current mood in status bar.

Acceptance checks
- Mood toggles on emotive inputs and subtly affects word choice.

### 4) Compact persona injection
- Prepend a minimal identity/tone block to the LLM system message (name, role, tone, backstory anchors).
- Keep it short to reduce dilution risk and minimize token overhead.

Acceptance checks
- Replies maintain friendly, specific, follow‑up style; no generic flattening.

---

## Phase 2 (1–2 weeks): Autobiographical grounding
- Seed 10–20 core autobiographical memories and relationship anchors; mark as `immutable` and weight high.
- Context‑aware recall (balanced injector): weight by context/emotion; ensure diversity (not only recency).
- Add consolidation job to merge near‑duplicates by cosine similarity threshold.

Acceptance checks
- LLM references seeded memories naturally; retrieval mix shows balanced diversity.

---

## Phase 3 (1–2 weeks): Metacognition + internal scratchpad
- Add hidden “plan → critique → answer” scratchpad (short, time‑bounded) to improve reasoning quality.
- Per‑turn self‑evaluation rubric (helpfulness, specificity, tone adherence) → score trend + reflection memory.

Acceptance checks
- Day‑over‑day rubric scores trend upward; reflection density stabilizes (no spam).

---

## Phase 4 (2–3 weeks, gated): Goal‑directed autonomy
- Lightweight scheduler for small self‑initiated tasks (e.g., “review yesterday’s failures”, “re‑balance memory weights”).
- Plan/verify loop: simulate → run → verify evidence → summarize; rollback on failed verification.

Acceptance checks
- Daily auto‑tasks complete with evidence lines in logs; no silent failures.

---

## Phase 5 (R&D): Identity protection + sandboxed consciousness stream
- Identity Protection/Continuity: watch protected markers; flag contradictions in UI.
- Sandboxed “stream of consciousness” (rate‑limited) that proposes growth tasks; always gated by checker.

Acceptance checks
- Contradictions surfaced without false positives during normal use.

---

## Architecture changes (minimal for Phase 1)
- New modules (align with repo layout):
  - `ava_core/mind/identity_continuity.py`
  - `ava_core/mind/reflection.py`
- Wire‑up points in `app_v3_7_streamlit_skills.py` via thin adapters:
  - Inject compact persona block into system message assembly.
  - Call `compute_scores` after each assistant reply; render in Debug.
  - Call `make_reflection` → `save_reflection` behind a toggle.
  - Show `mood_state` badge on the status bar; simple detector inside the app or a tiny helper.

Logging & retention
- Identity continuity JSONL → `runtime/logs/identity_continuity.jsonl` using rotation (5 MB × 7 files) with optional redaction.
- Reflections stored in a separate Chroma collection `mem_reflections` with lower default retrieval weight; boost only when semantic similarity ≥ threshold.

Rollbacks
- All new behavior guarded by toggles; disable restores prior UX immediately.

---

## Windows 11 + Python 3.11 notes
- Phase 1 adds no new native dependencies; runs on current venv.
- Keep OPENAI_API_KEY validated at app start; display active model.
- Real‑time voice remains paused; this plan does not modify audio pipeline.

---

## Milestone checklist (Phase 1)
- [ ] Persona block injected; latency unchanged.
- [ ] Continuity scores visible in Debug and logged.
- [ ] Reflection entries visible in Memory tab and retrievable from `mem_reflections`.
- [ ] Mood badge shown; prompt tone shifts subtly on emotive inputs.
- [ ] All toggles exposed; disabling restores prior behavior.

---

## Reviewer adjustments (accepted)

- Reflection controls
  - Cap to max 1 reflection per user turn and daily budget `REFLECTIONS_DAILY_BUDGET` (default 40).
  - Store in separate Chroma collection `mem_reflections` with lower default retrieval weight.
  - Boost reflections only when cosine similarity with current context ≥ `REFLECTIONS_SIM_THRESHOLD` (default 0.28).
  - Nightly merge-and-age job keeps top K=3 reflections per topic; others decay.

- Mood / style
  - Keep 4‑label mood badge in UI, but compute internal PAD‑lite (P/A/D floats) for smooth style scaling.
  - No changes to trade logic; tone only.

- Identity continuity scoring (explicit)
  - Self‑reference consistency: regex presence of canonical markers (name/version/roles) → score 0..1.
  - Memory continuity: noun‑chunk Jaccard overlap with retrieved anchors minus contradiction penalty (tiny NLI head/cloud call) → 0..1.
  - Personality stability: cosine similarity to a persona embedding derived from `.cursorrules` + trait bullets → 0..1.

- Logs & privacy
  - Use RotatingFileHandler (5 MB × 7 files) for `runtime/logs/*` and enable `LOG_REDACT_ENABLE` to scrub obvious secrets.
  - Optional `LOG_REDACT_RAW_TEXT` to suppress raw payloads in regulated contexts.

- Paths & flags
  - Place new code under `ava_core/mind/` and call via adapters from the Streamlit app.
  - Add env flags: `EMOTIONS_ENABLED`, `MIND_READ_ONLY`, `REFLECTIONS_DAILY_BUDGET`, `REFLECTIONS_SIM_THRESHOLD`, `LOG_REDACT_ENABLE`, `LOG_REDACT_RAW_TEXT`.

- Maker–Checker (Phase 3 note)
  - Keep internal plan→critique→answer short; emit 1–2 line public rationale to `runtime/logs/introspection_log.jsonl` for auditability.

- ADAM guardrail
  - Explicitly block any trade‑logic influence from mood/persona until a dedicated flag is enabled and covered by tests.

---

## Out‑of‑scope (for now)
- WebRTC real‑time voice, VAD, AEC/AGC; remains paused until chat/memory metrics stabilize.

---

## Next steps (upon approval)
1) Implement `modules/identity_continuity.py` + Debug panel.
2) Implement `modules/reflection.py` + toggle + Memory test.
3) Add compact persona injection + mood badge.
4) Smoke test: start app → HTTP 200 → send 3 messages → verify scores/logs/reflection retrieval and no latency regression.

---

### Appendix — Legacy concepts to borrow (not code‑drop)
- Persona/identity anchoring (from prior identity framework and persona injection guide).
- Contextual memory weighting + consolidation.
- Reflection‑to‑memory loop with higher weighting.
- Identity continuity/consistency scoring.


