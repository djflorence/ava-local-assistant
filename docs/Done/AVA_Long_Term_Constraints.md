## AVA v3 — Long‑Term Constraints and Mitigations

Scope: Key architectural limits that could slow or cap future capability growth, with pragmatic mitigations. Excludes Windows Voice Access, secrets, and packaging items per request.

---

### Priority and actions (from review)

- HIGH — design now, wire later
  - Single‑provider stack: add provider abstractions (`LLMProvider`, `STTProvider`, `TTSProvider`) with stubs for Whisper‑local and Piper. Keep prompt/response adapters provider‑agnostic.
  - Memory model drift: record `embed_model`, `embed_version`, `created_at`, `ttl_days`, and `weight` per doc; plan a migration script; prefer unified collection with namespaces.

- MED‑HIGH — design now, wire later
  - Inline scoring/reflection: do not run heavy work in request path; queue to sidecar/back‑service; enforce hard UI latency budget.
  - Logging + PII: keep JSONL + rotation; add redaction toggles and a seam for an optional telemetry sink without changing call sites.

- MED — watch and keep pluggable
  - Rule‑based emotion / PAD‑lite: keep UI on labels; compute PAD floats internally; maintain a clean engine interface to drop in a learned model later.
  - Identity‑continuity brittleness: cache NLI decisions; keep deterministic fallback; make scorer swappable.
  - Persona token budget: keep stance compact; compress memory to summaries; enforce token/latency alerts.

- LOW — later
  - Maker–Checker complexity: put orchestration in backend service with read‑only decisions first; UI only shows rationale.

---

### 1) Streamlit as primary runtime
- Limitation: Not ideal for low‑latency, concurrent voice and background workers; app/server lifecycle tied to UI.
- Mitigation: Keep a small FastAPI/WebSocket backend option for background scoring, reflection, and future voice; Streamlit remains dev UI. Route heavy tasks off the request path.

### 2) Single‑provider stack (OpenAI for LLM/STT/TTS)
- Limitation: Vendor lock‑in, policy drift, unpredictable cost/latency.
- Mitigation: Define provider interfaces now (LLM/STT/TTS abstraction). Keep stubs for alternates (e.g., Whisper‑local, Piper TTS). Ensure prompt/response adapters are provider‑agnostic.

### 3) Memory model (Chroma + simple collections)
- Limitation: Schema/version drift over time; re‑embedding; growth/TTL; fragmented collections.
- Mitigation: Store embed model/version per record; add TTL/weight decay; plan migration scripts. Prefer unified collections with namespaces over many small collections.

### 4) In‑app scoring & reflection in the request path
- Limitation: Latency creep and tight UI coupling if scoring runs inline.
- Mitigation: Queue scoring/reflection to a background worker (FastAPI/Task Scheduler). UI subscribes to results; hard latency budget for request path.

### 5) Rule‑based emotion / PAD‑lite
- Limitation: Limited nuance and generalization ceiling.
- Mitigation: Maintain an emotion engine interface; allow drop‑in learned models later without changing callers. Keep label badge in UI; use PAD floats internally for smooth style.

### 6) Logging (JSONL + rotation)
- Limitation: Local‑only analytics; coarse PII scrubbing if left naïve.
- Mitigation: Use structured logs with RotatingFileHandler; redaction filter toggles. Optional telemetry sink later (e.g., OTLP) without changing call sites.

### 7) Identity continuity metrics (regex + tiny NLI)
- Limitation: Regex markers can be brittle; cloud NLI adds variance and cost.
- Mitigation: Cache NLI decisions; provide deterministic rules fallback; add unit fixtures and thresholds; keep the scoring pluggable to swap a local NLI head if needed.

### 8) Persona injection token budget
- Limitation: Context overhead and dilution risk as prompts grow.
- Mitigation: Keep persona block compact; move stable identity into a short “stance” template; compress memory via summaries; strict token budgets with alerts.

### 9) Maker–Checker complexity (Phase 3)
- Limitation: Orchestration sprawl if embedded in UI; hard to reason about.
- Mitigation: Implement as a small backend service (claim bus + checker) with read‑only decisions first. UI only displays rationale; evidence‑first logs.

---

Recommended posture
- Keep provider and emotion engines abstracted; move heavy work off the UI path; version memory embeddings; enforce token/latency budgets; and retain a backend service option alongside Streamlit.


