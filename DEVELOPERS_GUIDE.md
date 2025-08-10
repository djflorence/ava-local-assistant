# AVA v3.7 — Developers Guide (Windows)

This is the technical handbook for contributors. See `PROJECT_DOCS.md` for user/run docs and `CHANGELOG.md` for recent changes.

## 1) Environment
- OS: Windows 10/11
- Python: 3.11 (local venv)
- Shell: PowerShell 7+
- GPU: Optional (TTS/STT via OpenAI for now)

Create/activate venv (example):
```
python -m venv .venv311
.\.venv311\Scripts\python.exe -m pip install --upgrade pip
.\.venv311\Scripts\python.exe -m pip install -r requirements.txt  # if present
```

OpenAI key:
- Set `OPENAI_API_KEY` in user environment or a .env loader you prefer.

## 2) Run & Verify
Start Streamlit:
```
.\.venv311\Scripts\python.exe -m streamlit run app_v3_7_streamlit_skills.py --server.port 8517 --server.headless true --logger.level debug
```
Health check:
```
(Invoke-WebRequest -UseBasicParsing http://localhost:8517).StatusCode  # expect 200
```
Logs: `ava_logs\run.log`
Maintenance: `tools/log_maint.py --ensure --trim --sanitize --prune-audio 7` (scheduled daily at 03:00)

## 3) Architecture (v3.x)
- `app_v3_7_streamlit_skills.py`: main UI (tabs: Chat, Voice, Skills, Memory, Profile, Debug)
- `modules/skills_runtime.py`: skill discovery, registry, dispatch (supports function- and class-based skills)
- `skills/*`: sample skills (`calc`, `todo`, `memory`, `profile`)
- `modules/memory.py`: Chroma-backed long‑term memory
- `modules/profile_store.py`: simple JSON store for profile facts
- `modules/voice.py`: OpenAI TTS/STT utilities and settings
- `modules/realtime_voice.py`: WebRTC + VAD processor (experimental)
- `data/voice.json`: persisted voice settings; other runtime data under `data/`
- `ava_core/mind/`: identity continuity logger, reflection manager, reasoner (Maker–Checker), decision system + `policy.json`, style blender (tone), charm pack (banter), provider stubs
 - `ava_core/mind/curiosity.py`: curiosity engine (tastes, budgets, mood/context gates, ledger, decisions mirroring; news caps + ledger)
 - `services/tray_agent/agent.py`: tray loop (5 min), winsdk toast + overlay fallback; actions (Open Chat, Snooze, Mute)
 - `services/tray_agent/toast_bus.py`: logger stub used by tests
 - `runtime/state/tastes.yaml`, `runtime/logs/curiosity_ledger.jsonl`, `runtime/logs/decisions.jsonl`, `runtime/logs/news_promote.jsonl`

## 4) Coding Standards
- Python 3.11, type hints where non-trivial
- Readability first (explicit names, early returns, 2–3 nesting max)
- Add concise comments for non-obvious logic; avoid TODO—implement instead
- Match existing formatting; avoid churn

## 5) Verification Workflow (Evidence‑first)
Before claiming success:
- App responds 200 on chosen port
- Chat: send a message, receive GPT‑4o reply; no exceptions in `ava_logs/run.log`
- Memory: Debug tab “Memory add→retrieve” succeeds
- Skills: `/calc` returns numeric result via the Skills tab
- Voice (current): TTS works; Hands‑free is paused (see Incident)
- Tone: with BLEND_ENABLE true, TONE directive appears; `runtime/logs/tone.log` updates
- Charm: with FUN_ENABLE true, occasional short banter appended; `runtime/logs/fun.log` updates
 - Curiosity: Debug → Fire test ping builds payload; `runtime/logs/curiosity_ledger.jsonl` increments; daily stats reflect counts

## 11) Tray Autostart (Windows Scheduled Task)
Admin PowerShell example:
```
$exe = 'C:\AVA_NEW\.venv311\Scripts\python.exe'
$script = 'C:\AVA_NEW\services\tray_agent\agent.py'
$action = New-ScheduledTaskAction -Execute $exe -Argument "`"$script`" --interval-seconds 300"
$trigger = New-ScheduledTaskTrigger -AtLogOn
$settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit (New-TimeSpan -Hours 1) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'AVA_Curiosity_Tray' -Action $action -Trigger $trigger -Settings $settings -Description 'Start AVA curiosity tray agent at logon' -Force
```
Manage in-app via Debug → Curiosity Pack panel.

## 6) Voice (Hands‑free) Status
- Implemented WebRTC capture + `webrtcvad`; current audio quality is garbled/slow
- Captured segments saved under `data/audio/captured/`
- Remediation directions:
  1) Ensure full PyAV resample path (mono, s16, 16 kHz) — confirm frame timing
  2) Consider browser Worklet capturing float32 PCM → post to backend (bypass PyAV)
  3) Explore alt components (`MediaRecorder` WAV/Opus)

## 7) Adding a Skill
1) Create a folder under `skills/<name>/`
2) Provide either a function-based or class-based entrypoint (e.g., `skill_<name>.py` with `run(text, ctx)` or a `Skill` class with `run`)
3) Use `modules/skills_runtime.py` metadata conventions to declare commands
4) Reload via Skills tab → “Reload skills”

## 8) Memory & Profile
- Chroma collections default to `chat_memory_<session_id>`
- Admin tools (list/rename/clone/delete) in the Memory tab
- Profile facts visible/editable in Profile tab; keep keys stable (`user.*`)

## 9) Troubleshooting
- 200 fails: another app bound to port; pick a new port or stop prior process
- Blank page: check `st.set_page_config` at top, and `session_state` keys existence
- OpenAI errors: verify `OPENAI_API_KEY` and model names
- Voice 400 (invalid audio): inspect last WAV in `data/audio/captured/`

## 10) Release & Docs
- Update `CHANGELOG.md` for each meaningful change
- Keep `PROJECT_DOCS.md` in sync (run steps, incidents)
- If touching voice, include a short sample WAV + notes
- Add log evidence (identity/tone/fun/decisions/introspection) when shipping reasoning or UX changes
 - Push to GitHub; CI (Windows audit+smoke, Linux lint) must pass; nightly artifacts will attach audit outcomes

## 12) Continuous Optimization (Auto‑Improve)
- Schedules (Windows Tasks):
  - `AVA_AutoLoop_10min`: runs `tools/auto_loop.py` every 10 minutes
  - `AVA_Proposal_Hourly`: runs `tools/proposal_builder.py` hourly
- Policy: `runtime/state/auto_policy.yaml`
  - `improvement_threshold` (default 0.02) gates prefs auto‑apply
  - `runtime_controls.kill_switch` and quiet hours/load guards
  - `apply_policy.microedits_allowlist` (e.g., `retrieval_k`, `identity_markers`)
  - Model pins, budgets
- Loop flow:
  1) Run self‑awareness E2E → `runtime/logs/e2e/<ts>`
  2) Get advisor suggestions → writes `runtime/logs/autoimprove/suggestions_<ts>.json`
  3) If net gain ≥ threshold and not killed → apply prefs via `tools/auto_apply.py`
  4) Run micro‑edits via `tools/auto_microedit.py` (allowlist only)
  5) Log outcome → `runtime/logs/autoimprove/loop_<ts>.json`
- Proposals:
  - Markdown + JSON in `runtime/logs/autoimprove/proposals/` plus `_SUMMARY.md`
- UI control:
  - Streamlit sidebar “Auto‑Loop Controls” → toggles kill switch
- Safe defaults:
  - Retrieval `top_k` auto‑raised to 8 when hit‑rate < 0.85 (prefs backups under `runtime/state/backups/`)
  - Identity marker/evidence expansions guarded and small diff
