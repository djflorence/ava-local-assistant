# AVA v3.7 — Project Documentation (Live)

This document is the single source of truth for the active local build.

## 1) Quick Start
- Activate venv: `.\.venv311\Scripts\python.exe -m pip --version` (verifies venv)
- Run app: `.\.venv311\Scripts\python.exe -m streamlit run app_v3_7_streamlit_skills.py --server.port 8517 --server.headless true --logger.level debug`
- Health check (PowerShell): `(Invoke-WebRequest -UseBasicParsing http://localhost:8517).StatusCode` → expect `200`

## 2) Current Capabilities
- Chat (GPT‑4o) with skills router and memory (Chroma) is working.
- TTS: OpenAI `tts-1-hd` and `gpt-4o-mini-tts` supported; auto‑play replies enabled by settings.
- Voice (hands‑free, WebRTC): IMPLEMENTATION ATTEMPTED, currently disabled due to capture quality (see Incident below).
- Windows Voice Access helper: optional auto‑send in Chat tab (sends the message after idle pause).
- Curiosity Pack: background curiosity engine with tastes, budgets, mood/context gates; Debug controls (test ping, tray start/stop, autostart); Windows toasts via `winsdk` with overlay fallback and actions (Open Chat, Snooze 1h, Mute).

- Consciousness & Self‑Awareness:
  - Identity continuity metrics (per turn) → `runtime/logs/identity_continuity.jsonl`
  - Reflection loop (daily budgeted) with retrieval; nightly merge job (`tools/nightly_reflection_merge.py`) + Windows Scheduled Task
  - Persona + stance injection; autobiographical anchors with seeding
  - Maker–Checker Reasoner (toggle) with introspection log
  - Decision system with `policy.json` and `status` skill

- Tone & Charm:
  - Style Blender (base+accent, intensity, formality) with `TONE:` directive and `runtime/logs/tone.log`
  - Charm Pack banter (sarcasm ON by default): relevance gate, variety/cooldown, locale softening, shadow mode; Debug control panel

## 3) Files & Layout (v3.x)
- `app_v3_7_streamlit_skills.py`: main Streamlit app (Chat, Voice, Skills, Memory, Profile, Debug)
- `modules/voice.py`: TTS/STT utilities (OpenAI)
- `modules/realtime_voice.py`: WebRTC + VAD processor (experimental)
- `modules/memory.py`: Chroma store abstraction
- `modules/skills_runtime.py`: skills manager and dispatch
- `skills/*`: example skills (`calc`, `memory`, `todo`, `profile`)
- `ava_core/mind/*`: identity continuity, reflection manager, style blender, charm pack, providers, decision system, reasoner, policy
- `ava_core/mind/curiosity.py`: curiosity engine (tastes, budgets, mood/context gates, ledger)
- `runtime/state/tastes.yaml`: topic weights and mutes
- `runtime/logs/curiosity_ledger.jsonl`: curiosity events ledger
- `runtime/logs/decisions.jsonl`: mirrored curiosity decision events
- `runtime/logs/news_promote.jsonl`: news auto‑promote caps ledger
- `services/tray_agent/agent.py`: tray loop (5 min default), winsdk toast + overlay fallback, actions
- `services/tray_agent/toast_bus.py`: simple logger stub used by tests
- `data/voice.json`: voice settings
- `data/audio/captured/`: saved mic segments from hands‑free trials
- `ava_logs/run.log`: runtime logs

## 4) Operations
- Restart server (background): `.\.venv311\Scripts\python.exe -m streamlit run app_v3_7_streamlit_skills.py --server.port 8517 --server.headless true --logger.level debug`
- Verify port: `Invoke-WebRequest -UseBasicParsing http://localhost:8517 | Select-Object -ExpandProperty StatusCode`
- Logs: `ava_logs\run.log` (tail last 100 lines inside Debug tab or open file directly)
- Rotating logs enabled (5MB x 7) with redaction filter; additional logs: `runtime/logs/*` (identity, tone, fun, introspection, decisions)
  - Curiosity: `runtime/logs/curiosity_ledger.jsonl` (events), `runtime/logs/decisions.jsonl` (mirrors), `runtime/logs/news_promote.jsonl` (caps); Debug tab shows daily counters, ledger tail, tray + autostart controls
  - Maintenance: `tools/log_maint.py --ensure --trim --sanitize --prune-audio 7` (scheduled daily 03:00 via `AVA_Daily_Maintenance`)
  - Agents (autonomous):
    - Memory Gardener: `tools/agents_memory_gardener.py` → `runtime/logs/agents/memory_gardener.jsonl`
    - Voice Health: `tools/agents_voice_health.py` → `runtime/logs/agents/voice_health.jsonl`
    - Skills Watchdog: `tools/agents_skills_watchdog.py` → `runtime/logs/agents/skills_errors.jsonl` + `skills_watchdog.json`
    - GitHub Actions workflow `agents.yml` runs these daily and uploads artifacts

### 4.2) Auto‑Improve Loop & Proposals (Continuous Optimization)
- Loop cadence: Every 10 minutes (Windows Scheduled Task `AVA_AutoLoop_10min`)
- Proposals cadence: Hourly (Task `AVA_Proposal_Hourly`)
- Loop path: `tools/auto_loop.py` → runs self‑awareness suite, computes deltas, suggests via advisor, applies safe prefs if net improvement ≥ threshold, executes Tier‑2 micro‑edits behind allowlist
- Proposals path: `tools/proposal_builder.py` → writes `runtime/logs/autoimprove/proposals/proposal_*.{md,json}` and advisor sidecars `runtime/logs/autoimprove/suggestions_*.json`
- Policy file: `runtime/state/auto_policy.yaml` (objectives, minimums, budgets, model pins, quiet hours, kill switch, improvement_threshold)
- Kill switch: Streamlit sidebar → “Auto‑Loop Controls” toggles `runtime_controls.kill_switch`
- Artifacts:
  - E2E run dirs: `runtime/logs/e2e/<ts>` with `trace.jsonl` and scores
  - Loop logs: `runtime/logs/autoimprove/loop_*.json`
  - Proposals: `runtime/logs/autoimprove/proposals/`
  - Summary: `runtime/logs/autoimprove/proposals/_SUMMARY.md`
  - GitHub: CI uploads logs; nightly workflow uploads audit/components artifacts

Guardrails
- Full smoke gates before apply (app starts OK, LLM ping, memory add→retrieve, /calc OK, TTS synth OK)
- Threshold‑gated prefs (default 0.02); per‑objective non‑regression; rollback on net worse
- Micro‑edits allowlist only (e.g., retrieval_k, identity markers)
- Quiet hours, CPU/RAM load guard, budgets

## 4.1) Tray Autostart (Windows Scheduled Task)
- Task name: `AVA_Curiosity_Tray`
- Create (Admin PowerShell): see Debug → Curiosity Pack panel or manual commands in Developers Guide
- Start/Stop/Remove: buttons in Debug panel; PID tracked at `runtime/state/curiosity_agent.pid`

## 5) Voice — Current Status
- WebRTC hands‑free implemented with `streamlit-webrtc` and `webrtcvad`.
- Audio quality from browser capture → PyAV conversion was slowed/garbled. Whisper rejected some segments (400: unsupported/0s duration).
- We added:
  - PyAV resampler (mono, s16, 16k) + numpy linear resample fallback
  - Live mic meter + state
  - WAV wrapping + capture saving to `data/audio/captured` for inspection
  - VAD tuning (aggressiveness, min voice, end silence)
- Decision: pause hands‑free feature; use Windows Voice Access for dictation + Chat auto‑send helper (toggle in Chat tab).

## 6) Known Issues / Incident Summary
- Title: Realtime voice capture low quality (garbled/slow); Whisper 400 on some segments
- Scope: `modules/realtime_voice.py` → `_to_mono16k_pcm`, PyAV resample path, WebRTC processor `recv`
- Evidence: captured WAVs under `data/audio/captured` are barely intelligible; UI error showed invalid audio (0 seconds)
- Hypotheses to revisit:
  1) Browser sample rate/channel layout mismatch; force proper channel order and resample using AudioResampler end‑to‑end
  2) Frame timing—ensure we feed contiguous 20–30 ms frames; avoid over‑decimation
  3) Use WebAudio Worklet + PCM in browser → send to backend (bypass PyAV)
  4) Offer native WASAPI capture with echo cancellation when running as desktop app
- Exit criteria: captured WAV intelligible, VAD fires reliably, no feedback; Whisper returns consistent text

## 7) Windows Voice Access Helper (Auto‑Send)
- Enable in Chat tab → “Voice Access helper (auto‑send)”
- Configure idle delay (e.g., 1000–1200 ms) and keep cursor in the chat box while dictating.

## 8) Troubleshooting
- Server 200 OK but no UI update: refresh browser; check `ava_logs\run.log`
- TTS silent: confirm `OPENAI_API_KEY` set; check Voice tab settings (`tts_model`, `voice`, `audio_format`)
- Memory not persisting: verify Chroma folder `chroma_store` and Debug tab memory test

## 9) Update Policy
This file is maintained continuously. Each session with meaningful changes will be summarized in `CHANGELOG.md`. Incident reports will be appended here until resolved.
