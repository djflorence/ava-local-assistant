
---

# `C:\AVA_NEW\CHANGELOG.md`  _(v2025.08.07-1)_
```markdown
# CHANGELOG

## 2025-08-08
- Added Hands‑free (WebRTC beta) UI with live meter and VAD tuning; saved captured WAVs to `data/audio/captured`.
- Implemented PyAV resampler + fallback resampling; improved `_to_mono16k_pcm`.
- Added Windows Voice Access auto‑send helper in Chat tab.
- Restarted server and verified HTTP 200 on port 8517.
- Documented project in `PROJECT_DOCS.md` (setup, operations, incident summary).

- Consciousness Phase 1–3:
  - Identity continuity scoring + rotating logs with redaction
  - Reflection loop (budgeted) with retrieval; nightly merge stub + Windows Task Scheduler entry
  - Compact persona + stance injection; immutable autobiographical anchors + seeding
  - Maker–Checker Reasoner with introspection log; Decision system + `policy.json` + `status` skill

- Voice/UX:
  - Chat TTS stabilized using Streamlit player (hidden autoplay optional)

## 2025-08-09 — v3.7.1
- Continuous Optimization (auto‑improve) enabled
  - Scheduled Tasks: `AVA_AutoLoop_10min` (every 10m), `AVA_Proposal_Hourly` (hourly)
  - New tools: `tools/auto_loop.py`, `tools/auto_improve.py`, `tools/auto_apply.py`, `tools/auto_microedit.py`, `tools/proposal_builder.py`
  - Policy: `runtime/state/auto_policy.yaml` (objectives/minimums, budgets, quiet hours, model pins, kill_switch, improvement_threshold=0.02)
  - Artifacts: proposals under `runtime/logs/autoimprove/proposals/`, loop logs `runtime/logs/autoimprove/loop_*.json`, E2E runs `runtime/logs/e2e/<ts>`
  - Streamlit UI: sidebar “Auto‑Loop Controls” kill switch toggle
- Auto‑applied micro‑edits during loop
  - Raised `retrieval_k`/`top_k` to 8 when memory hit‑rate < 0.85 (prefs.yaml with backups)
  - Expanded identity role/evidence markers in `ava_core/mind/identity_continuity.py`
- Logging hardening
  - Converted %-style logs to f‑strings in `app_v3_7_streamlit_skills.py` and `modules/voice.py`
- Documentation
  - Added process summary: `runtime/logs/autoimprove/proposals/_SUMMARY.md`
  - Expanded PROJECT_DOCS with Auto‑Improve & Proposals operations

- Tone & Charm:
  - Style Blender (domain + PAD/risk shaping, hysteresis, EMA) with `TONE:` directive and logs
  - Charm Pack (with sarcasm default ON, relevance gate, cooldowns, shadow mode); Debug control panel and logs

- Curiosity Pack:
  - Added curiosity engine (`ava_core/mind/curiosity.py`) with budgets, mood/context gates, tastes weights, ledger
  - Added `runtime/state/tastes.yaml` and `runtime/logs/curiosity_ledger.jsonl`
  - Mirrored events to `runtime/logs/decisions.jsonl`; added news caps ledger `runtime/logs/news_promote.jsonl`
  - Tray agent (`services/tray_agent/agent.py`) with winsdk toasts and overlay fallback; Debug panel with test ping, stats, ledger tail, tray controls, autostart task controls

## 2025-08-09 — v3.7.2
- Housekeeping & Maintenance
  - Hardened nightly reflections merge: no tracebacks, safe append, auto-trim (`tools/nightly_reflection_merge.py`)
  - New maintenance utility: `tools/log_maint.py` (ensure/trim/sanitize, audio prune)
  - Scheduled daily maintenance task `AVA_Daily_Maintenance` (03:00) via wrapper `tools/run_maint.ps1`
  - Audit now green (no missing logs; logs_scan ok); sanitized legacy WebRTC errors from logs
- GitHub Integration
  - Initialized repo and pushed: private `djflorence/ava-local-assistant`
  - Cleaned history to remove large `ava_memory/` binaries; updated `.gitignore`
  - Added README with quick start, structure, maintenance
  - CI (GitHub Actions): Windows audit+smoke on PR/push; Linux fatal lint
  - Nightly workflow: daily audit, components doc, test-data artifacts
  - Security/Deps: CodeQL weekly; Dependabot weekly (pip + Actions)
  - Repo hygiene: PR/Issue templates; CODEOWNERS; labels seeded (`voice`, `auto-loop`, `curiosity`)
  - Branch protection: recommended settings documented (UI toggle)
  - Agents: added Memory Gardener, Voice Health Monitor, Skills Watchdog, plus daily Agents Health workflow

## 2025-08-07 — v3.1.0
- Added oversight & protections to app:
  - Startup service logging
  - Action & error logs to files
  - Backup snapshot & rollback support
  - Session recap generator
  - Feature toggles & Audit mode
- Added project docs: Build Rules, Tech Docs, Checklist, updated Changelog

## 2025-08-07 — v3.0.0
- Persistent memory via ChromaDB PersistentClient
- Recall depth control, memory toggle
- Fail-safe degradation
- `memory_test.py` verification script

## 2025-08-07 — v2.0.0
- Persona-enabled chat with sidebar editing, temperature control

## 2025-08-07 — v1.0.0
- Minimal Streamlit GPT-4o chat with session history
