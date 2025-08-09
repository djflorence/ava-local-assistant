
# AVA Self‑Awareness — Upgrade Roadmap (One‑Pager)
**Date:** 2025-08-08 • **Owner:** David / AVA Core  
**Goal:** Grow from **Lite v0.1.1** (two YAMLs + 3 APIs) to a richer, still-safe self-awareness—**without churn**.

---

## Invariants (don’t break these)
- **Stable APIs:** `whoami()`, `where_is()`, `explain()` stay unchanged (add intrinsics behind them).
- **Schema‑versioned data:** add `schema_version` to `self_model.yaml`, `self_inventory.yaml`, and any index files.
- **Read‑only by default:** allowlisted roots, excluded globs, `max_file_kb`, **no network** for self‑read.
- **SLO guardrails:** per‑turn self‑read ≤ **250ms** P80 (answers can fall back to inventory only). Indexing has its own budget.
- **Audit:** log `self.read` with path + bytes + result (`allowed|skipped|denied`). Never log file contents.

---

## v0.2 — Python AST Indexer (Tier‑1)
**Adds:** `indexer.py` → `runtime/state/code_index.jsonl` (modules/classes/functions + docstrings, first lines).  
**Use:** `where_is()` falls back to symbol search when inventory misses.

**Flags**
```env
SELF_INDEX_ENABLE=true
SELF_MAX_FILE_KB=512
SELF_MAX_FILES_PER_PASS=4000
SELF_INDEX_TIME_BUDGET_MS=90000
SELF_EXCLUDED_GLOBS="**/.git/**;**/*.env;**/secrets/**;**/node_modules/**"
```

**Acceptance**
- Full index completes under **90s** on repo; produces `code_index.jsonl` with ≥ 90% of `.py` files.
- “Where is <symbol>” returns top 3 paths with symbols when present.
- Out‑of‑roots and excluded globs never read; audit shows counts only.

**Rollback**
- Set `SELF_INDEX_ENABLE=false`; keep inventory‑only behavior.

---

## v0.3 — Multi‑Lang & Fuzzy Recall
**Adds:** lightweight extractors for **JS/TS/C#** (regex + simple parse). Optional embeddings in existing Chroma (`collection=self_code`) for recall.

**Flags**
```env
SELF_LANG_JS_TS_ENABLE=true
SELF_LANG_CS_ENABLE=true
SELF_EMBED_SELF_CODE=false      # true to enable embeddings
SELF_EMBED_COLLECTION=self_code
SELF_SEARCH_MODE=fuzzy|exact
```

**Acceptance**
- `where_is()` finds major symbols across added languages.
- P80 self‑read still ≤ **250ms**; if over, `SELF_SEARCH_MODE=exact` fallback kicks in.
- No binary deps added; everything runs in Windows Python env.

**Rollback**
- Flip language flags to false; leave Python index intact.

---

## v0.4 — “What Changed?” Diff Notes
**Adds:** `what_changed(since)` using git/diffs; writes **1–3 line** notes to memory with `source=self_code`, `commit` (opt‑in).

**Flags**
```env
SELF_DIFF_ENABLE=true
SELF_DIFF_WRITE_TO_MEMORY=true
SELF_DIFF_MAX_NOTES_PER_DAY=5
SELF_DIFF_NOTE_TTL_DAYS=120
```

**Acceptance**
- `what_changed(7d)` returns file list + concise notes with commit ids.
- Memory writes stay ≤ **5/day**; include `commit` + `evidence` (file path).
- If git unavailable, function returns a graceful “no VCS” message.

**Rollback**
- Disable flags; existing notes remain but are tagged with `source=self_code`.

---

## v0.5 — Self‑Explain Card (UI)
**Adds:** a rich card for answers with **file/symbol citations**, “Open file” chip (read‑only).

**Flags**
```env
SELF_UI_CARD_ENABLE=true
SELF_UI_OPEN_FILE_CHIP=true
```

**Acceptance**
- Card renders in ≤ **300ms** with citations; opens file viewer in read‑only mode.
- If UI health is degraded, fall back to plain text answer.

**Rollback**
- Disable flags; text answers remain.

---

## v0.6 — Guarded “Self‑Fix” via Maker–Checker (Later)
**Adds:** propose patch → preview diff → **Apply opens a PR** (no direct writes). **High‑radius, off by default.**

**Flags**
```env
SELF_FIX_ENABLE=false
SELF_FIX_REQUIRE_MAKER_CHECKER=true
SELF_FIX_ALLOWED_PATHS="none"      # explicit allowlist only
SELF_FIX_PREVIEW_TIMEOUT_MS=1200
```

**Acceptance**
- “Suggest a fix” returns a **diff preview** with blast radius & undo plan.
- Apply launches PR flow only if Maker–Checker is OK and path is allowlisted.
- No code is edited on disk without explicit approval.

**Rollback**
- Keep `SELF_FIX_ENABLE=false` (default).

---

## SLO & Degrade (story‑independent)
- Per‑turn self‑read budget: **P80 ≤ 250ms**, **P95 ≤ 500ms**; if exceeded, degrade to **inventory‑only** (skip index search/embeddings).
- Indexing budget: run on demand under **90s**; if exceeded, abort with partial index and keep last good snapshot.
- Never block normal chat; all self queries run in a **non‑blocking** helper.

---

## Schema & Meta (version for easy upgrades)
**Add to each file:**
```yaml
schema_version: 1
```

**Example meta file** `runtime/state/self_index.meta.json`:
```json
{
  "schema_version": 1,
  "indexed_at": "YYYY-MM-DDTHH:MM:SSZ",
  "commit": "abc123",
  "roots": ["C:/AVA/repo"],
  "excluded_globs": ["**/.git/**", "..."],
  "files_indexed": 3271
}
```

---

## Smoke Pack (quick sanity per rung)
- `whoami()` returns roots + limits correctly.
- `where_is("maker_checker")` → path (and symbols if index is on).
- Excluded glob test → denied with reason; logged as `skipped`.
- Index run completes under budget; produces non‑empty `code_index.jsonl`.
- UI card (if enabled) renders and degrades to text when health=down.
- Self‑fix (if ever enabled) never writes without Maker–Checker approval.

---

## Rollback Basics
- Flags are **feature toggles**; disable to revert behavior instantly.
- Keep previous `code_index.jsonl` + `self_index.meta.json` as a safe snapshot.
- No data loss: memory writes from v0.4 are additive and version‑tagged.

---

## Deliverables (per step)
- v0.2: `indexer.py`, `code_index.jsonl`, flags, smoke tests.  
- v0.3: extra extractors, optional embeddings, flags, smoke tests.  
- v0.4: `what_changed`, memory write path, flags, smoke tests.  
- v0.5: UI card + open‑file chip, flags, UI health test.  
- v0.6: diff previewer + PR launcher, strict policy, flags, smoke tests.
