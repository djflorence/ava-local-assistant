# AVA — Investor Brief (Confidential)

## Vision
A personal, voice‑first AI that runs locally for a single user with persistent memory, modular skills, and high‑quality speech. The near‑term goal is a “Jarvis‑like” assistant with real‑time voice and hands‑free control.

## Product Snapshot (v3.7)
- Chat UI with GPT‑4o; modular skills router; persistent memory (Chroma)
- Voice output via OpenAI TTS (`tts-1-hd`/`gpt-4o-mini-tts`), auto‑play in chat
- Profile facts and quick tools (calc, todos, memory admin)
- Diagnostics tab for health and logs

## Current Status
- Core chat, memory, and skills are stable on Windows
- Voice output is high quality; real‑time microphone capture (WebRTC) needs refinement (audio quality issues). As an interim, Windows Voice Access is supported for dictation with an auto‑send helper in the app.

## Differentiators
- Local‑first workflow with simple, evidence‑based validation (health checks, logs, saved captures)
- Modular skills architecture for rapid extension (plugins)
- Persistent memory with transparent admin tools

## Operational Autonomy (New in v3.7.1)
AVA now runs a continuous, policy‑driven improvement loop:

- Continuous optimization (every 10 minutes):
  - An automated loop runs end‑to‑end conversation tests, scores results, and safely applies configuration improvements when there is a measurable net gain.
  - Low‑risk micro‑edits are also applied automatically behind an allowlist (e.g., better memory retrieval depth, improved self‑awareness markers). All changes are logged and reversible.

- Hourly proposals (human‑readable plans):
  - The system generates a short proposal (markdown + JSON) summarizing metrics, concrete suggestions, and candidate features. These are saved for review.

- Guardrails and governance:
  - Improvement threshold (default 0.02), per‑objective non‑regression, and automatic rollback on any net‑negative outcome.
  - Quiet hours, CPU/RAM load guards, and spend/rate budgets. A kill switch is available in the UI to pause changes instantly.
  - Model pins (e.g., GPT‑4o for LLM, `tts‑1‑hd`/Nova for TTS) prevent silent API/SDK drift.

- Evidence and transparency:
  - Every run writes artifacts to disk (scores, traces, proposals, applied changes), enabling rapid diagnostics and auditability.

In short: AVA improves herself safely and continuously, with on‑disk evidence and clear controls. This reduces ops overhead and accelerates iteration without compromising stability.

## DevOps & Governance (GitHub)
- Private repo with CI (Windows audit/smoke; Linux lint), nightly audit artifacts, CodeQL, Dependabot
- Branch protection (PR reviews + required checks) to preserve product stability
- Automated proposals and allowlisted micro‑edits surfaced as pull requests for review

## Near‑Term Roadmap (4–6 weeks)
1) Real‑time voice (hands‑free) — stabilize capture quality; remove feedback loops; add wake‑word
2) Skills expansion — file ops, calendar, reminders, system control
3) Memory improvements — summarization and recency‑weighted retrieval
4) Packaging — one‑click launcher + auto‑update; optional GPU support for local models

## Risks & Mitigations
- WebRTC capture variability on Windows
  - Mitigation: fallback to browser Worklet capture; offer device selection and WAV/Opus upload; save debug WAVs
- API changes (OpenAI)
  - Mitigation: version pinning and thin adapter layer in `modules/voice.py`
- Scope creep
  - Mitigation: skills/plugin boundaries and a simple changelog/release cadence

## What’s Next
- Fund time to complete the real‑time voice feature end‑to‑end and polish onboarding (packaging + device setup). Deliver a demo with hands‑free conversation and memory recall.
