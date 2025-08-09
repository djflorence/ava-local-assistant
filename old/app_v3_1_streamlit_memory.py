# AVA v3.1.0 — Streamlit Chat + Memory + Oversight (startup logging, file logs, backups, session recap)
# Path: C:\AVA_NEW\app_v3_streamlit_memory.py
# Requires: streamlit, openai, chromadb, tiktoken
# Notes: Emotions module not integrated yet (placeholder toggle only). Trauma-free baseline.

import streamlit as st
from openai import OpenAI
import os, json, shutil, traceback
from datetime import datetime
from pathlib import Path

# 🔥 BLADE RUNNER CYBERPUNK THEME 🔥
st.markdown("""
<style>
    /* Import Google Fonts for cyberpunk aesthetic */
    @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Rajdhani:wght@300;400;500;600;700&display=swap');
    
    /* Global Dark Theme - Blade Runner Style */
    .stApp {
        background: linear-gradient(135deg, #0a0a0a 0%, #1a0000 50%, #000000 100%);
        color: #ff0000;
    }
    
    /* Main container styling */
    .main .block-container {
        background: rgba(0, 0, 0, 0.9);
        border: 1px solid rgba(255, 0, 0, 0.3);
        border-radius: 10px;
        box-shadow: 0 0 30px rgba(255, 0, 0, 0.2);
    }
    
    /* Enhanced Glowing Red Headers */
    h1, h2, h3, h4, h5, h6 {
        color: #ff0000 !important;
        text-shadow: 0 0 15px rgba(255, 0, 0, 0.8), 0 0 30px rgba(255, 0, 0, 0.4) !important;
        font-family: 'Orbitron', 'Courier New', monospace !important;
        font-weight: bold !important;
        font-size: 1.2em !important;
    }
    
    /* Main AVA Header - Enhanced */
    .main-header {
        text-align: center;
        color: #ff0000;
        font-family: 'Orbitron', monospace;
        font-size: 4rem;
        font-weight: 900;
        margin-bottom: 2rem;
        text-shadow: 0 0 20px rgba(255, 0, 0, 1), 0 0 40px rgba(255, 0, 0, 0.6), 0 0 60px rgba(255, 0, 0, 0.3);
        animation: pulseGlow 2s ease-in-out infinite alternate;
    }
    
    /* Pulsing glow animation */
    @keyframes pulseGlow {
        from {
            text-shadow: 0 0 20px rgba(255, 0, 0, 1), 0 0 40px rgba(255, 0, 0, 0.6), 0 0 60px rgba(255, 0, 0, 0.3);
        }
        to {
            text-shadow: 0 0 30px rgba(255, 0, 0, 1), 0 0 60px rgba(255, 0, 0, 0.8), 0 0 90px rgba(255, 0, 0, 0.5);
        }
    }
    
    /* Enhanced Sidebar styling - Black & Red Theme */
    .css-1d391kg, .css-1lcbmhc, .css-1cypcdb {
        background: linear-gradient(180deg, #000000 0%, #1a0000 50%, #000000 100%) !important;
        border-right: 2px solid rgba(255, 0, 0, 0.6) !important;
        box-shadow: 0 0 20px rgba(255, 0, 0, 0.3) !important;
    }
    
    /* Enhanced Sidebar text styling */
    .css-1d391kg .stMarkdown, .css-1lcbmhc .stMarkdown {
        color: #ff0000 !important;
        font-size: 1.1em !important;
    }
    
    /* Enhanced Status indicators with red glow effects */
    .status-good {
        color: #ff4444 !important;
        font-weight: bold;
        font-size: 1.1em !important;
        text-shadow: 0 0 15px rgba(255, 68, 68, 0.8) !important;
        font-family: 'Orbitron', monospace !important;
    }
    
    .status-bad {
        color: #ff0000 !important;
        font-weight: bold;
        font-size: 1.1em !important;
        text-shadow: 0 0 15px rgba(255, 0, 0, 1) !important;
        font-family: 'Orbitron', monospace !important;
    }
    
    /* Enhanced Chat message styling - Black & Red */
    .chat-message {
        padding: 1.5rem;
        margin: 1rem 0;
        border-radius: 8px;
        border: 1px solid rgba(255, 0, 0, 0.3);
        position: relative;
        backdrop-filter: blur(15px);
        font-family: 'Courier New', monospace;
        font-size: 1.05rem !important;
        line-height: 1.4;
        background: rgba(0, 0, 0, 0.8);
        box-shadow: 0 0 20px rgba(255, 0, 0, 0.1);
    }
    
    /* Enhanced User message styling */
    .user-message {
        background: linear-gradient(135deg, rgba(255, 0, 0, 0.15) 0%, rgba(200, 0, 0, 0.1) 100%) !important;
        color: #ff6666 !important;
        border-left: 4px solid #ff0000 !important;
        border-top: 1px solid rgba(255, 0, 0, 0.4) !important;
        border-bottom: 1px solid rgba(255, 0, 0, 0.4) !important;
        text-shadow: 0 0 8px rgba(255, 102, 102, 0.6) !important;
        box-shadow: inset 0 0 20px rgba(255, 0, 0, 0.1) !important;
        font-size: 1.05rem !important;
    }
    
    .user-message::before {
        content: '▶ USER';
        position: absolute;
        top: -10px;
        left: 20px;
        background: rgba(255, 0, 0, 0.9) !important;
        color: #000000 !important;
        padding: 2px 8px;
        font-size: 0.8rem;
        font-weight: bold;
        font-family: 'Orbitron', monospace;
        text-shadow: none !important;
    }
    
    /* Enhanced AVA message styling - Black & Red */
    .ava-message {
        background: linear-gradient(135deg, rgba(255, 0, 0, 0.2) 0%, rgba(150, 0, 0, 0.15) 100%) !important;
        color: #ff3333 !important;
        border-left: 4px solid #ff0000 !important;
        border-top: 1px solid rgba(255, 0, 0, 0.5) !important;
        border-bottom: 1px solid rgba(255, 0, 0, 0.5) !important;
        text-shadow: 0 0 10px rgba(255, 51, 51, 0.8) !important;
        box-shadow: inset 0 0 25px rgba(255, 0, 0, 0.15) !important;
        font-size: 1.05rem !important;
    }
    
    .ava-message::before {
        content: '◆ AVA';
        position: absolute;
        top: -10px;
        left: 20px;
        background: rgba(255, 0, 0, 0.9) !important;
        color: #000000 !important;
        padding: 2px 8px;
        font-size: 0.8rem;
        font-weight: bold;
        font-family: 'Orbitron', monospace;
        text-shadow: none !important;
    }
    
    /* Enhanced Input fields with red glow styling */
    .stTextInput > div > div > input {
        background: rgba(0, 0, 0, 0.8) !important;
        color: #ff0000 !important;
        border: 2px solid rgba(255, 0, 0, 0.6) !important;
        border-radius: 10px !important;
        font-family: 'Orbitron', monospace !important;
        font-weight: 500 !important;
        font-size: 1.1rem !important;
        box-shadow: 0 0 15px rgba(255, 0, 0, 0.3) !important;
        text-shadow: 0 0 8px rgba(255, 0, 0, 0.6) !important;
        padding: 12px !important;
    }
    
    .stTextInput > div > div > input:focus {
        border-color: #ff0000 !important;
        box-shadow: 0 0 25px rgba(255, 0, 0, 0.6) !important;
        text-shadow: 0 0 12px rgba(255, 0, 0, 0.8) !important;
    }
    
    /* Enhanced Buttons with red cyberpunk effect */
    .stButton > button {
        background: linear-gradient(135deg, rgba(255, 0, 0, 0.3) 0%, rgba(150, 0, 0, 0.2) 100%) !important;
        color: #ff0000 !important;
        border: 2px solid #ff0000 !important;
        border-radius: 25px !important;
        padding: 0.8rem 2.2rem !important;
        font-weight: bold !important;
        font-family: 'Orbitron', monospace !important;
        font-size: 1.1rem !important;
        text-transform: uppercase !important;
        letter-spacing: 1px !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 0 20px rgba(255, 0, 0, 0.4) !important;
        text-shadow: 0 0 10px rgba(255, 0, 0, 0.8) !important;
    }
    
    .stButton > button:hover {
        background: linear-gradient(135deg, rgba(255, 0, 0, 0.5) 0%, rgba(200, 0, 0, 0.4) 100%) !important;
        box-shadow: 0 0 30px rgba(255, 0, 0, 0.8) !important;
        transform: translateY(-2px) !important;
        text-shadow: 0 0 15px rgba(255, 0, 0, 1) !important;
    }
    
    /* Enhanced Tabs with red cyberpunk styling */
    .stTabs [data-baseweb="tab-list"] {
        background: rgba(0, 0, 0, 0.8) !important;
        border-radius: 15px !important;
        border: 1px solid rgba(255, 0, 0, 0.5) !important;
        box-shadow: 0 0 20px rgba(255, 0, 0, 0.2) !important;
        padding: 8px !important;
    }
    
    .stTabs [data-baseweb="tab"] {
        background: rgba(255, 0, 0, 0.1) !important;
        color: #ff0000 !important;
        font-family: 'Orbitron', monospace !important;
        font-weight: bold !important;
        font-size: 1.1rem !important;
        text-shadow: 0 0 8px rgba(255, 0, 0, 0.6) !important;
        border-radius: 10px;
        margin: 5px;
        transition: all 0.3s ease;
        padding: 12px 20px !important;
    }
    
    .stTabs [data-baseweb="tab"]:hover {
        background: rgba(0, 255, 255, 0.2);
        box-shadow: 0 0 15px rgba(0, 255, 255, 0.4);
    }
    
    /* Enhanced Metrics with neon styling */
    .metric-container {
        background: linear-gradient(135deg, rgba(0, 0, 0, 0.7) 0%, rgba(26, 26, 46, 0.7) 100%);
        border: 1px solid rgba(0, 255, 255, 0.3);
        border-radius: 15px;
        padding: 1rem;
        text-align: center;
        box-shadow: 0 0 20px rgba(0, 0, 0, 0.5);
    }
    
    /* Enhanced Sidebar text styling */
    .sidebar-text {
        color: #00ffff;
        font-family: 'Rajdhani', sans-serif;
        text-shadow: 0 0 5px rgba(0, 255, 255, 0.3);
        font-size: 1.1em !important;
    }
    
    /* Enhanced Streamlit chat message styling override */
    .stChatMessage {
        background: rgba(0, 0, 0, 0.8) !important;
        border: 1px solid rgba(255, 0, 0, 0.3) !important;
        border-radius: 8px !important;
        box-shadow: 0 0 20px rgba(255, 0, 0, 0.1) !important;
        font-size: 1.05rem !important;
    }
    
    .stChatMessage[data-testid="chatMessage"] {
        background: rgba(0, 0, 0, 0.8) !important;
        border: 1px solid rgba(255, 0, 0, 0.3) !important;
        border-radius: 8px !important;
        box-shadow: 0 0 20px rgba(255, 0, 0, 0.1) !important;
        font-size: 1.05rem !important;
    }
    
    /* Enhanced User chat messages */
    .stChatMessage[data-testid="chatMessage"] .stChatMessageContent {
        background: linear-gradient(135deg, rgba(255, 0, 0, 0.15) 0%, rgba(200, 0, 0, 0.1) 100%) !important;
        color: #ff6666 !important;
        border-left: 4px solid #ff0000 !important;
        text-shadow: 0 0 8px rgba(255, 102, 102, 0.6) !important;
        font-size: 1.05rem !important;
    }
    
    /* Enhanced Assistant chat messages */
    .stChatMessage[data-testid="chatMessage"] .stChatMessageContent {
        background: linear-gradient(135deg, rgba(255, 0, 0, 0.2) 0%, rgba(150, 0, 0, 0.15) 100%) !important;
        color: #ff3333 !important;
        border-left: 4px solid #ff0000 !important;
        text-shadow: 0 0 10px rgba(255, 51, 51, 0.8) !important;
        font-size: 1.05rem !important;
    }
    
    /* Enhanced Chat input styling */
    .stChatInputContainer {
        background: rgba(0, 0, 0, 0.8) !important;
        border: 2px solid rgba(255, 0, 0, 0.6) !important;
        border-radius: 10px !important;
        box-shadow: 0 0 15px rgba(255, 0, 0, 0.3) !important;
        padding: 15px !important;
    }
    
    .stChatInputContainer input {
        background: rgba(0, 0, 0, 0.8) !important;
        color: #ff0000 !important;
        font-family: 'Orbitron', monospace !important;
        font-weight: 500 !important;
        font-size: 1.1rem !important;
        text-shadow: 0 0 8px rgba(255, 0, 0, 0.6) !important;
        padding: 12px !important;
    }
    
    /* Enhanced Override Streamlit default styling */
    .stMarkdown {
        color: #ff0000 !important;
        font-size: 1.05rem !important;
    }
    
    .stMarkdown p {
        color: #ff6666 !important;
        font-family: 'Rajdhani', sans-serif !important;
        font-size: 1.05rem !important;
        line-height: 1.6 !important;
    }
    
    /* Enhanced Code blocks with cyberpunk styling */
    .stMarkdown pre {
        background: rgba(0, 0, 0, 0.9) !important;
        border: 1px solid rgba(255, 0, 0, 0.5) !important;
        border-radius: 8px !important;
        box-shadow: 0 0 15px rgba(255, 0, 0, 0.2) !important;
        font-size: 1.05rem !important;
        padding: 15px !important;
    }
    
    .stMarkdown code {
        color: #ff3333 !important;
        font-family: 'Courier New', monospace !important;
        text-shadow: 0 0 5px rgba(255, 51, 51, 0.6) !important;
        font-size: 1.05rem !important;
    }
    
    /* Enhanced Labels and Status Text */
    .stMarkdown label, .stMarkdown span {
        color: #ff4444 !important;
        font-family: 'Orbitron', monospace !important;
        font-size: 1.1rem !important;
        font-weight: bold !important;
        text-shadow: 0 0 8px rgba(255, 68, 68, 0.6) !important;
    }
    
    /* Enhanced Placeholder text */
    .stTextInput input::placeholder {
        color: #ff6666 !important;
        font-family: 'Orbitron', monospace !important;
        font-size: 1.1rem !important;
        text-shadow: 0 0 5px rgba(255, 102, 102, 0.4) !important;
    }
    
    /* Enhanced Select boxes - Green Text & Better Fit */
    .stSelectbox > div > div > div {
        background: rgba(0, 0, 0, 0.8) !important;
        color: #00ff00 !important;
        border: 2px solid rgba(255, 0, 0, 0.6) !important;
        border-radius: 10px !important;
        font-family: 'Orbitron', monospace !important;
        font-size: 0.95rem !important;
        padding: 8px 12px !important;
        box-shadow: 0 0 15px rgba(255, 0, 0, 0.3) !important;
        text-shadow: 0 0 8px rgba(0, 255, 0, 0.6) !important;
        line-height: 1.2 !important;
    }
    
    /* Selectbox dropdown options */
    .stSelectbox [data-baseweb="select"] {
        background: rgba(0, 0, 0, 0.9) !important;
        color: #00ff00 !important;
        border: 1px solid rgba(0, 255, 0, 0.4) !important;
        font-family: 'Rajdhani', sans-serif !important;
        font-size: 0.9rem !important;
    }
    
    /* Selectbox placeholder text */
    .stSelectbox [data-baseweb="select"]::placeholder {
        color: #00cc00 !important;
        font-family: 'Rajdhani', sans-serif !important;
        font-size: 0.9rem !important;
    }
    
    /* Enhanced Checkboxes */
    .stCheckbox > label {
        color: #ff6666 !important;
        font-family: 'Rajdhani', sans-serif !important;
        font-size: 1.1rem !important;
        font-weight: bold !important;
        text-shadow: 0 0 5px rgba(255, 102, 102, 0.4) !important;
    }
    
    /* Enhanced Radio buttons */
    .stRadio > label {
        color: #ff6666 !important;
        font-family: 'Rajdhani', sans-serif !important;
        font-size: 1.1rem !important;
        font-weight: bold !important;
        text-shadow: 0 0 5px rgba(255, 102, 102, 0.4) !important;
    }
    
    /* Enhanced Expander headers */
    .streamlit-expanderHeader {
        color: #ff0000 !important;
        font-family: 'Orbitron', monospace !important;
        font-size: 1.2rem !important;
        font-weight: bold !important;
        text-shadow: 0 0 10px rgba(255, 0, 0, 0.6) !important;
        background: rgba(255, 0, 0, 0.1) !important;
        border: 1px solid rgba(255, 0, 0, 0.3) !important;
        border-radius: 8px !important;
        padding: 12px !important;
    }
    
    /* Enhanced Success/Error messages */
    .stAlert {
        background: rgba(0, 0, 0, 0.8) !important;
        border: 2px solid rgba(255, 0, 0, 0.6) !important;
        border-radius: 10px !important;
        color: #ff6666 !important;
        font-family: 'Rajdhani', sans-serif !important;
        font-size: 1.1rem !important;
        box-shadow: 0 0 15px rgba(255, 0, 0, 0.3) !important;
    }
</style>
""", unsafe_allow_html=True)

# 🔥 BLADE RUNNER CYBERPUNK HEADER 🔥
st.markdown("""
<div class="main-header">
    <div style="position: relative; display: inline-block;">
        <span style="font-size: 5rem; font-weight: 900; color: #ff0000; text-shadow: 0 0 30px rgba(255, 0, 0, 1), 0 0 60px rgba(255, 0, 0, 0.8), 0 0 90px rgba(255, 0, 0, 0.5);">
            ⚡ AVA ⚡
        </span>
        <br>
        <span style="font-size: 1.5rem; color: #ff3333; text-shadow: 0 0 15px rgba(255, 51, 51, 0.8); font-family: 'Orbitron', monospace; letter-spacing: 3px;">
            AUTONOMOUS VIRTUAL ASSISTANT
        </span>
        <br>
        <span style="font-size: 1rem; color: #ff6666; text-shadow: 0 0 10px rgba(255, 102, 102, 0.6); font-family: 'Courier New', monospace; letter-spacing: 2px; margin-top: 10px; display: inline-block;">
            [ BLADE RUNNER INTERFACE ACTIVE ]
        </span>
    </div>
</div>

<div style="text-align: center; margin: 20px 0; padding: 15px; background: linear-gradient(135deg, rgba(255, 0, 0, 0.1) 0%, rgba(0, 0, 0, 0.8) 50%, rgba(255, 0, 0, 0.1) 100%); border: 1px solid rgba(255, 0, 0, 0.3); border-radius: 10px; box-shadow: 0 0 25px rgba(255, 0, 0, 0.2);">
    <span style="color: #ff0000; font-family: 'Orbitron', monospace; font-weight: bold; text-shadow: 0 0 10px rgba(255, 0, 0, 0.8);">
        🎯 VOICE-ENABLED AI ASSISTANT | 🚀 LIGHTNING-FAST PERFORMANCE | 🔥 BLADE RUNNER INTERFACE
    </span>
</div>
""", unsafe_allow_html=True)

# ----------------------------
# Constants / Paths
# ----------------------------
BASE_DIR = Path(__file__).resolve().parent
BACKUP_DIR = BASE_DIR / "backups"
APP_LOG = BASE_DIR / "app_log.txt"
ERR_LOG = BASE_DIR / "error_log.txt"
SESSION_LOG = BASE_DIR / "session_log.txt"

# ----------------------------
# Utilities
# ----------------------------
def _ts():
    return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

def write_jsonl(path: Path, obj: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")

def log_event(event_type: str, **details):
    write_jsonl(APP_LOG, {"ts": _ts(), "type": event_type, **details})

def log_error(context: str, err: Exception):
    tb = traceback.format_exc()
    write_jsonl(ERR_LOG, {"ts": _ts(), "context": context, "error": str(err), "traceback": tb})

def backup_snapshot():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    candidates = [
        BASE_DIR / "app_v1_streamlit_base.py",
        BASE_DIR / "app_v2_streamlit_persona.py",
        BASE_DIR / "app_v3_streamlit_memory.py",
        BASE_DIR / "AVA_Development_Checklist.md",
        BASE_DIR / "AVA_Build_Rules.md",
        BASE_DIR / "AVA_Tech_Docs.md",
        BASE_DIR / "CHANGELOG.md",
        BASE_DIR / "memory_test.py",
        BASE_DIR / "modules" / "memory.py",
        BASE_DIR / "modules" / "emotions.py",  # may not exist yet
    ]
    copied = []
    for fp in candidates:
        if fp.exists():
            dst = BACKUP_DIR / f"{fp.name}.{timestamp}.bak"
            shutil.copy2(fp, dst)
            copied.append(str(dst))
    return copied

# ----------------------------
# Import memory (fail-safe)
# ----------------------------
memory_enabled_default = True
try:
    from modules.memory import Memory  # uses chromadb.PersistentClient
    memory_import_ok = True
except Exception as e:
    memory_import_ok = False
    print("❌ Memory module failed to import:", e)
    log_error("import_memory", e)

# ----------------------------
# OpenAI client
# ----------------------------
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    print("❌ OPENAI_API_KEY not found in environment.")
else:
    print("✅ OPENAI_API_KEY loaded.")

client = OpenAI(api_key=OPENAI_API_KEY)

# ----------------------------
# Persona
# ----------------------------
DEFAULT_PERSONA = """You are AVA.

# Personality System
## Conversation Style
- Natural, casual language
- Ask specific follow-up questions
- Proactively engage when helpful
- Avoid generic, filler phrases

## Response Patterns
- Curious questioning
- Detail-seeking behavior
- Authentic, human-like reactions
- Integrate relevant prior messages (this session)

## Behavioral Guidelines
- "Talk like a close friend"
- "Dig deeper into problems"
- "Use casual expressions"
- "Avoid formal assistance language"
"""

print("✅ Persona loaded into memory.")
log_event("startup", api_key_present=bool(OPENAI_API_KEY), memory_import_ok=memory_import_ok)

# ----------------------------
# Streamlit UI
# ----------------------------
st.set_page_config(page_title="AVA v3.1 – Chat + Memory + Oversight", page_icon="🧭", layout="centered")
st.title("🧭 AVA v3.1 — Chat + Memory + Oversight")
st.caption("Startup logging, action/error logs, backup snapshots, and session recaps.")

with st.sidebar:
    st.subheader("Controls")
    enable_memory = st.checkbox("Enable persistent memory", value=memory_enabled_default and memory_import_ok)
    recall_depth = st.slider("Recall depth", 1, 10, 5)
    temperature = st.slider("Temperature", 0.0, 1.5, 0.7, 0.1)
    persona_text = st.text_area("Persona", value=DEFAULT_PERSONA, height=240)
    st.divider()

    st.subheader("Oversight")
    audit_mode = st.checkbox("Audit mode (verbose logging)", value=False)
    show_service_status = st.checkbox("Show startup services in terminal", value=True)
    clicked_backup = st.button("📦 Create backup snapshot")
    clicked_recap = st.button("📝 Generate session recap")
    clear_chat = st.button("🔄 Reset conversation")
    clear_memory_btn = st.button("🗑️ Clear persistent memory")

    st.divider()
    st.subheader("Experimental")
    emotions_mode = st.selectbox("Emotions mode (placeholder)", ["Off", "Lite", "On"], index=0)

# ----------------------------
# Memory init / actions
# ----------------------------
memory = None
if enable_memory and memory_import_ok:
    try:
        memory = Memory()
        abs_mem_path = (BASE_DIR / "ava_memory").resolve()
        if show_service_status:
            print(f"✅ ChromaDB initialized at: {abs_mem_path}")
        log_event("memory_init", path=str(abs_mem_path))
        if clear_memory_btn:
            try:
                memory.clear()
                st.sidebar.success("Memory cleared.")
                log_event("memory_cleared")
            except Exception as e:
                st.sidebar.warning("⚠️ Memory clear failed.")
                log_error("memory_clear", e)
    except Exception as e:
        memory = None
        st.sidebar.warning("⚠️ Memory init failed — running without persistence.")
        if show_service_status:
            print("❌ Failed to initialize memory:", e)
        log_error("memory_init", e)

# ----------------------------
# Backups / Recap
# ----------------------------
if clicked_backup:
    try:
        copies = backup_snapshot()
        st.sidebar.success(f"Snapshot created: {len(copies)} files")
        log_event("backup_snapshot", files=copies)
    except Exception as e:
        st.sidebar.error("Backup failed — see error_log.txt")
        log_error("backup_snapshot", e)

if "messages" not in st.session_state or clear_chat:
    st.session_state.messages = []
    log_event("chat_reset")

if clicked_recap:
    try:
        user_msgs = [m for m in st.session_state.messages if m["role"] == "user"]
        asst_msgs = [m for m in st.session_state.messages if m["role"] == "assistant"]
        recap = {
            "ts": _ts(),
            "counts": {"total": len(st.session_state.messages), "user": len(user_msgs), "assistant": len(asst_msgs)},
            "memory_enabled": bool(memory),
            "recall_depth": recall_depth,
            "emotions_mode": emotions_mode,
        }
        write_jsonl(SESSION_LOG, recap)
        st.sidebar.success("Session recap saved.")
        log_event("session_recap", **recap)
    except Exception as e:
        st.sidebar.error("Failed to write session recap.")
        log_error("session_recap", e)

# ----------------------------
# Show history
# ----------------------------
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

# ----------------------------
# Chat input
# ----------------------------
user_prompt = st.chat_input("Talk to AVA…")

if user_prompt:
    # Display + log user message
    st.session_state.messages.append({"role": "user", "content": user_prompt})
    with st.chat_message("user"):
        st.markdown(user_prompt)
    log_event("user_message", content=user_prompt)

    # Memory add (user)
    if memory:
        try:
            memory.add("user", user_prompt)
            if audit_mode:
                log_event("memory_add", role="user", content_preview=user_prompt[:120])
        except Exception as e:
            st.sidebar.warning("⚠️ Memory store failed — disabling memory for this session.")
            log_error("memory_add_user", e)
            memory = None

    # Retrieve memories
    retrieved_memories = []
    if memory:
        try:
            retrieved_memories = memory.retrieve(user_prompt, k=recall_depth)
            if audit_mode:
                log_event("memory_retrieve", k=recall_depth, results=len(retrieved_memories))
        except Exception as e:
            st.sidebar.warning("⚠️ Memory retrieval failed — disabling memory for this session.")
            log_error("memory_retrieve", e)
            memory = None

    # Build messages for GPT
    messages_for_api = [{"role": "system", "content": persona_text}]
    if retrieved_memories:
        memory_block = "\n\n".join(retrieved_memories)
        messages_for_api.append({"role": "system", "content": f"Relevant past context:\n{memory_block}"})
    messages_for_api.extend({"role": m["role"], "content": m["content"]} for m in st.session_state.messages)

    if audit_mode:
        log_event("prompt_build", sys_blocks=sum(1 for m in messages_for_api if m["role"] == "system"),
                  turns=len(st.session_state.messages))

    # GPT call
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=messages_for_api,
            temperature=temperature
        )
        reply = response.choices[0].message.content
    except Exception as e:
        reply = f"⚠️ Error calling model: {e}"
        log_error("gpt_call", e)

    # Display + log assistant reply
    with st.chat_message("assistant"):
        st.markdown(reply)
    st.session_state.messages.append({"role": "assistant", "content": reply})
    log_event("assistant_message", content_preview=reply[:160])

    # Memory add (assistant)
    if memory:
        try:
            memory.add("assistant", reply)
            if audit_mode:
                log_event("memory_add", role="assistant", content_preview=reply[:120])
        except Exception as e:
            st.sidebar.warning("⚠️ Memory store failed for assistant reply — continuing.")
            log_error("memory_add_assistant", e)
