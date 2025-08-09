# AVA - Local AI Assistant (Windows + Python 3.11) 
 
AVA is a modular, local-first AI assistant with voice (OpenAI TTS), memory (ChromaDB), a skills system, and an automated improvement loop. Built for Windows 11 with Streamlit UI. 
 
## Quick start 
 
PowerShell (Windows): 
 
` 
python -m venv .venv311 
.\.venv311\Scripts\Activate.ps1 
python -m pip install --upgrade pip 
pip install -r requirements.txt 
 
# Main UI 
python -m streamlit run app_v3_7_streamlit_skills.py --server.port 8505 
 
# Minimal voice test (Nova + tts-1-hd) 
python -m streamlit run app_min_voice_test.py --server.port 8519 
` 
 
Set OPENAI_API_KEY in your environment before running. 
 
## Project layout 
 
- app_v3_7_streamlit_skills.py - Main Streamlit UI (chat, skills, memory, debug) 
- modules/ - Voice, memory, skills runtime, runner stubs 
- ava_core/ - Mind modules (affect, tone/style blender, policy/finalizer, curiosity, e2e) 
- skills/ - Modular skills (/calc, /mem, /profile, /status, .) 
- tools/ - E2E runners, auto-improve, audit, maintenance 
- runtime/ - State, logs, generated artifacts (git-ignored) 
 
## Maintenance 
 
- Audit health: 
` 
.\.venv311\Scripts\python.exe tools\audit.py 
` 
- Logs + audio cleanup (daily at 03:00): 
` 
` 
 
## Notes 
 
- Local data (ChromaDB, logs, captured audio) is ignored by .gitignore. 
- Hands-free WebRTC capture is experimental; Windows Voice Access is a reliable alternative for dictation.
