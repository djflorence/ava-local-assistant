# AVA Tech Docs

## Current Architecture
- **app_v3_streamlit_memory.py** – Streamlit UI + GPT-4o + logging/oversight
- **modules/memory.py** – ChromaDB wrapper (PersistentClient, embeddings via OpenAI)
- **(planned) modules/emotions.py** – Emotions wrapper (plugin-ready, trauma-free)
- **memory_test.py** – CLI sanity test for persistence

## Directories
- Root: `C:\AVA_NEW`
- Modules: `C:\AVA_NEW\modules`
- Backups: `C:\AVA_NEW\backups` (auto-created)
- Logs (files):
  - `app_log.txt` (JSONL events)
  - `error_log.txt` (tracebacks)
  - `session_log.txt` (session recaps)

## Environment
- Python ≥ 3.10
- Packages: `streamlit`, `openai`, `chromadb`, `tiktoken`
- Env vars: `OPENAI_API_KEY`

## Memory Pipeline
1. User message → optional store (if memory enabled)
2. Query embeddings → top-K recall from Chroma
3. Inject recall block (small, targeted) into messages for GPT
4. Assistant reply → optional store

## Oversight & Logging
- Startup reports: API key presence, memory init path, feature toggles
- Per-event logs: user/assistant messages, memory add/retrieve, backups
- Errors → `error_log.txt` with full traceback

## Backups & Rollback
- Snapshot button copies core files to `/backups/<filename>_<timestamp>.bak`
- Core files: `app_v*`, `modules/*.py`, and project `*.md`

## Run
```bat
cd C:\AVA_NEW
streamlit run app_v3_streamlit_memory.py
