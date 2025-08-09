# AVA Overnight Auto‑Improve Process (v1)

This document explains AVA’s continuous optimization loop: schedules, guardrails, data flow, and artifacts.

## Goals
- Incrementally improve conversation quality, self‑awareness, memory retrieval, tone/emotions, and skills reliability.
- Apply only safe, reversible changes automatically; larger features are proposed, scaffolded, and tested before enablement.

## Schedules (Windows Scheduled Tasks)
- Auto loop (every 10 minutes): `AVA_AutoLoop_10min`
  - Command: `C:\AVA_NEW\.venv311\Scripts\python.exe tools\auto_loop.py`
- Proposal generator (hourly): `AVA_Proposal_Hourly`
  - Command: `C:\AVA_NEW\.venv311\Scripts\python.exe tools\proposal_builder.py`

## Core Components
- `tools/auto_loop.py`
  1) Runs self‑awareness/continuity E2E suite → `runtime/logs/e2e/<ts>`
  2) Calls advisor (`tools/auto_improve.py.suggest_improvements`) to produce suggestions
  3) Checks policy gates (threshold, kill switch, quiet hours, load guard)
  4) Applies safe prefs via `tools/auto_apply.py` if net improvement ≥ threshold
  5) Executes Tier‑2 micro‑edits via `tools/auto_microedit.py` (allowlist)
  6) Writes loop result → `runtime/logs/autoimprove/loop_<ts>.json`

- `tools/proposal_builder.py`
  - Runs suites, compiles metrics, and writes:
    - Markdown proposal → `runtime/logs/autoimprove/proposals/proposal_<ts>.md`
    - JSON sidecar → `.../proposal_<ts>.json`
    - Advisor suggestions file (readable by loop) → `runtime/logs/autoimprove/suggestions_<ts>.json`

## Policy & Controls
- `runtime/state/auto_policy.yaml`
  - Objectives + weights (self_awareness, memory, skills, tone_emotion, continuity, latency)
  - Minimums (e.g., memory_hit_rate ≥ 0.85)
  - improvement_threshold: 0.02 (net overall gain to auto‑apply prefs)
  - runtime_controls: kill_switch, quiet_hours, load_guard
  - model_pins (llm, tts, voice, stt)
  - budgets (OpenAI daily cap, RPM)
  - apply_policy.microedits_allowlist: [retrieval_k, identity_markers]
  - rollout: canary flags for UI features (e.g., Tone dashboard)

- Streamlit UI (main app)
  - Sidebar → “Auto‑Loop Controls”: kill switch toggle edits the policy file live

## Guardrails
- Smoke gates before apply:
  - App HTTP 200, LLM ping OK, memory add→retrieve passes, `/calc` returns numeric, TTS synth returns bytes
- Threshold‑gated prefs only; per‑objective non‑regression; rollback on net worse
- Micro‑edits strictly allowlisted; small diffs; backups saved for `prefs.yaml`
- Quiet hours + CPU/RAM caps; budgets for spend and RPM

## What is auto‑applied vs manual
- Auto (Tier‑1 prefs): 
  - Retrieval `top_k`/`retrieval_k` tuning in `runtime/state/prefs.yaml`
  - Conversation identity preface toggle
  - Tone knobs: lock_base_for_thread, max_accents, intensity_step_max
- Auto (Tier‑2 micro‑edits):
  - Identity role/evidence marker expansions in `ava_core/mind/identity_continuity.py`
- Manual (proposal → scaffold → tests → enable):
  - Voice/WebRTC pipeline, skills dispatch core, filesystem/Runner side‑effects, memory schema, concurrency
  - New UI (e.g., Tone dashboard) and skills reliability upgrades

## Artifacts and Where to Find Them
- E2E runs: `runtime/logs/e2e/<ts>` (trace and scores)
- Loop logs: `runtime/logs/autoimprove/loop_*.json`
- Proposals: `runtime/logs/autoimprove/proposals/` (md + json)
- Summary of proposals: `.../proposals/_SUMMARY.md`
- Advisor suggestions: `runtime/logs/autoimprove/suggestions_*.json`

## Operational Notes
- Kill switch immediately pauses prefs/micro‑edits application.
- Quiet hours default: 23:30–06:30 local. Tasks still run but auto‑apply may be skipped.
- Model pins (LLM: gpt‑4o; TTS: tts‑1‑hd/Nova) protect against silent SDK upgrades changing behavior.
- All changes are small, reversible, and logged; backups of `prefs.yaml` stored in `runtime/state/backups/`.

## Extending the Process
- Add new E2E suites (knowledge Q&A, URL fetcher safety, news auto‑learn) and weight them in policy.
- Add new micro‑edits to the allowlist after proving safe (e.g., finalizer YAML tweaks).
- Use canary flags to roll out UI features gradually and measure impact before enabling by default.
