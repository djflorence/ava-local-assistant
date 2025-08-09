
# AVA Self‑Awareness (Code‑Aware) — v0.1
**Date:** 2025-08-08 • **Owner:** David / AVA Core  
**Scope:** Enable AVA to *read herself* (read‑only) and answer “who am I / what can I do / where is X / why did I do Y?” with citations to files and symbols.

---

## 0) Principles
- **Read‑only first.** AVA can inspect code/config **without** editing or shelling out. Any future “fix myself” flow must go through Maker–Checker.
- **One memory path.** Store summaries in the unified memory with `source=self_code`. No parallel stores.
- **Redact secrets.** Never index `.env`, `secrets.*`, tokens, keys, or creds. Run a simple secret scan before indexing.
- **Auditable answers.** Every “I can do X” claim points to a file/symbol + commit hash.

---

## 1) What to add (modules + files)
```
modules/self/
  self_model.yaml           # identity, versions, roots, limits, capabilities summary
  inventory.yaml            # declared roots, drivers, finalizers, UI components
  indexer.py                # builds a code index (symbols + files) — read-only
  code_graph.jsonl          # output: {file, symbols, summary, hash, tags}
  search.py                 # BM25 + (optional) embeddings over code_graph
  explainer.py              # code hits → short English blurbs + pointers
  api.py                    # whoami()/limits()/capabilities()/where_is()/explain()/what_changed()
runtime/state/
  self_kb.jsonl             # concise self-knowledge snippets via unified memory
  self_index.meta.json      # {version, commit, indexed_at, roots, excluded_globs}
```
**self_model.yaml (minimum)**
- `id`, `name`, `version`, `build`
- `runtime`: OS, Python version, venv path
- `roots`: allowed paths to read (e.g., `C:\AVA\repo`, `%APPDATA%\AVA\runtime`)
- `limits`: read‑only, no network during self‑read, max file size
- `capabilities`: high‑level list (chat, finalizers, runner, drivers…)
- `policy`: needs consent to read private vault, etc.

---

## 2) The index (how she “reads herself”)
**Phase 1 (no native deps):**
- Python: parse with `ast` to extract modules/classes/functions + docstrings.
- Non‑Python: shallow index (path + first 50 lines summary + TODO markers).
- Exclude globs: `**/.git/**`, `**/node_modules/**`, `**/*.env`, `**/secrets/**`, `**/*.pkl`, `**/*.sqlite*`, `**/*.key`.

**Record example (per file):**
```json
{
  "file": "modules/ui/maker_checker.py",
  "hash": "sha256:…",
  "symbols": ["render_preview", "apply_plan", "undo_plan"],
  "summary": "Renders preview card, disables Apply until preview; wires Undo.",
  "tags": ["ui", "finalizer:plan", "safety:maker-checker"]
}
```

**Phase 1.5 (optional):**
- Add embeddings for summaries in Chroma (`collection=self_code`) to improve `where_is` recall.
- Add simple dependency edges from `import`/`from` to power `what_changed` explanations.

**When to run:**
- `self.index --full` (first time)  
- `self.index --since <commit>` after updates  
- (Optional later) watcher via `watchdog`

---

## 3) Tiny APIs AVA will call
- `whoami()` → identity from `self_model.yaml` + index meta.
- `limits()` → read‑only policy: roots, max file size, no network.
- `capabilities()` → derived from `inventory.yaml` + index (drivers, finalizers, tools).
- `where_is(symbol|feature)` → file path(s), symbol names, top snippet refs.
- `explain(module|file|feature)` → 3–7 lines of plain English + file pointers.
- `what_changed(since)` → changed files + human summary (from diffs).
- `whythis(turn_id)` → surface reasons from introspection/self‑check logs: e.g., “clarifier fired (ambiguity 0.61).”

All local; no network; answers include **citations** (paths/symbols/commit).

---

## 4) Chat behaviors (what users see)
- “**Can you see your files?**” → `whoami()` + `limits()` → “Yes, read‑only under `C:\AVA\repo` and `runtime\` (no secrets, no network).”
- “**What makes you up?**” → `capabilities()` + `explain('orchestrator')` → short component list with file refs.
- “**Where is maker‑checker implemented?**” → `where_is('maker_checker')` → path + symbols.
- “**What changed this week?**” → `what_changed(7d)` → bullets with files + commit id.

---

## 5) What to write into memory
Write concise self‑knowledge items only (no code blobs), with version tags:
```
key=component.maker_checker.summary
value="Renders preview, disables Apply until preview; Undo wired."
source=self_code
evidence="modules/ui/maker_checker.py#L…"
confidence=0.9
commit="…"
```
On reindex, mark older self‑knowledge as **superseded** if the commit moved.

---

## 6) Security & privacy
- **Default‑deny** outside declared roots.
- **Secret scan** before indexing; skip matches (AWS keys, JWT, OAuth, etc.).
- **Vault respect:** if a path intersects the private vault, require explicit consent to read.
- **Telemetry:** never send code content; only counts, file paths, and hashes.

---

## 7) Integration points (already in your stack)
- **Unified memory API** → uses `source=self_code` for self summaries.
- **Finalizers** → optional “Self‑Explain” card with file/symbol citations.
- **UI** → Debug ▸ **Self** tab: identity, limits, capabilities, “what changed,” quick search box.

---

## 8) Minimal install order (half‑day)
1. Create `modules/self/` with `self_model.yaml` + `inventory.yaml`.
2. Implement **indexer.py** (AST + shallow non‑py); run `self.index --full`.
3. Add **api.py** with `whoami/limits/capabilities/where_is/explain/what_changed/whythis`.
4. Wire chat intents for the common questions to the above APIs.
5. Write **5–10 self summaries** via unified memory (`source=self_code`).
6. Add Debug ▸ **Self** panel to display the info; no secrets shown.

---

## 9) Acceptance criteria
- “Can you see your files?” → returns accurate **roots + limits**.
- “Where is maker‑checker?” → returns **file path + symbol list** in one turn.
- “What are your finalizers?” → lists with **source files**.
- Full index completes in **< 5 minutes** on repo; produces `code_graph.jsonl`.
- No secrets indexed; out‑of‑roots attempts are blocked and explained.
- Self‑knowledge items include a **commit** and show up in unified memory.

---

## 10) Later (optional upgrades)
- **Diff summarizer:** auto “release notes” after updates; writes to `self_kb`.
- **Skill cards:** one per driver (inputs/outputs/undo) for richer `capabilities()`.
- **Self‑fix (gated):** propose patches via Maker–Checker + PR flow (not in v0.1).

---

## 11) Inputs I need from you
- **Repo root path(s):** e.g., `C:\AVA\repo` and any runtime directories to include.
- **Languages:** Python; any JS/TS/C#/others to index? (I’ll add simple rules.)
- **Secrets globs:** any extra folders to exclude beyond the defaults?
