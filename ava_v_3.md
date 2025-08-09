# AVA v3.x — System Architecture & Developer Guide

> This document explains how the AVA workspace is structured, what each part does, how data flows through the system, and how to extend it safely. It reflects the working state we built together (v3.0 → v3.7), including Memory, Profile, Emotions, Skills, and the Streamlit apps.

---

## 1) Big‑picture overview

AVA is a **modular assistant** you run locally. Each capability is a plug‑in (a *skill*). The chat app orchestrates a loop:

1. **UI input** (Streamlit chat box) →
2. **Skill router** checks if the message is a slash command (e.g., `/todo add …`) →
3. If a command: runs the **target skill** and shows its result →
4. If not a command: builds an LLM **prompt** from *System Persona* + *Profile facts* + *Emotions state* + *recent messages* + **retrieved Memory** (RAG) →
5. Sends to OpenAI → gets reply → optionally updates **Memory** and UI.

Everything is designed to be **replaceable**:
- Skills are independent files under `skills/`.
- The router is generic; it discovers skills dynamically and persists a registry to `data/capabilities.json`.
- Persistent user data lives under `data/` (simple JSON files and Chroma’s vector store).
- Streamlit apps are separate top‑level scripts so you can iterate without breaking the core.

---

## 2) Directory layout

Your project root is `C:\AVA_NEW` (examples below use Windows paths):

```
C:\AVA_NEW
│  app_v3_2_streamlit_memory_debug.py   # older memory+profile debug UI (kept for reference)
│  app_v3_3_streamlit_tabs.py           # clean chat (tabbed) variant
│  app_v3_3_streamlit_tabs_lazy.py      # same as above but lazy-loads memory
│  app_v3_5_streamlit_emotions.py       # emotions alpha UI (older)
│  app_v3_6_streamlit_emotions_persisted.py # emotions persisted across reruns
│  app_v3_7_streamlit_skills.py         # current chat + skills manager UI
│  memory_test.py                        # quick CLI test for Chroma memory
│
├─.venv311\                             # Python 3.11 virtual environment
├─data\                                  # local state & registries
│     capabilities.json                  # discovered skills registry (auto-generated)
│     skills_state.json                  # enabled/disabled toggles (auto-generated)
│     todos.json                         # todo skill storage
│     profile.json                       # profile store (if present)
│     emotions.json                      # persisted mood/energy (v3.6+)
│
├─modules\
│     memory.py                          # memory store abstraction (Chroma)
│     profile_store.py                   # simple JSON-based profile facts
│     skills_runtime.py                  # discovery, registry, state, dispatch
│     ... (other small helpers as added)
│
└─skills\                                 # each capability lives here
      memory\
      │    skill.py                      # /mem search/add to conversation memory
      │
      calc\
      │    skill_calc.py                 # /calc, /calculator, /math – safe eval of expressions
      │
      todo\
      │    skill_todo.py                 # /todo add|list|done|delete|clear|rename
      │
      skill_profile.py                   # /profile get/set user facts (e.g., user.location)
```

> Notes
> - Some early files appear under `modules/` in your history (e.g., a debug app). For v3.7 moving forward, treat **apps as root‑level scripts** and **runtime libraries under `modules/`**.
> - The `data/` directory is the only place we write user state by default.

---

## 3) Environment & dependencies

- **Python**: 3.11 (we standardized on this to keep Stable Diffusion compatibility and to avoid multi‑interpreter confusion on Windows).
- **Virtual env**: `.venv311` in the project root.
- **Core libs**:
  - `streamlit` for the UI.
  - `openai` client library.
  - `chromadb` for vector memory (RAG). We use the **new client style** to avoid the legacy-config crash.
  - `tiktoken` (token counting/helpful utilities).

**Environment variables**
- `OPENAI_API_KEY` must be present in the environment (the UI checks and logs a ✅ if found).

> Tip: on Windows PowerShell you can set it with:
> `setx OPENAI_API_KEY "sk-…"` then restart the shell.

---

## 4) Core modules

### 4.1 `modules/memory.py`
**Responsibility**: persistent, queryable conversation memory using Chroma.

- Uses Chroma’s **non‑deprecated client**. The previous error you hit was the legacy constructor; we replaced it with the new initialization so it works across restarts.
- Stores messages/facts you explicitly add (via `/mem add …`) or that the app chooses to save.
- Exposes: initialize vector store, add texts with metadata (session id, who said it), and **search** (k nearest) by query to retrieve relevant memories for the LLM.

**Data**: Chroma keeps its own files under a local path inside `data/` (or Chroma’s default app dir). It’s safe to delete if you want a cold reset (you’ll just lose memories).

### 4.2 `modules/profile_store.py`
**Responsibility**: simple key–value facts about the user and system (e.g., `user.location = MA`).

- Backed by `data/profile.json`.
- The **Profile skill** (`/profile`) reads/writes this, and the chat prompt can inject these facts into the system message so the model “knows” e.g., your name or home state without re-asking.

### 4.3 `modules/skills_runtime.py`
**Responsibility**: *the plug‑in system*.

- **Discovers** skills by scanning `skills/**/skill*.py` and `skills/skill*.py`.
- **Imports** each skill module safely under a unique runtime name.
- **Extracts metadata** in a permissive way (supports any of: `METADATA` dict; `get_metadata()`; `register()`; or loose attributes like `NAME`, `COMMANDS`, …).
- Builds a **registry**:
  - `registry.skills[<key>] = { name, version, description, commands, aliases, module_path, enabled, status, errors }`
  - `registry.commands['/calc'] = 'calc'` (maps commands to skill keys)
- Writes the registry to `data/capabilities.json`.
- Maintains `data/skills_state.json` for per‑skill **enabled/disabled** toggles.
- Exposes a **class API** (`SkillManager`) used by the Streamlit app:
  - `list()` → UI listing (always includes an `errors` field so the UI never KeyErrors)
  - `enable()/disable()/is_enabled()` → flip state and persist
  - `dispatch(text)` → if `text` starts with `/`, find matching command and call the skill’s handler.

**Runtime contract for a skill**
- Provide **metadata**: name, version, description, `commands` and optionally `aliases` (all should be slash‑prefixed, e.g., `/calc`).
- Provide a callable entrypoint named one of: `run`, `handle`, `handle_command`, or `dispatch` with the signature `(cmd, arg) -> dict | primitive`.
- Return a **dict** with `ok: true/false` and a `result` or `error` when possible. The UI shows whatever you return.

> The router is intentionally dumb: it just looks up the command, checks if the skill is enabled, imports the module fresh, and calls the entrypoint.

### 4.4 Emotions (v3.5 → v3.6 persisted)
**Responsibility**: keep a light emotional context that nudges text responses and (later) will drive TTS style.

- State: `{ mood: neutral|friendly|frustrated|… , intensity: 0–1, energy: 0–1 }`.
- v3.6 persists this as `data/emotions.json` so it **survives reruns** and tab switches. The Emotions tab lets you override manually and apply.
- The chat prompt **injects the emotional context** so replies subtly adapt. (If you crank *frustrated + high intensity*, AVA should get more terse/practical; if *friendly + medium energy*, more warm/curious.)

> The goal is a **non‑blocking** signal, not a hard filter. We keep it light to avoid erratic model behavior.

---

## 5) Skills library

All skills live under `skills/`. Current set:

### 5.1 `skills/calc/skill_calc.py`
- Commands: `/calc`, `/calculator`, `/math`
- Safely evaluates math expressions (no `eval` exposure). Intended for quick arithmetic in chat or in the Skills page “Try a command”.

### 5.2 `skills/memory/skill.py`
- Command: `/mem`
- Subcommands for quick memory actions (search/add by message). Handy for testing the vector store in isolation.

### 5.3 `skills/skill_profile.py`
- Command: `/profile`
- `get` returns profile facts; `set` writes them. Keys can be dotted (e.g., `user.location=MA`).
- The chat UI may read profile facts to greet you by name, reference state, etc.

### 5.4 `skills/todo/skill_todo.py`
- Command: `/todo`
- Minimal personal task list: `add`, `list`, `done`, `delete`, `clear`, `rename`.
- Persists to `data/todos.json`.

**Enabling/disabling skills**
- Go to **Skills** tab → each card has a toggle. State is written to `data/skills_state.json` and reflected in the runtime registry. Disabled skills won’t answer commands.

---

## 6) Streamlit apps (UIs)

You have a few scripts so we can iterate without breaking:

- **v3.2** `app_v3_2_streamlit_memory_debug.py` — Memory+Profile debug panel with token/latency metrics.
- **v3.3** `app_v3_3_streamlit_tabs*.py` — “Clean Chat”, with separate tabs for Chat / Memory / Profile / Debug. The *lazy* variant delays heavy init until needed.
- **v3.5** `app_v3_5_streamlit_emotions.py` — first Emotions alpha controls.
- **v3.6** `app_v3_6_streamlit_emotions_persisted.py` — emotions state persists between reruns.
- **v3.7** `app_v3_7_streamlit_skills.py` — **current**: Chat + Skills Manager + Profile + Memory + Debug. It uses `SkillManager` throughout and auto‑renders the capabilities registry.

**Common UI elements**
- **Chat** tab: input box; if message starts with `/` it routes to skills; otherwise it builds the LLM prompt with persona + profile + emotions + (lazy) memory recall.
- **Memory** tab: view session id; search ping; recall depth slider.
- **Profile** tab: tiny form to view/add profile facts that are injected into prompts.
- **Emotions** tab: enable/persist toggle + sliders + “Apply state”.
- **Skills** tab: discovery + toggles + live command tester. Also shows the **Skills Root** and the loaded metadata for each skill.
- **Debug** tab: selected runtime info, environment checks, token usage.

---

## 7) Chat pipeline (non‑command path)

1. User types a message (not starting with `/`).
2. The app collects:
   - **System Persona** (editable text area in the UI)
   - **Profile facts** from `profile_store`
   - **Emotions** (mood/intensity/energy) with a light, descriptive sentence
   - **Memory**: top `N` retrieved snippets (recall depth slider)
   - The **recent chat turns** (to maintain context)
3. It composes a prompt and calls the OpenAI Chat API.
4. The response is rendered, and optionally specific facts can be saved to Memory (/ via `/mem add …`).

This design keeps the LLM logic isolated from “tools.” Skills (commands) happen **before** the LLM call.

---

## 8) Data persistence

- `data/capabilities.json` — **auto‑generated** registry of skills with commands and enabled flags. Safe to delete; it will be rebuilt on reload.
- `data/skills_state.json` — just `{ "<skillKey>": { "enabled": true|false } }`.
- `data/todos.json` — todo records `{ id, text, done, created_at }`.
- `data/profile.json` — flat/dotted key map `{ "user.name": "David", "user.location": "MA" }`.
- `data/emotions.json` — `{ mood, intensity, energy }`.
- **Chroma storage** — vector DB files created by the Chroma client (path depends on our Memory config; kept within the project data area in our setup).

Back up the `data/` folder to preserve state. Deleting “resets” AVA (you’ll just re‑enter facts and rebuild memory).

---

## 9) Running and debugging

**Start the app (current)**
- Activate your venv (or call it explicitly) and run:
  - `.venv311\Scripts\python.exe -m streamlit run app_v3_7_streamlit_skills.py --logger.level=debug`
- The terminal prints a **Local URL** (usually `http://localhost:8501`).

**Logs you may see**
- *Watcher created for …* — Streamlit’s file watcher; harmless. It lists paths it’s monitoring for hot‑reload.
- *Ignoring changed path … tzdata/zoneinfo …* — also harmless; filesystem noise on Windows.
- Memory/skills initialization lines, and any error with the exact file+line — copy these to fix fast.

**Common pitfalls (and our fixes)**
- **Chroma legacy-config error** — fixed by using the *new* client constructor in `modules/memory.py`.
- **Multiple Python versions** — we standardized to **3.11** and call the venv explicitly to avoid mixing.
- **UI KeyError: `errors`** — the skills UI now expects every skill to expose an `errors` array; the runtime ensures it.
- **`SkillManager` missing attributes** — the v3.7 runtime provides `list()`, `enable()`, `disable()`, `is_enabled()`, and `dispatch()` specifically for the Streamlit pages.

---

## 10) Adding a new skill (conceptual)

1. Create a new folder under `skills/<your-skill>/`.
2. Add a Python file named `skill_<your-skill>.py`.
3. Provide metadata (name, version, description, commands/aliases) using either a `METADATA` dict, a `get_metadata()` function returning a dict, a `register()` returning a dict, or loose constants (`NAME`, `VERSION`, `COMMANDS`, etc.). Ensure commands are **slash-prefixed** like `/weather`.
4. Implement one entrypoint (`run`, `handle`, `handle_command`, or `dispatch`) that accepts `(cmd, arg)` and returns a dict with `ok: true/false` and `result` or `error`.
5. Open the UI → **Skills** → **Reload skills**. Your skill should appear with its commands.
6. Test with the inline *Try a command* box or directly from Chat using `/yourcmd …`.

> Keep skills **pure**: read/write only within `data/` (or your own subfile). Avoid global state to keep hot‑reload stable.

---

## 11) How “awareness” will work

Right now, awareness is implicit via `capabilities.json` and the Skills page. To make AVA proactively mention what she can do, we’ll add:

- A small **system tool‑awareness prompt** that summarizes enabled skills (names + one‑line capabilities) and injects it into the LLM system message.
- A periodic **capability refresh** (on app start and on Skills reload) so the awareness stays up to date.
- Optional **auto‑suggestions**: when a user asks something that matches a known command, AVA can suggest using it (e.g., “Want me to add that to your todo list?”).

This is intentionally planned as a later step so we can stabilize basic functionality first.

---

## 12) Security, privacy, and resets

- All data is **local** to `C:\AVA_NEW\data`. No cloud writes except to the OpenAI API during chat.
- Profile facts may be personal; keep the repo private and back up `data/` carefully.
- To reset: stop Streamlit, delete `data/` (or just the file you want to reset), and rerun. Skills registry will rebuild; you’ll lose todos/profile/emotions/memory as appropriate.

---

## 13) Roadmap (near‑term)

- **Skill awareness** injection into chat prompts (as above).
- **Voice**: STT/TTS, with Emotions driving prosody.
- **Scheduler** skill: reminders/alerts (e.g., “tell me at 4pm” → stores a local alarm and surfaces in the UI).
- **Richer Memory** authoring UI: search, edit, delete.
- **Packaging**: consolidate a single launcher script and a `requirements.txt` pinned for 3.11.

---

## 14) FAQ / Troubleshooting quick hits

- *“The app loads but the page is blank.”* — Wait for the terminal to show `ONE_OR_MORE_SESSIONS_CONNECTED`. If stuck, Ctrl+C then rerun.
- *“My new skill doesn’t show up.”* — Confirm filename pattern (`skill*.py`) and slash‑prefixed commands; click **Reload skills**.
- *“/calc works in Skills page but not in Chat.”* — Ensure the skill is **enabled** and the Chat page is using the same `SkillManager` instance (v3.7 app does this).
- *“She remembered my name but didn’t add it to Profile.”* — Use `/profile set user.name=David` once; we can add an auto‑promote rule later (ask before writing).

---

## 15) What’s safe to change vs. stable contracts

- **Safe to change**: any Streamlit app file (you can clone one to make a new view); the system persona text; emotions list; UI controls; the internal look/feel.
- **Stable contracts**:
  - Skill discovery rules: `skills/**/skill*.py` and `skills/skill*.py`.
  - Skill entrypoint signature `(cmd, arg)`.
  - Registry format persisted in `data/capabilities.json`.
  - Enabled/disabled persisted in `data/skills_state.json`.
  - Profile stored as simple JSON key–value (dotted keys ok).

---

## 16) One‑page mental model

```
[Streamlit Chat] ──► [Is it a /command?] ──(yes)──► [SkillManager.dispatch] ─► [skill_* handler]
          │                              │
          └───────────────(no)───────────┴──► Build prompt: Persona + Profile + Emotions + Memory
                                              ► OpenAI Chat ► Render reply ► (optional) /mem add
```

If you remember this graph and the folders above, you can extend AVA without painting us into a corner.

---

**End of document** — ask for any clarifications and we’ll add examples or diagrams where you want them. 

