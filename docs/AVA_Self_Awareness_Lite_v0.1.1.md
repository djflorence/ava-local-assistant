
# AVA Self‑Awareness **Lite** — v0.1.1
**Date:** 2025-08-08 • **Owner:** David / AVA Core  
**Goal:** Let AVA credibly answer “Who am I?”, “Where is X defined?”, and “What changed?” using a **read‑only** view of her own code — **without** heavy indexing or new dependencies.

---

## 0) TL;DR
Ship two hand‑written files and three tiny APIs. That’s it.
- **`self_model.yaml`** — identity, roots, limits (read‑only).  
- **`self_inventory.yaml`** — list of major components → primary file path + a 2–4 line human note.  
- **APIs:** `whoami()`, `where_is(name)`, `explain(name|file)` wired to chat intents.  
- **Optional Tier‑1 (small):** one‑pass Python AST index to answer symbol lookups when inventory misses.

No watchers, no embeddings, no new store. Default: **no persistent self‑insights** (ephemeral answers).

---

## 1) Scope & Non‑Goals
**In scope**
- Read‑only self introspection under an **allowlisted repo root**.  
- File path + symbol naming for top components.  
- Plain‑English explanations (short) sourced from your `self_inventory.yaml` notes or docstrings.  

**Out of scope (v0.1.1)**
- Editing/fixing code, shell access, or running tests.  
- Background file watchers, embeddings/Chroma for code, or “release notes”.  
- Large memory writes about self (optional 3–5 summaries only).

---

## 2) Files to Add (small, explicit)
```
modules/self/
  self_model.yaml        # identity + limits + roots (read‑only)
  self_inventory.yaml    # components → file path + short note
  api.py                 # whoami/where_is/explain (read index/YAMLs only)
  (optional) indexer.py  # Tier‑1: build code_index.jsonl from Python AST
runtime/state/
  code_index.jsonl       # Tier‑1 output (only if you enable the indexer)
```
Keep everything read‑only. Deny reads outside `roots`.

---

## 3) YAML Schemas (minimal & practical)
### 3.1 `self_model.yaml`
```yaml
id: ava
version: 0.7.x
build: local-dev
runtime:
  os: Windows 11
  python: 3.11
roots:
  - "C:\AVA\repo"           # allowlisted base
limits:
  read_only: true
  max_file_kb: 512           # hard cap per file read
  network_during_self_read: false
policy:
  redact_secrets: true
  excluded_globs:
    - "**/.git/**"
    - "**/node_modules/**"
    - "**/*.env"
    - "**/secrets/**"
    - "**/*.sqlite*"
    - "**/*.key"
```

### 3.2 `self_inventory.yaml`
```yaml
components:
  orchestrator:
    file: "ava_core/conductor.py"
    note: "Coordinates finalizers; provides TurnContext and event bus."
  finalizers:
    file: "ava_core/finalize.py"
    note: "Picks output mode (answer, plan, chips...). Uses policy + UI health."
  maker_checker_ui:
    file: "modules/ui/maker_checker.py"
    note: "Shows preview; disables Apply until preview; supports Undo."
  runner_service:
    file: "modules/runner/service.py"
    note: "Executes plans via drivers; read-only here."
  drivers_excel:
    file: "modules/runner/drivers/excel.py"
    note: "Autosize/format; creates .bak before writes (PC Control)."
  story_finalizer:
    file: "modules/mind/story/story_engine.py"
    note: "CYOA onboarding beats; consent strip; writes preferences."
```

> Add/trim entries as needed; the power is in the **human note**. Two lines max per item.

---

## 4) API Contracts (tiny, deterministic)
All APIs are local and read‑only.

**4.1 `whoami()` → Identity & Limits**  
**Returns (dict):**
```json
{
  "id": "ava",
  "version": "0.7.x",
  "roots": ["C:/AVA/repo"],
  "limits": {"read_only": true, "max_file_kb": 512, "network": false},
  "excluded_globs": ["**/.git/**", "..."]
}
```

**4.2 `where_is(name: str)` → Path (+ symbols if available)**  
Resolution order: inventory match → (optional) index match → not found.  
**Returns (dict):**
```json
{
  "query": "maker_checker",
  "hits": [{"file": "modules/ui/maker_checker.py", "symbols": ["render_preview","apply_plan","undo_plan"]}]
}
```

**4.3 `explain(target: str)` → 2–4 line blurb + pointer**  
Pull `note` from inventory; else show docstring/first lines (safe length).  
**Returns (dict):**
```json
{
  "target": "orchestrator",
  "summary": "Coordinates finalizers; provides TurnContext and event bus.",
  "source": "ava_core/conductor.py"
}
```

> (Optional) `what_changed(since)` can arrive later once you want diffs.

---

## 5) Optional Tier‑1 Indexer (Python‑only, one pass)
**Purpose:** Answer symbol searches when inventory doesn’t have an entry.

- Walk `roots` and parse `.py` files with `ast` to collect module/class/function names + docstrings.  
- Emit `runtime/state/code_index.jsonl` records:
```json
{"file": "modules/ui/maker_checker.py",
  "symbols": ["render_preview","apply_plan","undo_plan"],
  "doc": "Renders preview card and handles Apply/Undo.",
  "first_lines": "def render_preview(...\n  ..."}
```
- **No watcher.** Trigger manually (startup or “Reindex self” command).  
- **Respect limits/secrets** from `self_model.yaml`.  
- **Hard bounds:** max files per pass, max file KB, and total time budget (e.g., 90s).

---

## 6) Intent Wiring (chat layer)
Map common phrasings to the three APIs:

- “Who are you / can you see your files / what are your limits?” → `whoami()`  
- “Where is *maker‑checker* / *runner* / *finalizers* / *story engine*?” → `where_is(name)`  
- “Explain *orchestrator* / *driver X* / *file path*.” → `explain(target)`

**Answer template (keep it crisp):**
> *“Yes—read‑only under `C:\AVA\repo` (no network, max 512KB per file). The **maker‑checker UI** is in `modules/ui/maker_checker.py` (symbols: `render_preview`, `apply_plan`, `undo_plan`).”*

---

## 7) Safety (simple, enforceable)
- **Default‑deny** reads outside `roots`.  
- Skip files matching `excluded_globs`.  
- Enforce `max_file_kb`.  
- **No writes, no network**, no shell.  
- Audit log: `self.read` events with path + bytes + result (`allowed|skipped|denied`).

---

## 8) (Optional) Minimal Memory Writes
Default is ephemeral answers. If you want a tiny amount of durable self‑knowledge, allow **3–5** entries:
```
key=component.maker_checker.summary
value="Preview card; Apply gated by preview; Undo supported."
source=self_code
confidence=0.9
evidence="modules/ui/maker_checker.py"
ttl_days=365
```
Everything else remains in YAMLs or the index file.

---

## 9) Rollout (1 PR; +1 if you add the indexer)
**PR1 (required)**
1) Add the two YAMLs under `modules/self/`.  
2) Implement `api.py` with `whoami/where_is/explain`.  
3) Wire chat intents; add audit logging for self reads.  
4) Ship behind `SELF_ENABLE=true`.  

**PR2 (optional)**  
5) Add `indexer.py`, emit `code_index.jsonl`; add the fallback in `where_is()`.  
6) Add a “Reindex self” command (manual).

**Feature flags:**
```env
SELF_ENABLE=true
SELF_INDEX_ENABLE=false         # turn on only if you add Tier‑1
SELF_MAX_FILE_KB=512
SELF_MAX_FILES_PER_TURN=10
SELF_EXCLUDED_GLOBS="**/.git/**;**/*.env;**/secrets/**;**/node_modules/**"
```

---

## 10) 10‑Minute Smoke Tests
- “Can you see your files?” → shows **roots + read‑only limits**.  
- “Where is maker‑checker?” → returns **path** (and symbols if indexer on).  
- “Explain orchestrator.” → returns **2–4 line** summary + file path.  
- Ask for a bogus symbol → “Not found; searched N files under C:\AVA\repo.”  
- Attempt outside roots → denied with a short explanation.

---

## 11) Acceptance Criteria
- **Coverage:** Inventory lists the 6–10 core components you care about.  
- **Correctness:** Paths are valid; `whoami` limits match config.  
- **Safety:** No reads outside roots; excluded globs respected.  
- **Performance:** Each answer ≤ your normal chat budget (no noticeable delay).  
- **Auditability:** Self‑reads are logged with path + bytes; no content logged.

---

## 12) Future (only if needed later)
- Add `what_changed(since)` using git/diff.  
- Add a compact **Self‑Explain** card in the UI.  
- Add watchers/diff summaries **only** if you find yourself using this daily.
