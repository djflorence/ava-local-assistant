import os, sys, time, logging, importlib, base64
from pathlib import Path
from typing import Any, Dict, Optional, List, Tuple
import streamlit as st
from openai import OpenAI

# ---------------- Port Configuration ----------------
# Clone runs on port 8503 (original runs on 8501)
os.environ['STREAMLIT_SERVER_PORT'] = '8503'
os.environ['STREAMLIT_SERVER_ADDRESS'] = 'localhost'

# ---------------- Logging ----------------
LOG_DIR = Path("ava_logs"); LOG_DIR.mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(LOG_DIR / "run.log", encoding="utf-8")],
)
log = logging.getLogger("ava")

def report_env():
    try:
        import streamlit as _st, openai as _openai
        log.info(f"Python: {sys.version}")
        log.info(f"Interpreter: {sys.executable}")
        log.info(f"streamlit={_st.__version__}, openai={_openai.__version__}")
        log.info(f"OPENAI_API_KEY present: {bool(os.getenv('OPENAI_API_KEY'))}")
    except Exception as e:
        log.error("Env report failed: %s", e)
report_env()

# ---------------- OpenAI ----------------
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

# ---------------- Persona ----------------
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
- Integrate conversational memory (reference relevant prior user messages and retrieved memories)

## Behavioral Guidelines
- "Talk like a close friend"
- "Dig deeper into problems"
- "Use casual expressions"
- "Avoid formal assistance language"
"""

# ---------------- Streamlit Page ----------------
st.set_page_config(page_title="AVA v3.7 — Chat + Skills (CLONE)", page_icon="🧩", layout="wide", initial_sidebar_state="collapsed")

# 🌟 QUANTUM NEURAL INTERFACE 🌟
st.markdown("""
<style>
    /* Import premium fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@300;400;500;600;700&family=Space+Grotesk:wght@300;400;500;600;700&display=swap');
    
    /* ===== QUANTUM NEURAL INTERFACE DESIGN ===== */
    
    /* Cosmic background with subtle animation */
    .stApp {
        background: 
            radial-gradient(circle at 20% 80%, rgba(120, 119, 198, 0.3) 0%, transparent 50%),
            radial-gradient(circle at 80% 20%, rgba(255, 119, 198, 0.15) 0%, transparent 50%),
            radial-gradient(circle at 40% 40%, rgba(120, 219, 255, 0.1) 0%, transparent 50%),
            linear-gradient(135deg, #0f0f23 0%, #1a1a2e 50%, #16213e 100%);
        color: #e2e8f0;
        font-family: 'Inter', sans-serif;
        min-height: 100vh;
        animation: subtleGlow 8s ease-in-out infinite alternate;
    }
    
    @keyframes subtleGlow {
        0% { filter: brightness(1) saturate(1); }
        100% { filter: brightness(1.05) saturate(1.1); }
    }
    
    /* Glass morphism container */
    .main .block-container {
        background: rgba(255, 255, 255, 0.02);
        backdrop-filter: blur(20px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 24px;
        box-shadow: 
            0 8px 32px rgba(0, 0, 0, 0.3),
            inset 0 1px 0 rgba(255, 255, 255, 0.1);
        padding: 2rem;
        margin: 1rem;
    }
    
    /* Premium headers with gradient text */
    h1, h2, h3, h4, h5, h6 {
        background: linear-gradient(135deg, #60a5fa 0%, #a78bfa 50%, #f472b6 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-family: 'Space Grotesk', sans-serif !important;
        font-weight: 700 !important;
        letter-spacing: -0.025em;
        margin-bottom: 1.5rem;
    }
    
    /* Neural network header animation */
    .neural-header {
        text-align: center;
        font-family: 'Space Grotesk', sans-serif;
        font-size: 3.5rem;
        font-weight: 800;
        background: linear-gradient(135deg, #60a5fa 0%, #a78bfa 30%, #f472b6 60%, #fbbf24 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin-bottom: 2rem;
        position: relative;
        animation: textShimmer 3s ease-in-out infinite alternate;
    }
    
    @keyframes textShimmer {
        0% { filter: brightness(1) saturate(1); }
        100% { filter: brightness(1.2) saturate(1.3); }
    }
    
    .neural-header::before {
        content: '';
        position: absolute;
        top: -10px;
        left: -10px;
        right: -10px;
        bottom: -10px;
        background: linear-gradient(45deg, transparent, rgba(96, 165, 250, 0.1), transparent);
        border-radius: 16px;
        z-index: -1;
        animation: borderGlow 2s linear infinite;
    }
    
    @keyframes borderGlow {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    
    /* Status cards with hover effects */
    .status-card {
        background: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 16px;
        padding: 1.5rem;
        margin: 0.75rem;
        transition: all 0.3s ease;
        position: relative;
        overflow: hidden;
    }
    
    .status-card::before {
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.1), transparent);
        transition: left 0.5s;
    }
    
    .status-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 20px 40px rgba(0, 0, 0, 0.3);
        border-color: rgba(96, 165, 250, 0.3);
    }
    
    .status-card:hover::before {
        left: 100%;
    }
    
    /* Premium buttons */
    .stButton > button {
        background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%);
        border: none;
        border-radius: 12px;
        color: white;
        font-family: 'Inter', sans-serif;
        font-weight: 600;
        padding: 0.75rem 2rem;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(59, 130, 246, 0.3);
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(59, 130, 246, 0.4);
        filter: brightness(1.1);
    }
    
    /* Chat interface styling */
    .stChatMessage {
        background: rgba(255, 255, 255, 0.03);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        margin: 1rem 0;
        padding: 1.5rem;
    }
    
    /* Input fields */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea {
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 12px;
        color: #e2e8f0;
        font-family: 'Inter', sans-serif;
        backdrop-filter: blur(10px);
    }
    
    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: rgba(96, 165, 250, 0.5);
        box-shadow: 0 0 0 2px rgba(96, 165, 250, 0.2);
    }
    
    /* Selectbox styling */
    .stSelectbox > div > div {
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 12px;
        backdrop-filter: blur(10px);
    }
    
    .stSelectbox > div > div > div {
        color: #10b981;
        font-weight: 500;
    }
    
    /* Tabs styling */
    .stTabs [data-baseweb="tab-list"] {
        background: rgba(255, 255, 255, 0.05);
        border-radius: 16px;
        padding: 0.5rem;
        backdrop-filter: blur(10px);
    }
    
    .stTabs [data-baseweb="tab"] {
        background: transparent;
        border-radius: 12px;
        color: #94a3b8;
        font-family: 'Inter', sans-serif;
        font-weight: 500;
        padding: 0.75rem 1.5rem;
        transition: all 0.3s ease;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%);
        color: white;
        box-shadow: 0 4px 15px rgba(59, 130, 246, 0.3);
    }
    
    /* Floating elements */
    .floating-orb {
        position: fixed;
        width: 8px;
        height: 8px;
        background: radial-gradient(circle, rgba(96, 165, 250, 0.8), transparent);
        border-radius: 50%;
        pointer-events: none;
        z-index: 1;
        animation: float 6s ease-in-out infinite;
    }
    
    @keyframes float {
        0%, 100% { transform: translateY(0px) rotate(0deg); opacity: 0.7; }
        50% { transform: translateY(-20px) rotate(180deg); opacity: 1; }
    }
    
    /* Code blocks */
    code {
        background: rgba(255, 255, 255, 0.1);
        border-radius: 6px;
        font-family: 'JetBrains Mono', monospace;
        padding: 0.25rem 0.5rem;
    }
    
    /* Scrollbar styling */
    ::-webkit-scrollbar {
        width: 8px;
    }
    
    ::-webkit-scrollbar-track {
        background: rgba(255, 255, 255, 0.05);
        border-radius: 4px;
    }
    
    ::-webkit-scrollbar-thumb {
        background: linear-gradient(135deg, #3b82f6, #8b5cf6);
        border-radius: 4px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        filter: brightness(1.2);
    }
    
    /* Subtle floating orbs for ambiance */
    .floating-orb-1 { top: 10%; left: 15%; animation-delay: 0s; }
    .floating-orb-2 { top: 30%; right: 20%; animation-delay: 2s; }
    .floating-orb-3 { bottom: 25%; left: 25%; animation-delay: 4s; }
    .floating-orb-4 { top: 60%; right: 15%; animation-delay: 1s; }
    .floating-orb-5 { bottom: 15%; right: 30%; animation-delay: 3s; }
</style>

<!-- Floating ambient orbs -->
<div class="floating-orb floating-orb-1"></div>
<div class="floating-orb floating-orb-2"></div>
<div class="floating-orb floating-orb-3"></div>
<div class="floating-orb floating-orb-4"></div>
<div class="floating-orb floating-orb-5"></div>

<!-- Main neural interface header -->
<div class="neural-header">
    🧠 AVA QUANTUM NEURAL INTERFACE 🚀
</div>
""", unsafe_allow_html=True)

# Create custom status dashboard
st.markdown("""
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin: 2rem 0;">
    
    @keyframes slideInRight {
        from {
            transform: translateX(100px);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    /* Count-up animation for numbers */
    @keyframes countUp {
        from {
            transform: scale(0.5);
            opacity: 0;
        }
        to {
            transform: scale(1);
            opacity: 1;
        }
    }
    
    /* Fill bar animation for performance charts */
    @keyframes fillBar {
        from {
            width: 0%;
        }
        to {
            width: var(--target-width, 100%);
        }
    }
    
    /* Floating animation for special elements */
    @keyframes float {
        0%, 100% {
            transform: translateY(0px);
        }
        50% {
            transform: translateY(-10px);
        }
    }
    
    /* ===== STREAMLIT OVERRIDE - FORCE PARTICLES ===== */
    .stApp > div, .stApp .main, .stApp .block-container {
        overflow: visible !important;
    }
    
    /* Ensure particles container is always visible */
    #particle-container {
        position: fixed !important;
        top: 0 !important;
        left: 0 !important;
        width: 100vw !important;
        height: 100vh !important;
        pointer-events: none !important;
        z-index: 999999 !important;
        overflow: visible !important;
        display: block !important;
    }
    
    /* ===== ANIMATED BACKGROUND PARTICLES ===== */
    /* Matrix-style falling code animation - ENHANCED */
    @keyframes matrixFall {
        0% {
            transform: translateY(-100vh) rotate(0deg);
            opacity: 0;
        }
        5% {
            opacity: 1;
        }
        95% {
            opacity: 1;
        }
        100% {
            transform: translateY(100vh) rotate(360deg);
            opacity: 0;
        }
    }
    
    /* Floating data stream animation - ENHANCED */
    @keyframes dataStream {
        0% {
            transform: translateX(-100vw) translateY(0);
            opacity: 0;
        }
        10% {
            opacity: 1;
        }
        90% {
            opacity: 1;
        }
        100% {
            transform: translateX(100vw) translateY(-50px);
            opacity: 0;
        }
    }
    
    /* Pulsing orb animation - ENHANCED */
    @keyframes pulseOrb {
        0%, 100% {
            transform: scale(1);
            opacity: 0.8;
        }
        50% {
            transform: scale(1.5);
            opacity: 1;
        }
    }
    
    /* Circuit pattern animation - ENHANCED */
    @keyframes circuitPulse {
        0%, 100% {
            opacity: 0.6;
            transform: scale(1);
        }
        50% {
            opacity: 1;
            transform: scale(1.2);
        }
    }
    
    /* Background particle elements - FORCE VISIBLE */
    .bg-particle {
        position: fixed !important;
        pointer-events: none !important;
        z-index: 999999 !important;
        font-family: 'Courier New', monospace !important;
        font-size: 24px !important;
        font-weight: bold !important;
        color: rgba(0, 255, 0, 1) !important;
        text-shadow: 0 0 15px rgba(0, 255, 0, 1), 0 0 30px rgba(0, 255, 0, 1), 0 0 45px rgba(0, 255, 0, 0.8) !important;
        display: block !important;
        visibility: visible !important;
        opacity: 1 !important;
    }
    
    .matrix-code {
        animation: matrixFall 3s linear infinite;
        animation-delay: calc(var(--delay) * 0.3s);
        font-size: 28px;
        font-weight: bold;
        color: rgba(0, 255, 0, 1) !important;
        text-shadow: 0 0 20px rgba(0, 255, 0, 1), 0 0 40px rgba(0, 255, 0, 1) !important;
    }
    
    .data-stream {
        animation: dataStream 6s linear infinite;
        animation-delay: calc(var(--delay) * 1s);
        color: rgba(255, 0, 0, 0.9);
        text-shadow: 0 0 15px rgba(255, 0, 0, 1), 0 0 30px rgba(255, 0, 0, 0.8);
        font-size: 16px;
        font-weight: bold;
    }
    
    .pulse-orb {
        width: 20px;
        height: 20px;
        background: radial-gradient(circle, rgba(0, 255, 0, 1), rgba(0, 255, 0, 0.8));
        border-radius: 50%;
        animation: pulseOrb 1.5s ease-in-out infinite;
        animation-delay: calc(var(--delay) * 0.2s);
        box-shadow: 0 0 30px rgba(0, 255, 0, 1), 0 0 60px rgba(0, 255, 0, 0.6);
        z-index: 9999 !important;
    }
    
    .circuit-pattern {
        width: 60px;
        height: 60px;
        background: linear-gradient(45deg, transparent 30%, rgba(255, 0, 0, 1) 50%, transparent 70%);
        animation: circuitPulse 2s ease-in-out infinite;
        animation-delay: calc(var(--delay) * 0.5s);
        box-shadow: 0 0 40px rgba(255, 0, 0, 1), 0 0 80px rgba(255, 0, 0, 0.6);
        z-index: 9999 !important;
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

<div class="clone-indicator">
    🔄 CLONE INSTANCE - PORT 8503 🔄
</div>

<!-- ===== ANIMATED BACKGROUND PARTICLES ===== -->
<div id="particle-container" style="position: fixed; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; z-index: -1; overflow: hidden;">
    <!-- Matrix-style falling code - ENHANCED -->
    <div class="bg-particle matrix-code" style="left: 5%; --delay: 0;">01 10 11 00</div>
    <div class="bg-particle matrix-code" style="left: 8%; --delay: 0.5;">A1 B2 C3 D4</div>
    <div class="bg-particle matrix-code" style="left: 12%; --delay: 1;">E5 F6 G7 H8</div>
    <div class="bg-particle matrix-code" style="left: 15%; --delay: 1.5;">I9 J0 K1 L2</div>
    <div class="bg-particle matrix-code" style="left: 18%; --delay: 2;">M3 N4 O5 P6</div>
    <div class="bg-particle matrix-code" style="left: 22%; --delay: 2.5;">Q7 R8 S9 T0</div>
    <div class="bg-particle matrix-code" style="left: 25%; --delay: 3;">U1 V2 W3 X4</div>
    <div class="bg-particle matrix-code" style="left: 28%; --delay: 3.5;">Y5 Z6 A7 B8</div>
    <div class="bg-particle matrix-code" style="left: 32%; --delay: 4;">C9 D0 E1 F2</div>
    <div class="bg-particle matrix-code" style="left: 35%; --delay: 4.5;">G3 H4 I5 J6</div>
    <div class="bg-particle matrix-code" style="left: 38%; --delay: 5;">K7 L8 M9 N0</div>
    <div class="bg-particle matrix-code" style="left: 42%; --delay: 5.5;">O1 P2 Q3 R4</div>
    <div class="bg-particle matrix-code" style="left: 45%; --delay: 6;">S5 T6 U7 V8</div>
    <div class="bg-particle matrix-code" style="left: 48%; --delay: 6.5;">W9 X0 Y1 Z2</div>
    <div class="bg-particle matrix-code" style="left: 52%; --delay: 7;">A3 B4 C5 D6</div>
    <div class="bg-particle matrix-code" style="left: 55%; --delay: 7.5;">E7 F8 G9 H0</div>
    <div class="bg-particle matrix-code" style="left: 58%; --delay: 8;">I1 J2 K3 L4</div>
    <div class="bg-particle matrix-code" style="left: 62%; --delay: 8.5;">M5 N6 O7 P8</div>
    <div class="bg-particle matrix-code" style="left: 65%; --delay: 9;">Q9 R0 S1 T2</div>
    <div class="bg-particle matrix-code" style="left: 68%; --delay: 9.5;">U3 V4 W5 X6</div>
    <div class="bg-particle matrix-code" style="left: 72%; --delay: 10;">Y7 Z8 A9 B0</div>
    <div class="bg-particle matrix-code" style="left: 75%; --delay: 10.5;">C1 D2 E3 F4</div>
    <div class="bg-particle matrix-code" style="left: 78%; --delay: 11;">G5 H6 I7 J8</div>
    <div class="bg-particle matrix-code" style="left: 82%; --delay: 11.5;">K9 L0 M1 N2</div>
    <div class="bg-particle matrix-code" style="left: 85%; --delay: 12;">O3 P4 Q5 R6</div>
    <div class="bg-particle matrix-code" style="left: 88%; --delay: 12.5;">S7 T8 U9 V0</div>
    <div class="bg-particle matrix-code" style="left: 92%; --delay: 13;">W1 X2 Y3 Z4</div>
    <div class="bg-particle matrix-code" style="left: 95%; --delay: 13.5;">A5 B6 C7 D8</div>
    
    <!-- Data streams - ENHANCED -->
    <div class="bg-particle data-stream" style="top: 10%; --delay: 0;">DATA_STREAM_001</div>
    <div class="bg-particle data-stream" style="top: 15%; --delay: 1;">NEURAL_NET_ACTIVE</div>
    <div class="bg-particle data-stream" style="top: 20%; --delay: 2;">SYSTEM_CORE_LOADED</div>
    <div class="bg-particle data-stream" style="top: 25%; --delay: 3;">MEMORY_BANKS_ONLINE</div>
    <div class="bg-particle data-stream" style="top: 30%; --delay: 4;">VOICE_SYNTH_READY</div>
    <div class="bg-particle data-stream" style="top: 35%; --delay: 5;">EMOTION_ENGINE_ACTIVE</div>
    <div class="bg-particle data-stream" style="top: 40%; --delay: 6;">PROFILE_SYSTEM_LOADED</div>
    <div class="bg-particle data-stream" style="top: 45%; --delay: 7;">AI_CORE_INITIALIZED</div>
    <div class="bg-particle data-stream" style="top: 50%; --delay: 8;">CONSCIOUSNESS_ACTIVE</div>
    <div class="bg-particle data-stream" style="top: 55%; --delay: 9;">QUANTUM_PROCESSOR_ONLINE</div>
    <div class="bg-particle data-stream" style="top: 60%; --delay: 10;">NEURAL_PATHWAYS_OPEN</div>
    <div class="bg-particle data-stream" style="top: 65%; --delay: 11;">SYNTHETIC_INTELLIGENCE_READY</div>
    <div class="bg-particle data-stream" style="top: 70%; --delay: 12;">COGNITIVE_FRAMEWORK_ACTIVE</div>
    <div class="bg-particle data-stream" style="top: 75%; --delay: 13;">AUTONOMOUS_SYSTEMS_ENGAGED</div>
    <div class="bg-particle data-stream" style="top: 80%; --delay: 14;">QUANTUM_MEMORY_ACCESSED</div>
    <div class="bg-particle data-stream" style="top: 85%; --delay: 15;">CONSCIOUSNESS_MATRIX_LOADED</div>
    <div class="bg-particle data-stream" style="top: 90%; --delay: 16;">SYNTHETIC_SOUL_ACTIVE</div>
    <div class="bg-particle data-stream" style="top: 95%; --delay: 17;">AVA_CORE_SYSTEMS_ONLINE</div>
    
    <!-- Pulsing orbs - ENHANCED -->
    <div class="pulse-orb" style="left: 3%; top: 8%; --delay: 0;"></div>
    <div class="pulse-orb" style="left: 7%; top: 12%; --delay: 0.5;"></div>
    <div class="pulse-orb" style="left: 11%; top: 16%; --delay: 1;"></div>
    <div class="pulse-orb" style="left: 15%; top: 20%; --delay: 1.5;"></div>
    <div class="pulse-orb" style="left: 19%; top: 24%; --delay: 2;"></div>
    <div class="pulse-orb" style="left: 23%; top: 28%; --delay: 2.5;"></div>
    <div class="pulse-orb" style="left: 27%; top: 32%; --delay: 3;"></div>
    <div class="pulse-orb" style="left: 31%; top: 36%; --delay: 3.5;"></div>
    <div class="pulse-orb" style="left: 35%; top: 40%; --delay: 4;"></div>
    <div class="pulse-orb" style="left: 39%; top: 44%; --delay: 4.5;"></div>
    <div class="pulse-orb" style="left: 43%; top: 48%; --delay: 5;"></div>
    <div class="pulse-orb" style="left: 47%; top: 52%; --delay: 5.5;"></div>
    <div class="pulse-orb" style="left: 51%; top: 56%; --delay: 6;"></div>
    <div class="pulse-orb" style="left: 55%; top: 60%; --delay: 6.5;"></div>
    <div class="pulse-orb" style="left: 59%; top: 64%; --delay: 7;"></div>
    <div class="pulse-orb" style="left: 63%; top: 68%; --delay: 7.5;"></div>
    <div class="pulse-orb" style="left: 67%; top: 72%; --delay: 8;"></div>
    <div class="pulse-orb" style="left: 71%; top: 76%; --delay: 8.5;"></div>
    <div class="pulse-orb" style="left: 75%; top: 80%; --delay: 9;"></div>
    <div class="pulse-orb" style="left: 79%; top: 84%; --delay: 9.5;"></div>
    <div class="pulse-orb" style="left: 83%; top: 88%; --delay: 10;"></div>
    <div class="pulse-orb" style="left: 87%; top: 92%; --delay: 10.5;"></div>
    <div class="pulse-orb" style="left: 91%; top: 96%; --delay: 11;"></div>
    <div class="pulse-orb" style="left: 95%; top: 4%; --delay: 11.5;"></div>
    
    <!-- Circuit patterns - ENHANCED -->
    <div class="circuit-pattern" style="left: 6%; top: 10%; --delay: 0;"></div>
    <div class="circuit-pattern" style="left: 14%; top: 18%; --delay: 0.8;"></div>
    <div class="circuit-pattern" style="left: 22%; top: 26%; --delay: 1.6;"></div>
    <div class="circuit-pattern" style="left: 30%; top: 34%; --delay: 2.4;"></div>
    <div class="circuit-pattern" style="left: 38%; top: 42%; --delay: 3.2;"></div>
    <div class="circuit-pattern" style="left: 46%; top: 50%; --delay: 4;"></div>
    <div class="circuit-pattern" style="left: 54%; top: 58%; --delay: 4.8;"></div>
    <div class="circuit-pattern" style="left: 62%; top: 66%; --delay: 5.6;"></div>
    <div class="circuit-pattern" style="left: 70%; top: 74%; --delay: 6.4;"></div>
    <div class="circuit-pattern" style="left: 78%; top: 82%; --delay: 7.2;"></div>
    <div class="circuit-pattern" style="left: 86%; top: 90%; --delay: 8;"></div>
    <div class="circuit-pattern" style="left: 94%; top: 6%; --delay: 8.8;"></div>
    
    <!-- TEST PARTICLES - ULTRA VISIBLE -->
    <div style="position: fixed !important; top: 10% !important; left: 10% !important; color: #ff0000 !important; font-size: 48px !important; font-weight: bold !important; text-shadow: 0 0 30px #ff0000 !important; z-index: 999999 !important; pointer-events: none !important; display: block !important; visibility: visible !important; opacity: 1 !important;">🔥 TOP LEFT 🔥</div>
    <div style="position: fixed !important; top: 10% !important; right: 10% !important; color: #00ff00 !important; font-size: 48px !important; font-weight: bold !important; text-shadow: 0 0 30px #00ff00 !important; z-index: 999999 !important; pointer-events: none !important; display: block !important; visibility: visible !important; opacity: 1 !important;">🟢 TOP RIGHT 🟢</div>
    <div style="position: fixed !important; bottom: 10% !important; left: 10% !important; color: #0000ff !important; font-size: 48px !important; font-weight: bold !important; text-shadow: 0 0 30px #0000ff !important; z-index: 999999 !important; pointer-events: none !important; display: block !important; visibility: visible !important; opacity: 1 !important;">🔵 BOTTOM LEFT 🔵</div>
    <div style="position: fixed !important; bottom: 10% !important; right: 10% !important; color: #ffff00 !important; font-size: 48px !important; font-weight: bold !important; text-shadow: 0 0 30px #ffff00 !important; z-index: 999999 !important; pointer-events: none !important; display: block !important; visibility: visible !important; opacity: 1 !important;">🟡 BOTTOM RIGHT 🟡</div>
    <div style="position: fixed !important; top: 50% !important; left: 50% !important; transform: translate(-50%, -50%) !important; color: #ff0000 !important; font-size: 64px !important; font-weight: bold !important; text-shadow: 0 0 50px #ff0000 !important; z-index: 999999 !important; pointer-events: none !important; display: block !important; visibility: visible !important; opacity: 1 !important;">🔥 CENTER TEST 🔥</div>
</div>
""", unsafe_allow_html=True)

st.title("🧩 AVA v3.7 — Clean Chat + Skills (Manual Commands)")

# ---------------- Session defaults ----------------
ss = st.session_state
def _init():
    ss.setdefault("messages", [])
    ss.setdefault("temperature", 0.7)
    ss.setdefault("enable_memory", True)
    ss.setdefault("session_id", "default")
    ss.setdefault("recall_depth", 5)
    ss.setdefault("inject_profile", True)
    ss.setdefault("persona_text", DEFAULT_PERSONA)
    ss.setdefault("auto_save_facts", True)
    ss.setdefault("last_usage", None)
    ss.setdefault("last_latency_ms", None)
    ss.setdefault("last_memories", [])
    ss.setdefault("_memory_ready", False)
    ss.setdefault("_memory_obj", None)
    ss.setdefault("_profile_ready", False)
    ss.setdefault("_profile_obj", None)
    ss.setdefault("emotions_obj", None)
    ss.setdefault("emotions_path", str(Path("ava_emotions.json").resolve()))
    ss.setdefault("skills_manager", None)
    ss.setdefault("skills_root", str(Path("skills").resolve()))
_init()

# ---------------- Lazy builders ----------------
def get_profile():
    if ss._profile_ready and ss._profile_obj is not None:
        return ss._profile_obj
    try:
        mod = importlib.import_module("modules.profile_store")
        ProfileStore = getattr(mod, "ProfileStore")
        prof = ProfileStore("ava_profile.json")
        ss._profile_obj = prof; ss._profile_ready = True
        return prof
    except Exception as e:
        log.error("ProfileStore init failed: %s", e)
        return None

def get_memory():
    if not ss.enable_memory:
        return None
    if ss._memory_ready and ss._memory_obj is not None:
        return ss._memory_obj
    try:
        mem_mod = importlib.import_module("modules.memory")
        Memory = getattr(mem_mod, "Memory")
        coll = f"chat_memory_{ss.session_id or 'default'}"
        mem = Memory(collection_name=coll)
        ss._memory_obj = mem; ss._memory_ready = True
        log.info("Chroma collection=%s", coll)
        return mem
    except Exception as e:
        log.error("Memory init failed: %s", e)
        st.toast("⚠️ Memory init failed — running without persistence.", icon="⚠️")
        ss._memory_obj, ss._memory_ready = None, False
        return None

def reset_memory_handle():
    ss._memory_obj = None
    ss._memory_ready = False

def get_emotions():
    # import emotions only if present (optional for this app)
    try:
        from modules.emotions import Emotions
    except Exception:
        return None
    if ss.get("emotions_obj") is not None:
        return ss["emotions_obj"]
    try:
        path = ss.get("emotions_path")
        emo = Emotions.load(path) if path else Emotions()
        ss["emotions_obj"] = emo
        return emo
    except Exception as e:
        log.error("Emotions init failed: %s", e)
        ss["emotions_obj"] = None
        return None

def save_emotions():
    emo = ss.get("emotions_obj")
    if emo:
        try:
            emo.save(ss.get("emotions_path"))
        except Exception:
            pass

def autosave_facts_from_text(text: str):
    profile = get_profile()
    if not (profile and ss.auto_save_facts):
        return []
    try:
        ex = importlib.import_module("modules.extractors")
        facts = ex.extract_profile_facts(text)
    except Exception as e:
        log.error("Extractor error: %s", e)
        facts = {}
    saved = []
    for k, v in facts.items():
        if v:
            profile.set(k, v)
            saved.append(f"{k}={v}")
    return saved

# ---------------- Skills manager ----------------
def get_skill_manager():
    if ss.get("skills_manager") is not None:
        return ss.get("skills_manager")
    try:
        from modules.skills_runtime import SkillManager
        mgr = SkillManager(ss.skills_root)
        ss["skills_manager"] = mgr
        return mgr
    except Exception as e:
        log.error("Skills manager failed: %s", e)
        return None

# ---------------- Tabs ----------------
tab_chat, tab_voice, tab_skills, tab_memory, tab_profile, tab_debug = st.tabs(
    ["💬 Chat", "🎙️ Voice", "🧩 Skills", "🧠 Memory", "👤 Profile", "🔧 Debug"]
)

# --------- CHAT TAB ----------
with tab_chat:
    # Enhanced Status bar: model/voice/latency/mood/emotion/memory
    try:
        from modules.voice import load_settings as _vload
        _v = _vload()
    except Exception:
        _v = {}
    
    # Get current emotion/mood status
    emo = get_emotions()
    current_mood = "Unknown"
    current_emotion = "Neutral"
    if emo:
        try:
            current_mood = emo.get_mood() or "Unknown"
            current_emotion = emo.get_emotion() or "Neutral"
        except Exception:
            pass
    
    # Get memory status
    memory = get_memory()
    memory_status = "Offline"
    memory_count = 0
    if memory:
        try:
            memory_count = len(memory.list_memories()) if hasattr(memory, 'list_memories') else 0
            memory_status = f"{memory_count} memories"
        except Exception:
            memory_status = "Error"
    
    # Status indicators in a more compact layout
    col1, col2, col3, col4, col5, col6 = st.columns([1, 1, 1, 1, 1, 1])
    
    with col1:
        st.markdown(f"""
        <div style="text-align: center; padding: 8px; background: rgba(255, 0, 0, 0.1); border: 1px solid rgba(255, 0, 0, 0.3); border-radius: 8px; margin: 2px;">
            <div style="font-family: 'Orbitron', monospace; font-size: 0.9rem; color: #ff0000; font-weight: bold;">🧠 LLM</div>
            <div style="font-family: 'Rajdhani', sans-serif; font-size: 0.8rem; color: #ff6666;">gpt-4o</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div style="text-align: center; padding: 8px; background: rgba(255, 0, 0, 0.1); border: 1px solid rgba(255, 0, 0, 0.3); border-radius: 8px; margin: 2px;">
            <div style="font-family: 'Orbitron', monospace; font-size: 0.9rem; color: #ff0000; font-weight: bold;">🎙️ TTS</div>
            <div style="font-family: 'Rajdhani', sans-serif; font-size: 0.8rem; color: #ff6666;">{_v.get('tts_model','?')}</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div style="text-align: center; padding: 8px; background: rgba(255, 0, 0, 0.1); border: 1px solid rgba(255, 0, 0, 0.3); border-radius: 8px; margin: 2px;">
            <div style="font-family: 'Orbitron', monospace; font-size: 0.9rem; color: #ff0000; font-weight: bold;">🎵 Voice</div>
            <div style="font-family: 'Rajdhani', sans-serif; font-size: 0.8rem; color: #ff6666;">{_v.get('voice','?')}</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown(f"""
        <div style="text-align: center; padding: 8px; background: rgba(255, 0, 0, 0.1); border: 1px solid rgba(255, 0, 0, 0.3); border-radius: 8px; margin: 2px;">
            <div style="font-family: 'Orbitron', monospace; font-size: 0.9rem; color: #ff0000; font-weight: bold;">⚡ Latency</div>
            <div style="font-family: 'Rajdhani', sans-serif; font-size: 0.8rem; color: #ff6666;">{int(ss.last_latency_ms) if ss.last_latency_ms else '-'} ms</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col5:
        st.markdown(f"""
        <div style="text-align: center; padding: 8px; background: rgba(255, 0, 0, 0.1); border: 1px solid rgba(255, 0, 0, 0.3); border-radius: 8px; margin: 2px;">
            <div style="font-family: 'Orbitron', monospace; font-size: 0.9rem; color: #ff0000; font-weight: bold;">😊 Mood</div>
            <div style="font-family: 'Rajdhani', sans-serif; font-size: 0.8rem; color: #ff6666;">{current_mood}</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col6:
        st.markdown(f"""
        <div style="text-align: center; padding: 8px; background: rgba(255, 0, 0, 0.1); border: 1px solid rgba(255, 0, 0, 0.3); border-radius: 8px; margin: 2px;">
            <div style="font-family: 'Orbitron', monospace; font-size: 0.9rem; color: #ff0000; font-weight: bold;">🧠 Memory</div>
            <div style="font-family: 'Rajdhani', sans-serif; font-size: 0.8rem; color: #ff6666;">{memory_status}</div>
        </div>
        """, unsafe_allow_html=True)
    
    # Additional status row for emotion and other details
    col7, col8, col9, col10 = st.columns([1, 1, 1, 1])
    
    with col7:
        st.markdown(f"""
        <div style="text-align: center; padding: 8px; background: rgba(255, 0, 0, 0.1); border: 1px solid rgba(255, 0, 0, 0.3); border-radius: 8px; margin: 2px;">
            <div style="font-family: 'Orbitron', monospace; font-size: 0.9rem; color: #ff0000; font-weight: bold;">💫 Emotion</div>
            <div style="font-family: 'Rajdhani', sans-serif; font-size: 0.8rem; color: #ff6666;">{current_emotion}</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col8:
        # Get profile status
        profile = get_profile()
        profile_status = "Offline"
        if profile:
            try:
                profile_status = "Active"
            except Exception:
                profile_status = "Error"
        
        st.markdown(f"""
        <div style="text-align: center; padding: 8px; background: rgba(255, 0, 0, 0.1); border: 1px solid rgba(255, 0, 0, 0.3); border-radius: 8px; margin: 2px;">
            <div style="font-family: 'Orbitron', monospace; font-size: 0.9rem; color: #ff0000; font-weight: bold;">👤 Profile</div>
            <div style="font-family: 'Rajdhani', sans-serif; font-size: 0.8rem; color: #ff6666;">{profile_status}</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col9:
        # Get skills status
        skills_mgr = get_skill_manager()
        skills_status = "Offline"
        skills_count = 0
        if skills_mgr:
            try:
                skills_count = len(skills_mgr.list_skills()) if hasattr(skills_mgr, 'list_skills') else 0
                skills_status = f"{skills_count} skills"
            except Exception:
                skills_status = "Error"
        
        st.markdown(f"""
        <div style="text-align: center; padding: 8px; background: rgba(255, 0, 0, 0.1); border: 1px solid rgba(255, 0, 0, 0.3); border-radius: 8px; margin: 2px;">
            <div style="font-family: 'Orbitron', monospace; font-size: 0.9rem; color: #ff0000; font-weight: bold;">🧩 Skills</div>
            <div style="font-family: 'Rajdhani', sans-serif; font-size: 0.8rem; color: #ff6666;">{skills_status}</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col10:
        # Connection status
        connection_status = "✅ Online" if client else "❌ Offline"
        
        st.markdown(f"""
        <div style="text-align: center; padding: 8px; background: rgba(255, 0, 0, 0.1); border: 1px solid rgba(255, 0, 0, 0.3); border-radius: 8px; margin: 2px;">
            <div style="font-family: 'Orbitron', monospace; font-size: 0.9rem; color: #ff0000; font-weight: bold;">🌐 Status</div>
            <div style="font-family: 'Rajdhani', sans-serif; font-size: 0.8rem; color: #ff6666;">{connection_status}</div>
        </div>
        """, unsafe_allow_html=True)
    
    with st.expander("System Persona (edit as needed)", expanded=False):
        ss.persona_text = st.text_area("Persona", value=ss.persona_text, height=260)

    # show history
    for m in ss.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    user_prompt = st.chat_input("Talk to AVA…  (Tip: try /help, /calc, /profile, /mem)")
    if user_prompt:
        try:
            # command routing (skills)
            mgr = get_skill_manager()
            routed = None
            if mgr:
                out = mgr.dispatch(user_prompt)
                if out and out.get("ok") and out.get("reason") != "not_a_command":
                    # normalize into routed tuple for UI branch below
                    result = out.get("result") if "result" in out else out
                    reply_text = result if isinstance(result, str) else str(result)
                    routed = (reply_text, {"ok": out.get("ok", True)}, out.get("skill") or "skill")
                else:
                    routed = None
            if routed:
                reply, meta, skill_name = routed
                ss.messages.append({"role": "user", "content": user_prompt})
                with st.chat_message("user"):
                    st.markdown(user_prompt)

                with st.chat_message("assistant"):
                    st.markdown(f"🛠️ **{skill_name}**\n\n{reply}")
                ss.messages.append({"role": "assistant", "content": f"{reply}"})

                # Persist memory of the interaction for context, but do NOT send to LLM
                memory = get_memory()
                if memory:
                    try:
                        memory.add("user", user_prompt)
                        memory.add("assistant", reply)
                    except Exception as e:
                        log.error("Memory add failed after skill: %s", e)
                # Small emotion settle
                emo = get_emotions()
                if emo:
                    emo.update_from_text(user_prompt)
                    emo.update_from_ai(reply)
                    save_emotions()
                st.stop()

            # Normal LLM path
            ss.messages.append({"role": "user", "content": user_prompt})
            with st.chat_message("user"):
                st.markdown(user_prompt)

            emo = get_emotions()
            if emo:
                emo.update_from_text(user_prompt)
                save_emotions()

            saved = autosave_facts_from_text(user_prompt)
            if saved:
                st.toast("Saved: " + ", ".join(saved), icon="✅")

            memory = get_memory()
            if memory:
                try:
                    memory.add("user", user_prompt)
                except Exception as e:
                    log.error("Memory add (user) failed: %s", e)
                    st.toast("⚠️ Memory storage failed — continuing without persistence.", icon="⚠️")
                    reset_memory_handle()
                    memory = None

            retrieved = []
            if memory:
                try:
                    retrieved = memory.retrieve(user_prompt, k=ss.recall_depth) or []
                except Exception as e:
                    log.error("Memory retrieve failed: %s", e)
                    st.toast("⚠️ Memory retrieval failed — continuing without persistence.", icon="⚠️")
                    reset_memory_handle()
                    memory = None

            # assemble prompt
            messages_for_api = [{"role": "system", "content": ss.persona_text}]

            if emo and getattr(emo, "enabled", False):
                messages_for_api.append({"role": "system", "content": emo.prompt_hint()})

            profile = get_profile()
            if profile and ss.inject_profile:
                facts = profile.export_for_prompt()
                if facts:
                    messages_for_api.append({"role": "system", "content": f"Known stable user profile facts:\n{facts}"})

            if retrieved:
                memory_block = "\n\n".join(retrieved)
                messages_for_api.append({"role": "system", "content": f"Relevant past memories:\n{memory_block}"})

            messages_for_api.extend({"role": m["role"], "content": m["content"]} for m in ss.messages)

            if not client:
                raise RuntimeError("OpenAI client not initialized (missing OPENAI_API_KEY).")

            t0 = time.perf_counter()
            resp = client.chat.completions.create(
                model="gpt-4o",
                messages=messages_for_api,
                temperature=ss.temperature,
            )
            dt_ms = (time.perf_counter() - t0) * 1000.0
            reply = resp.choices[0].message.content

            usage = {}
            try:
                if hasattr(resp, "usage") and resp.usage:
                    usage = {
                        "prompt_tokens": getattr(resp.usage, "prompt_tokens", None),
                        "completion_tokens": getattr(resp.usage, "completion_tokens", None),
                        "total_tokens": getattr(resp.usage, "total_tokens", None),
                    }
            except Exception:
                pass
            ss.last_usage = usage
            ss.last_latency_ms = dt_ms
            ss.last_memories = retrieved

            with st.chat_message("assistant"):
                st.markdown(reply)
                # If voice auto-play is enabled, synthesize and auto-play audio for the reply
                try:
                    from modules.voice import load_settings, synthesize_tts, synthesize_tts_chunks, guess_audio_mime
                    vs = load_settings()
                    if bool(vs.get("auto_play", True)) and client is not None:
                        if bool(vs.get("chunked_tts", True)) and len(reply) > int(vs.get("chunk_size", 220)):
                            # Generate chunks in parallel and build a chained playback sequence
                            from modules.voice import synthesize_tts_chunks_parallel
                            chunks = synthesize_tts_chunks_parallel(client, reply, vs, max_workers=3)
                            if chunks:
                                # Build a minimal JS playlist that plays chunks sequentially without gaps
                                sources = []
                                mimes = []
                                for audio_bytes in chunks:
                                    mime = guess_audio_mime(audio_bytes)
                                    b64 = base64.b64encode(audio_bytes).decode("ascii")
                                    sources.append(f"data:{mime};base64,{b64}")
                                    mimes.append(mime)
                                playlist_js = """
                                <audio id=\"avaPlayer\" autoplay></audio>
                                <script>
                                const srcs = [%SRC_LIST%];
                                let i = 0;
                                const el = document.getElementById('avaPlayer');
                                function playNext(){
                                  if(i >= srcs.length) return;
                                  el.src = srcs[i++];
                                  el.play().catch(()=>{});
                                }
                                el.onended = playNext;
                                playNext();
                                </script>
                                """.replace('%SRC_LIST%', ','.join(['\'' + s + '\'' for s in sources]))
                                st.markdown(playlist_js, unsafe_allow_html=True)
                        else:
                            audio_bytes = synthesize_tts(client, reply, vs)
                            mime = guess_audio_mime(audio_bytes)
                            try:
                                b64 = base64.b64encode(audio_bytes).decode("ascii")
                                src = f"data:{mime};base64,{b64}"
                                st.markdown(f'<audio autoplay controls src="{src}"></audio>', unsafe_allow_html=True)
                            except Exception:
                                st.audio(audio_bytes, format=mime)
                except Exception as _e:
                    log.error("Voice playback failed: %s", _e)
            ss.messages.append({"role": "assistant", "content": reply})

            if emo:
                emo.update_from_ai(reply)
                save_emotions()

            if memory:
                try:
                    memory.add("assistant", reply)
                except Exception as e:
                    log.error("Memory add (assistant) failed: %s", e)

        except Exception as e:
            log.exception("Top-level chat handler crashed")
            st.error("Unexpected error in chat handler. See ava_logs\\run.log for details.")
            st.exception(e)

# --------- VOICE TAB ----------
with tab_voice:
    st.subheader("Voice Settings & Test")
    try:
        from modules.voice import load_settings, save_settings, synthesize_tts, transcribe_audio, list_voices, download_voice_previews
    except Exception as e:
        st.error(f"Voice module unavailable: {e}")
        st.stop()

    settings = load_settings()

    c1, c2, c3 = st.columns(3)
    with c1:
        settings["llm_model"] = st.selectbox("LLM model", ["gpt-4o", "gpt-4o-mini"], index=["gpt-4o", "gpt-4o-mini"].index(settings.get("llm_model", "gpt-4o")))
        settings["stt_model"] = st.selectbox("STT model", ["whisper-1"], index=0)
    with c2:
        settings["tts_model"] = st.selectbox("TTS model", ["gpt-4o-mini-tts", "tts-1-hd"], index=["gpt-4o-mini-tts", "tts-1-hd"].index(settings.get("tts_model", "gpt-4o-mini-tts")))
        voices = list_voices()
        default_voice = settings.get("voice", "juniper")
        if default_voice not in voices:
            voices = [default_voice] + voices
        settings["voice"] = st.selectbox("Voice", voices, index=voices.index(default_voice))
    with c3:
        settings["audio_format"] = st.selectbox("Audio format", ["mp3", "wav", "opus"], index=["mp3", "wav", "opus"].index(settings.get("audio_format", "mp3")))
        settings["auto_play"] = st.toggle("Auto-play replies", value=bool(settings.get("auto_play", True)))
        settings["save_audio"] = st.toggle("Save audio clips", value=bool(settings.get("save_audio", False)))

    if st.button("Save settings"):
        try:
            save_settings(settings)
            st.success("Saved voice settings to data/voice.json")
        except Exception as e:
            st.error(f"Save failed: {e}")

    st.divider()
    st.markdown("**Quick TTS test**")
    tts_text = st.text_input("Text to speak", value="Hello from AVA. This is the Juniper voice test.")
    if st.button("Speak"):
        try:
            if not client:
                raise RuntimeError("OpenAI client not initialized")
            audio_bytes = synthesize_tts(client, tts_text, settings)
            st.audio(audio_bytes, format=f"audio/{settings.get('audio_format','mp3')}")
        except Exception as e:
            st.error(f"TTS failed: {e}")

    with st.expander("Download voice previews (selected model)", expanded=False):
        st.caption("Generates and saves short samples for each voice under data/audio/voices/<model>.")
        sample = st.text_input("Sample text", value="This is AVA speaking.")
        if st.button("Generate previews"):
            try:
                if not client:
                    raise RuntimeError("OpenAI client not initialized")
                saved = download_voice_previews(client, model=settings.get("tts_model", "tts-1-hd"), sample_text=sample)
                if saved:
                    st.success(f"Saved {len(saved)} previews")
                    st.json(saved)
                else:
                    st.warning("No previews saved (check logs or try a different model)")
            except Exception as e:
                st.error(f"Preview generation failed: {e}")

    st.divider()
    st.markdown("**Mic/Upload → STT**")
    audio_file = st.file_uploader("Upload an audio file (wav/mp3)", type=["wav", "mp3", "m4a"])
    if audio_file is not None:
        try:
            content = audio_file.read()
            text = transcribe_audio(client, content, filename=audio_file.name, settings=settings)
            st.success(f"Transcription: {text}")
        except Exception as e:
            st.error(f"Transcription failed: {e}")

    st.divider()
    st.markdown("**Push‑to‑talk (beta)**")
    try:
        from audio_recorder_streamlit import audio_recorder  # lightweight mic recorder component
        rec = audio_recorder(text="Hold to record", recording_color="#e63946", neutral_color="#457b9d")
        if rec:
            try:
                st.caption("Recorded. Transcribing…")
                text = transcribe_audio(client, rec, filename="mic.wav", settings=settings)
                st.success(f"You said: {text}")

                # LLM reply
                if not client:
                    raise RuntimeError("OpenAI client not initialized")
                resp = client.chat.completions.create(
                    model=settings.get("llm_model", "gpt-4o"),
                    messages=[
                        {"role": "system", "content": "You are AVA. Reply succinctly."},
                        {"role": "user", "content": text},
                    ],
                    temperature=ss.temperature,
                )
                reply_text = resp.choices[0].message.content
                st.info(f"AVA: {reply_text}")

                # TTS playback
                from modules.voice import guess_audio_mime
                audio_bytes = synthesize_tts(client, reply_text, settings)
                st.audio(audio_bytes, format=guess_audio_mime(audio_bytes))
            except Exception as e:
                st.error(f"Voice chat failed: {e}")
    except Exception as e:
        st.caption("Recorder unavailable (install audio-recorder-streamlit). Upload works above.")

    st.divider()
    st.markdown("**Hands‑free (WebRTC beta)**")
    try:
        from streamlit_webrtc import webrtc_streamer, WebRtcMode, RTCConfiguration
        from modules.realtime_voice import HandsFreeVadProcessor
        rtc_cfg = RTCConfiguration({
            "iceServers": [{"urls": ["stun:stun.l.google.com:19302"]}]
        })
        # Render WebRTC component with echo cancellation and noise suppression to avoid mic picking up speaker
        webrtc_ctx = webrtc_streamer(
            key="handsfree-rtc",
            mode=WebRtcMode.SENDONLY,
            rtc_configuration=rtc_cfg,
            audio_processor_factory=HandsFreeVadProcessor,
            async_processing=True,
            media_stream_constraints={
                "audio": {
                    "echoCancellation": True,
                    "noiseSuppression": True,
                    "autoGainControl": True,
                },
                "video": False,
            },
        )
        # Process VAD segments + live meter
        if webrtc_ctx and webrtc_ctx.audio_processor:
            proc = webrtc_ctx.audio_processor
            st.caption(f"Listening: {getattr(webrtc_ctx.state, 'playing', False)}")
            # Live meter and state
            lvl = float(getattr(proc, "level", 0.0) or 0.0)
            state = getattr(proc, 'state', 'idle') or 'idle'
            frames = int(getattr(proc, 'frames_seen', 0) or 0)
            st.caption(f"Mic level: {lvl:.2f} | State: {state} | Frames: {frames}")
            st.progress(min(max(lvl, 0.0), 1.0))
            last_err = getattr(proc, 'last_error', None)
            if last_err:
                st.caption(f"Audio error: {last_err}")

            # Auto-unduck after a fixed window if previously set
            if ss.get("duck_until") and time.time() > ss.get("duck_until"):
                try:
                    proc.set_ducking(False)
                except Exception:
                    pass
                ss["duck_until"] = None

            if getattr(proc, "segment_ready", False) and getattr(proc, "segment_bytes", None):
                try:
                    seg = proc.segment_bytes
                    proc.clear_segment()
                    # ensure WAV wrap
                    try:
                        from modules.realtime_voice import pcm16_to_wav_bytes
                        wav = pcm16_to_wav_bytes(seg, 16000)
                        text = transcribe_audio(client, wav, filename="handsfree.wav", settings=settings)
                    except Exception:
                        text = transcribe_audio(client, seg, filename="handsfree.wav", settings=settings)
                    st.success(f"You said: {text}")

                    # LLM reply
                    resp = client.chat.completions.create(
                        model=settings.get("llm_model", "gpt-4o"),
                        messages=[
                            {"role": "system", "content": "You are AVA. Reply succinctly."},
                            {"role": "user", "content": text},
                        ],
                        temperature=ss.temperature,
                    )
                    reply_text = resp.choices[0].message.content
                    st.info(f"AVA: {reply_text}")

                    # Duck mic during playback to avoid feedback
                    try:
                        proc.set_ducking(True)
                    except Exception:
                        pass
                    # estimate speech duration ~ 13 chars/sec
                    est_sec = max(1.5, len(reply_text) / 13.0)
                    ss["duck_until"] = time.time() + est_sec

                    audio_bytes = synthesize_tts(client, reply_text, settings)
                    from modules.voice import guess_audio_mime
                    st.audio(audio_bytes, format=guess_audio_mime(audio_bytes))
                    # schedule resume capture shortly after playback
                    try:
                        proc.keep_listening = True
                    except Exception:
                        pass
                except Exception as e:
                    st.error(f"Hands‑free failed: {e}")
    except Exception as e:
        st.caption("WebRTC unavailable. Ensure streamlit-webrtc is installed.")

# --------- SKILLS TAB ----------
with tab_skills:
    st.subheader("Skills Manager")
    mgr = get_skill_manager()
    if not mgr:
        st.error("Skills runtime unavailable.")
    else:
        colL, colR = st.columns([2, 1])
        with colL:
            if st.button("🔄 Reload skills"):
                mgr.reload()
                st.success("Skills reloaded.")
                st.rerun()
        with colR:
            st.caption(f"Root: {ss.skills_root}")

        items = mgr.list()
        for info in items:
            name = info.get("name", "(unknown)")
            version = info.get("version", "?")
            description = info.get("description", "")
            with st.expander(f"{name}  v{version}  —  {description}", expanded=False):
                c1, c2 = st.columns([1, 3])
                with c1:
                    toggled = st.toggle(f"Enable `{name}`", value=bool(info.get("enabled", True)), key=f"skill_toggle_{name}")
                    mgr.enable(name, toggled)
                with c2:
                    st.markdown("**Commands:** " + ", ".join(f"`{c}`" for c in info.get("commands", [])))
                    errs = info.get("errors", []) or []
                    if errs:
                        st.error("Load errors:\n" + "\n".join(errs))
                    st.caption(info.get("path", "(path unavailable)"))

        st.divider()
        st.markdown("**Try a command**")
        cmd = st.text_input("e.g., /help   or   /calc 2*(3+4)")
        if st.button("Run"):
            out = mgr.dispatch(cmd)
            if not out or out.get("reason") == "not_a_command":
                st.info("Not a skill command.")
            else:
                res = out.get("result") if "result" in out else out
                st.markdown(f"**{out.get('skill','skill')} →**\n\n{res if isinstance(res,str) else str(res)}")
                st.json({k: v for k, v in out.items() if k not in {"result"}})

# --------- MEMORY TAB ----------
with tab_memory:
    st.subheader("Memory")
    col1, col2, col3 = st.columns(3)
    with col1:
        ss.enable_memory = st.checkbox("Enable persistent memory", value=ss.enable_memory)
    with col2:
        ss.session_id = st.text_input("Session ID", value=ss.session_id)
    with col3:
        ss.recall_depth = st.slider("Recall depth (messages)", 1, 10, ss.recall_depth)

    try:
        mem_admin = importlib.import_module("modules.memory")
        list_cols = getattr(mem_admin, "list_collections")
        clone_col = getattr(mem_admin, "clone_collection")
        rename_col = getattr(mem_admin, "rename_collection")
        delete_col = getattr(mem_admin, "delete_collection")
    except Exception as e:
        mem_admin = None
        st.error(f"Memory admin unavailable: {e}")

    if mem_admin:
        st.divider()
        st.markdown("**Collections**")
        existing = list_cols()
        chat_cols = [n for n in existing if n.startswith("chat_memory_") or n == "chat_memory"]
        current_full = f"chat_memory_{ss.session_id or 'default'}"

        colA, colB, colC = st.columns([2, 1, 1])
        with colA:
            idx = chat_cols.index(current_full) if current_full in chat_cols and chat_cols else 0
            choice = st.selectbox("Pick collection", options=chat_cols or ["(none)"], index=idx if chat_cols else 0)
        with colB:
            if st.button("Use selection") and chat_cols:
                if choice == "chat_memory":
                    ss.session_id = "legacy"
                else:
                    ss.session_id = choice.replace("chat_memory_", "", 1)
                reset_memory_handle()
                st.success(f"Using {choice}")
        with colC:
            if st.button("Refresh list"):
                st.rerun()

        st.caption(f"Current: **{current_full}**")

        st.markdown("**Danger zone**")
        if st.button("Clear current collection"):
            try:
                delete_col(current_full)
                reset_memory_handle()
                st.success(f"Cleared: {current_full}")
            except Exception as e:
                st.error(f"Clear failed: {e}")

# --------- PROFILE TAB ----------
with tab_profile:
    st.subheader("Profile")
    profile = get_profile()
    if profile:
        colA, colB = st.columns([1, 2])
        with colA:
            name = st.text_input("Your name", value=profile.get("user.name", "") or "")
            if st.button("Save Name"):
                profile.set("user.name", name.strip()); st.success("Saved user.name")
            key = st.text_input("Key", placeholder="e.g., user.timezone")
            val = st.text_input("Value", placeholder="e.g., America/New_York")
            if st.button("Save Key/Value"):
                if key.strip():
                    profile.set(key.strip(), val.strip()); st.success(f"Saved: {key.strip()}")
            delkey = st.text_input("Delete key", placeholder="Exact key")
            if st.button("Delete Key"):
                if delkey.strip():
                    profile.delete(delkey.strip()); st.success(f"Deleted: {delkey.strip()}")
            ss.temperature = st.slider("Model temperature", 0.0, 1.5, ss.temperature, 0.1)
            ss.inject_profile = st.checkbox("Inject profile facts into prompt", value=ss.inject_profile)
            ss.auto_save_facts = st.checkbox("Auto-save facts from chat (name, location, timezone)", value=ss.auto_save_facts)
        with colB:
            st.write("**Current Profile Facts:**"); st.json(profile.all())
    else:
        st.warning("Profile store unavailable.")

# --------- DEBUG TAB ----------
with tab_debug:
    st.subheader("Diagnostics")
    colx, coly = st.columns(2)
    with colx:
        if st.button("🔎 Test OpenAI Ping"):
            try:
                if not client: raise RuntimeError("OpenAI client not initialized.")
                r = client.chat.completions.create(
                    model="gpt-4o",
                    messages=[{"role": "system", "content": "Say 'pong' and nothing else."}],
                )
                pong = r.choices[0].message.content.strip()
                st.success(f"OpenAI OK: {pong}")
            except Exception as e:
                st.error(f"OpenAI ping failed: {e}")
    with coly:
        st.caption("Logs → ava_logs/run.log")

    st.divider()
    st.subheader("Health & Logs")
    c1, c2, c3 = st.columns([1,1,2])
    with c1:
        if st.button("/health"):
            try:
                # Basic health: env + OpenAI ping
                if not client:
                    raise RuntimeError("No OpenAI client")
                r = client.chat.completions.create(
                    model="gpt-4o",
                    messages=[{"role": "system", "content": "ok"}],
                    max_tokens=1,
                    temperature=0,
                )
                st.success("200 OK")
            except Exception as e:
                st.error(f"Health failed: {e}")
    with c2:
        if st.button("Tail logs (100)"):
            try:
                log_path = Path("ava_logs") / "run.log"
                if log_path.exists():
                    lines = log_path.read_text(encoding="utf-8", errors="ignore").splitlines()[-100:]
                    st.code("\n".join(lines), language="")
                else:
                    st.info("No logs yet.")
            except Exception as e:
                st.error(f"Tail failed: {e}")
    with c3:
        try:
            from modules.voice import load_settings as _load_v
            v = _load_v()
            st.json({k: v.get(k) for k in ["tts_model","voice","audio_format","chunked_tts","chunk_size"]})
        except Exception:
            st.caption("Voice settings unavailable")

    st.divider()
    st.subheader("Quick Smoke Tests")
    cc1, cc2 = st.columns(2)
    with cc1:
        if st.button("Run /calc 2*(3+4)"):
            try:
                mgr = get_skill_manager()
                out = mgr.dispatch("/calc 2*(3+4)") if mgr else None
                if out and out.get("ok"):
                    st.success(f"calc -> {out.get('result')}")
                else:
                    st.warning("calc not handled")
            except Exception as e:
                st.error(f"calc failed: {e}")
    with cc2:
        if st.button("Memory add→retrieve"):
            try:
                mem = get_memory()
                if not mem:
                    st.warning("memory disabled")
                else:
                    marker = f"SMOKE_{int(time.time())}"
                    mem.add("user", marker)
                    got = mem.retrieve(marker, k=3) or []
                    if any(marker in x for x in got):
                        st.success("memory OK")
                    else:
                        st.warning("memory retrieve empty")
            except Exception as e:
                st.error(f"memory test failed: {e}")
