# AVA PC Control — v0.5.3 (Aligned with v0.7 Core Glue)
**Date:** 2025-08-08 • **Owner:** David / AVA Core • **Targets:** Windows 11, Python 3.11  
**Prereqs:** v0.7 Unified Operating Spec (Orchestrator, Typed Policy, Finalizers, Maker–Checker UI)

> Purpose: update PC Control so it slots cleanly into the v0.7 stack—**mandatory dry‑run previews, auditable finalizer rules, UI health gating, capability discovery, JIT elevation, and strict network scopes**. No direct executes. Always preview → Apply → Undo.

---

## 0) TL;DR — What changed vs v0.5.2
- **Preview is mandatory.** New `runner_client.preview_plan()` returns **blast radius + diffs + elevation + undo + consent + ETA**. Apply is **disabled** until preview returns.
- **Plan finalizer is policy‑gated.** Plan can be chosen **only** when **Self‑check** is ON; else **only low‑radius plans** (create‑only, workspace‑scoped, no elevation).
- **Typed policy everywhere.** Runner reads `PolicyBundle.admin` and respects `require_maker_checker`/`elevation_required`.
- **Auditable picker.** `finalizer_choice` reads `runtime/state/finalizer_policy.yaml`. If UI health is degraded, Plan/Chips/Brief are **skipped**.
- **Capability map.** Runner publishes actions/consent/elevation; Chips discover capabilities dynamically.
- **Network allowlist.** Browser driver enforces **domain allowlist** and **workspace download** target—no silent cross‑domain IO.
- **Observability.** `audit_id` threaded through preview/apply/undo; `finalizer_trace.jsonl` logs why we picked Plan vs. Answer vs. Chips.


## 1) Architecture (PC Control slice)
```
modules/runner/
  service.py               # gRPC/IPC server; executes plans; emits audit events
  runner_admin.exe        # spawned on demand for UAC-elevated ops (JIT)
  drivers/                # app-specific drivers (see §5)
  preview.py              # computes PlanPreview incl. diffs & blast radius
  capability_map.py       # publishes runtime capabilities
modules/ui/
  maker_checker.py        # single renderer for preview→Apply/Undo (shared)
  chips.py                # app-aware chips (uses capability map)
ava_core/
  conductor.py            # events/turn context
  policy.py               # PolicyBundle (typed directives)
runtime/state/
  finalizer_policy.yaml   # auditable decision tree for finalizer_choice
  prefs.yaml              # unified prefs
runtime/logs/
  runner_audit.jsonl      # preview/apply/undo with audit_id
  finalizer_trace.jsonl   # which rule chose which finalizer
```
**Flow:** Intent → **plan build** → **preview_plan()** → Maker–Checker → Apply/Undo. No direct execution path.


## 2) Safety & Policy Integration
- Runner reads **typed** `PolicyBundle`:
  - `admin.require_maker_checker=True` → plan path only; no “quick execute”.
  - `admin.elevation_required=True` → show UAC note in preview; never auto‑advance.
- **Finalizer policy (excerpt)** ensures Plan is only chosen when safe:

```yaml
version: 1
priority_order: [CLARIFIER, PLAN_MAKER_CHECKER, ACTION_CHIPS, EXEC_ANSWER, PROGRESSIVE]
rules:
  - id: safe_plan
    if_all:
      - "policy.admin.require_maker_checker == true"
      - "ui.health.maker_checker == 'ok'"
      - "runner.preview.ready == true"
      - "policy.budget.selfcheck_enabled == true"
    choose: PLAN_MAKER_CHECKER
  - id: low_radius_plan_when_selfcheck_off
    if_all:
      - "policy.budget.selfcheck_enabled == false"
      - "runner.preview.ready == true"
      - "runner.preview.blast_radius == 'low'"
      - "runner.preview.elevation_required == false"
    choose: PLAN_MAKER_CHECKER
  - id: action_chips_when_app_known
    if_all: ["ui.health.chips == 'ok'", "ctx.app.known == true"]
    choose: ACTION_CHIPS
  - id: default_exec
    choose: EXEC_ANSWER
```

## 3) Runner Preview Contract (required)

```python
# runner_client.py
@dataclass
class PlanPreview:
    steps: list[dict]              # [{'driver':'powerpoint','action':'export_pdf','args':{...}}]
    blast_radius: str              # 'low'|'medium'|'high'
    diffs: list[dict]              # [{'path':'C:/..','op':'create|modify|move|delete','size_delta':+1234}]
    elevation_required: bool
    undo_plan: list[dict]          # inverse steps
    consent: str                   # 'low'|'medium'|'high'
    est_duration_ms: int
    audit_id: str

def preview_plan(plan: dict) -> PlanPreview: ...
```
**UI rules:** Apply is **disabled** until preview returns (≤800ms p95). Always show **blast radius, diffs, elevation badge, consent, Undo**. Apply/Undo log `audit_id`.

**Blast radius definitions:**
- **low:** create‑only under workspace; ≤5MB total; no registry/services; no elevation.
- **medium:** modifies files under workspace or user profile; may move/delete; no elevation.
- **high:** any elevation, registry/service changes, system folders → **ban by default** unless explicitly consented and confirmed.


## 4) Capability Map (discoverable actions)
On startup, Runner advertises capabilities:

```json
{
  "version":"cap-1.0.0",
  "drivers":{
    "powerpoint":{"actions":["export_pdf","merge"],"consent":"low"},
    "excel":{"actions":["autosize_columns","format_table"],"consent":"low"},
    "explorer":{"actions":["copy","move","delete","zip"],"consent":"medium"},
    "vscode":{"actions":["run_task","open_workspace"],"consent":"low"},
    "browser":{"actions":["open_url","download_file"],"consent":"medium","network":"allowlist"}
  }
}
```
**Chips** pull from this map; no hard‑coded action lists.


## 5) First 5 Drivers (v0.5.3 scope)
### 5.1 PowerPoint (export_pdf)
- **Action:** `export_pdf(input.pptx, output.pdf)`  
- **Preview:** steps=[export], blast_radius=low, diffs=[create output.pdf], elevation=false, consent=low, undo=[delete output.pdf].  
- **Errors:** missing file → clarify; password‑protected → clarify.

### 5.2 Excel (autosize_columns)
- **Action:** `autosize_columns(file.xlsx, sheet=*, cols=auto)`  
- **Preview:** steps=[open, autosize, save backup, write], blast_radius=medium (modifies file), diffs=[modify file], elevation=false, consent=low, undo=[restore backup].  
- **Guard:** create timestamped **.bak** next to original.

### 5.3 Explorer (copy/move/delete/zip)
- **Actions:** `copy src→dst`, `move`, `delete`, `zip folder→archive.zip`  
- **Preview:** list each path op; compute size deltas; blast_radius=medium for modify/delete; consent=medium; elevation=false (system paths **blocked**).  
- **Undo:** inverse ops (delete→restore from recycle if possible; move/copy→remove; zip→delete archive).

### 5.4 VS Code (run_task/open_workspace)
- **Actions:** run pre‑defined tasks, open a workspace.  
- **Preview:** steps=[open VSCode if needed, run task 'x']; blast_radius=low; consent=low; undo=[close task/log only].  
- **Guard:** only allow tasks declared in `.vscode/tasks.json` under workspace.

### 5.5 Browser (open_url/download_file)
- **Actions:** `open_url`, `download_file(url → workspace/…)`.  
- **Preview:** shows domain, target path, size (if known); blast_radius=low (open), medium (download); consent=medium; elevation=false.  
- **Guards:** enforce **domain allowlist**; **target folder must be under workspace**; no auto‑execute.


## 6) JIT Elevation & UAC
- Elevation spawns `runner_admin.exe` **only when preview says elevation_required=true**.
- Preview must show **UAC expected**; Apply pauses at prompt; **Undo should not require elevation** unless unavoidable.
- Elevated operations are **out of scope** for v0.5.3 except read‑only inspection; block high‑radius writes by default.


## 7) Network Scopes (Browser driver)
- Enforce `NETWORK_SCOPE=domains`; refuse any domain not on `NETWORK_DOMAINS`.
- Downloads land **inside** workspace; no temp execution; compute SHA‑256 and log.
- First use of a new domain → Maker–Checker asks consent (24h grant/deny/never).


## 8) Intent Mapping (no direct exec)
- Keep strong intent threshold: `INTENT_CONFIDENCE_MIN=0.78`.  
- **Flow:** intent → plan → **preview** → Maker–Checker → Apply/Undo.  
- If mapping is unsure, show **clarifier** chip/options instead of guessing.


## 9) UI Health Gating
- `ui/health.py` publishes: `maker_checker`, `chips` = `ok|degraded|down` (polled every 60s).  
- `finalizer_choice` **skips** Plan/Chips if component not `ok`.  
- CI runs **smoke** (render dummy preview/plan) and **snapshot** tests for Maker–Checker & Chips each commit.


## 10) Observability & Audit
- `runner_audit.jsonl` includes `{thread_id, turn_id, audit_id, action, preview|apply|undo, result, paths, hash}`.  
- `finalizer_trace.jsonl` logs rule id + inputs hash per turn.  
- Dashboard shows Apply/Undo rate, elevation prompts, preview p95 (≤800ms).


## 11) Degradation Chain Interop
- If **Self‑check OFF**: Plan allowed only for **low‑radius** (create‑only, workspace, no elevation). Else fallback to Answer with a **“Preview available”** chip.  
- If **NLI OFF**: unaffected for Plan; News Brief suppressed (out of PC control scope).  
- Progressive send allowed: Answer at ~5.5s, follow‑up with preview card ≤9s.


## 12) Env (PC Control slice)

```env
# Maker–Checker & Runner
RUNNER_PREVIEW_REQUIRED=true
RUNNER_PREVIEW_TIMEOUT_MS=800
RUNNER_PREFLIGHT_ON_SUGGESTED_ACTION=true

# Finalizers / gating
UI_HEALTH_POLL_SEC=60
FINALIZER_TRACE_ENABLE=true
FINALIZER_REQUIRE_SELFCHECK_FOR_PLAN=true
FINALIZER_ALLOW_LOW_RADIUS_PLAN_WHEN_SELFCHECK_OFF=true
FINALIZER_LOW_RADIUS_DEFINITION=create_only,workspace_scope,size_lt_5mb

# Intent mapping
INTENT_CONFIDENCE_MIN=0.78
INTENT_REQUIRE_DRYRUN=true   # kept for legacy; preview is authoritative

# Network (Browser)
NETWORK_SCOPE=domains
NETWORK_DOMAINS=example.com,contoso.com   # fill with your allowlist
DOWNLOAD_TARGET_ROOT=%WORKSPACE%          # enforced

# SLO / Degrade (from v0.7 core; listed for completeness)
DEGRADE_CHAIN=NLI,SELFCHECK,FUN,CURIOSITY
DEGRADE_P95_MS=6000
```

## 13) Acceptance Criteria
- **Preview First:** 100% of Apply events have a preceding `preview_plan()`; Apply disabled until preview; preview p95 ≤ 800ms.  
- **Undo Works:** FS ops undo cleanly; Excel autosize restores backup; export_pdf deletes output on Undo.  
- **Elevation JIT:** elevation only occurs when preview says so; preview shows UAC note; Undo not elevated (where feasible).  
- **Network:** Browser enforces allowlist; downloads to workspace; hashes logged.  
- **UI Health:** degraded Maker–Checker/Chips are never selected by the picker.  
- **Auditability:** every action logs `audit_id`; finalizer trace recorded per turn.  
- **No direct exec:** there is no code path that executes without preview → Apply.  
- **Security:** system paths and registry/service writes blocked in v0.5.3.


## 14) Rollout
1) Implement `preview_plan()` across the 5 drivers + Undo paths.  
2) Publish capability map; wire Chips to discover actions.  
3) Add `finalizer_policy.yaml`; enable trace logging; CI smoke & snapshot tests for Maker–Checker/Chips.  
4) Ship behind flags; 72h soak; monitor preview p95, Apply/Undo success, policy_denied counts.  
5) Enable low‑radius‑when‑self‑check‑off; keep high‑radius blocked until post‑soak review.


## 15) Stubs (for implementers)
**Example preview payload (Excel autosize):**

```json
{
  "steps":[{"driver":"excel","action":"autosize_columns","args":{"file":"C:/work/sheet.xlsx","sheet":"*"}}],
  "blast_radius":"medium",
  "diffs":[{"path":"C:/work/sheet.xlsx","op":"modify","size_delta":+2048}],
  "elevation_required":false,
  "undo_plan":[{"driver":"fs","action":"restore_backup","args":{"file":"C:/work/sheet.xlsx.bak"}}],
  "consent":"low",
  "est_duration_ms":650,
  "audit_id":"urn:ava:audit:..."
}
```