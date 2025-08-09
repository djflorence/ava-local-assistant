# AVA Components Inventory

This file is generated from `runtime/state/components.yaml`. Edit that file to update the inventory.

| Name | Type | Path | Owner | Feature Flag | Config | Logs | Deps |
|------|------|------|-------|--------------|--------|------|------|
| app_ui | ui | `app_v3_7_streamlit_skills.py` | core |  | `runtime/state/prefs.yaml, runtime/state/auto_policy.yaml` | `ava_logs/run.log, runtime/logs/events.jsonl` | `ava_core/mind/*, modules/*, skills/*` |
| voice_tts | core | `modules/voice.py` | voice |  | `data/voice.json` | `ava_logs/run.log` | `openai` |
| realtime_voice | core | `modules/realtime_voice.py` | voice | handsfree_voice | `` | `ava_logs/run.log` | `streamlit-webrtc, webrtcvad, av` |
| memory_store | core | `modules/memory.py` | memory |  | `` | `runtime/logs/memory.log` | `chromadb` |
| skills_runtime | core | `modules/skills_runtime.py` | skills |  | `` | `runtime/logs/skills.log` | `` |
| mind_identity | mind | `ava_core/mind/identity_continuity.py` | mind |  | `` | `runtime/logs/identity_continuity.jsonl` | `` |
| mind_reflection | mind | `ava_core/mind/reflection.py` | mind |  | `` | `runtime/logs/introspection.jsonl` | `` |
| mind_tone | mind | `ava_core/mind/style_blender.py` | mind |  | `runtime/state/prefs.yaml` | `runtime/logs/tone.log` | `` |
| mind_affect | mind | `ava_core/mind/affect.py` | mind |  | `runtime/state/prefs.yaml` | `runtime/logs/mood.log` | `` |
| mind_policy | mind | `ava_core/mind/policy.py` | mind |  | `runtime/state/prefs.yaml` | `runtime/logs/decisions.jsonl` | `` |
| curiosity_engine | mind | `ava_core/mind/curiosity.py` | curiosity | curiosity_enable | `runtime/state/tastes.yaml, runtime/state/prefs.yaml` | `runtime/logs/curiosity_ledger.jsonl, runtime/logs/decisions.jsonl, runtime/logs/news_promote.jsonl` | `` |
| e2e_trace | tool | `ava_core/e2e/trace.py` | qa |  | `` | `runtime/logs/e2e/*` | `` |
| auto_loop | tool | `tools/auto_loop.py` | qa |  | `runtime/state/auto_policy.yaml` | `runtime/logs/autoimprove/*` | `tools/auto_improve.py, tools/auto_apply.py, tools/auto_microedit.py` |
| proposal_builder | tool | `tools/proposal_builder.py` | qa |  | `runtime/state/auto_policy.yaml` | `runtime/logs/autoimprove/proposals/*` | `tools/auto_improve.py` |
| tray_agent | service | `services/tray_agent/agent.py` | tray | curiosity_tray | `` | `runtime/logs/curiosity_ledger.jsonl` | `winsdk` |

## Notes
- Feature flags should be defined/enforced in `runtime/state/auto_policy.yaml` or `runtime/state/prefs.yaml`.
- Keep paths and owners accurate; the Debug UI can reference this file.