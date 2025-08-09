## AVA v3 — Consciousness & Self‑Awareness Final Plan

Status: Approved Phase 1 with reviewer adjustments. Windows 11 + Python 3.11 friendly. Modular, measurable, reversible.

---

### Objectives
- Add believable self‑awareness scaffolding: identity continuity, reflection learning, affect‑informed tone.
- Keep evidence first: per‑turn metrics, logs, UI readouts, and latency budgets.
- Avoid breaking current Chat/Skills/Memory; all features behind toggles.

---

## Phase 1 (3–5 days) — Identity, Reflection, Mood, Persona

### Deliverables
- Identity continuity metrics per turn
  - Scores: self‑reference consistency, memory continuity, personality stability (0..1).
  - Write to `runtime/logs/identity_continuity.jsonl` (rotating 5 MB × 7) with optional redaction.
  - Debug tab shows last 10 rows; export button.

- Reflection → memory (Reflexion‑lite, with budget)
  - Max 1 reflection per user turn; daily cap `REFLECTIONS_DAILY_BUDGET` (default 40).
  - Store in Chroma collection `mem_reflections` with lower default retrieval weight.
  - Boost only if cosine ≥ `REFLECTIONS_SIM_THRESHOLD` (default 0.28).
  - Nightly merge/age job keeps top K=3 per topic.

- Lightweight mood badge + PAD‑lite
  - UI shows 4 labels (joy/sad/anger/neutral).
  - Internally compute PAD floats for smooth style scaling; no TTS or trade‑logic changes.

- Compact persona injection
  - Short identity/tone block prepended to system prompt.
  - Keep token budget tight to avoid dilution.

### Scoring definitions
- Self‑reference consistency: regex presence of canonical markers (name/version/roles) → 0..1.
- Memory continuity: noun‑chunk Jaccard with retrieved anchors minus contradiction penalty (tiny NLI head/cloud call) → 0..1; cached.
- Personality stability: cosine similarity to persona embedding built from `.cursorrules` + trait bullets → 0..1.

### Architecture changes
- New modules under `ava_core/mind/`:
  - `identity_continuity.py`
  - `reflection.py`
  - (Existing from design) `emotion_engine.py`, `style_adapter.py`, `self_model.py` (stub), `workspace.py`/`critic.py` (later phases)
- Wire from `app_v3_7_streamlit_skills.py` via thin adapters:
  - Inject persona block → system message.
  - After assistant reply: compute/log scores; optionally create/save reflection.
  - Status bar: mood badge; Debug tab: metrics table + export.

### Env flags (env/.mind.env)
```
EMOTIONS_ENABLED=true
MIND_READ_ONLY=true
REFLECTIONS_DAILY_BUDGET=40
REFLECTIONS_SIM_THRESHOLD=0.28
LOG_REDACT_ENABLE=true
LOG_REDACT_RAW_TEXT=false
```

### Acceptance checks
- Scores render each chat turn; added latency ≤ 150 ms on average.
- Log rotation working; redaction toggles respected.
- Reflections visible in Memory tab (from `mem_reflections`) and retrievable when similar.
- Mood badge updates on emotive inputs; subtle tone shifts only.
- All behavior disabled cleanly via toggles.

### Smoke test
1) Start Streamlit → HTTP 200 → /health OK.
2) Send 3 messages (neutral, happy, negative). Confirm:
   - Scores present and plausible.
   - Mood label changes appropriately.
   - 1 reflection per turn (not exceeding budget) appears in memory.
   - Latency guard respected.

---

## Phase 2 (1–2 weeks) — Autobiographical grounding
- Seed 10–20 immutable autobiographical anchors (relationship/context) with high weight.
- Context‑aware recall (balanced weighting); ensure diversity beyond recency.
- Consolidation: cosine merge of near‑duplicates with provenance kept.

Acceptance: replies naturally reference anchors; retrieval mix remains diverse.

---

## Phase 3 (1–2 weeks) — Metacognition (plan→critique) + Self‑eval
- Hidden scratchpad: short plan→critique→answer; publish 1–2 line public rationale to `runtime/logs/introspection_log.jsonl`.
- Per‑turn rubric (helpfulness/specificity/tone) → score trend; feed reflection with budget.

Acceptance: daily rubric scores trend upward; reflection density stable.

---

## Phase 4 (2–3 weeks, gated) — Goal‑directed autonomy
- Sidecar/scheduler: small self‑initiated maintenance tasks (review failures, re‑balance memory weights).
- Plan/verify loop: simulate → run → verify evidence → summarize; rollback on failed checks.

Acceptance: daily tasks logged with evidence, no silent failures.

---

## Phase 5 (R&D) — Identity protection + sandboxed stream
- Track protected identity markers; flag contradictions in UI.
- Rate‑limited stream‑of‑consciousness proposing growth tasks; always maker–checker gated.

Acceptance: contradiction alerts without false positives during normal use.

---

## Constraints & mitigations (prioritized)

HIGH — design now, wire later
- Provider lock‑in: add `LLMProvider`/`STTProvider`/`TTSProvider` interfaces + stubs for Whisper‑local/Piper; keep adapters agnostic.
- Memory drift: store `embed_model`/`embed_version`/`ttl_days`/`weight` per doc; migration script; prefer unified collection + namespaces.

MED‑HIGH — design now, wire later
- Off‑path heavy work: queue scoring/reflection to sidecar/back‑service; enforce UI latency budget.
- Logging & PII: JSONL + rotation + redaction toggles; leave seam for telemetry sink without changing call sites.

MED — keep pluggable
- Emotion engine: UI labels + internal PAD; engine interface allows learned model swap.
- Identity metrics: cache NLI, deterministic fallback, swappable scorer.
- Persona token budget: compact stance; summarized memory; token/latency alerts.

LOW — later
- Maker–Checker: backend orchestration with read‑only decisions first; UI shows rationale only.

---

## Implementation order (Phase 1)
1) `ava_core/mind/identity_continuity.py` + rotating logger (+ redaction).
2) `ava_core/mind/reflection.py` with budgets, `mem_reflections`, and similarity gating.
3) Persona block + mood badge (PAD‑lite inside) wired in app.
4) UI: Debug table + export; toggles for features.
5) Smoke test and latency verification; fix if any guard fails.

---

## Rollback plan
- All features are behind toggles; disabling restores prior UX immediately.
- If latency budget exceeded: temporarily disable reflection/scoring; move to sidecar before re‑enable.


