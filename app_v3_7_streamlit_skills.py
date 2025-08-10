# --- Auto-Loop Controls (Kill Switch) ---
try:
    import yaml  # type: ignore
    from pathlib import Path as _Path
    _pol_path = _Path("runtime/state/auto_policy.yaml")
    _pol = {}
    if _pol_path.exists():
        try:
            _pol = yaml.safe_load(_pol_path.read_text(encoding="utf-8")) or {}
        except Exception:
            _pol = {}
    _rc = (_pol.get("runtime_controls") or {})
    _ks_current = bool(_rc.get("kill_switch", False))

    _exp = st.sidebar.expander("Auto-Loop Controls", expanded=False)
    with _exp:
        _ks_new = st.checkbox("Pause auto-improvement loop (kill switch)", value=_ks_current, help="Stops prefs/micro-edits application during loop runs.")
        if _ks_new != _ks_current:
            _rc["kill_switch"] = bool(_ks_new)
            _pol["runtime_controls"] = _rc
            try:
                _pol_path.parent.mkdir(parents=True, exist_ok=True)
                _pol_path.write_text(yaml.safe_dump(_pol, sort_keys=False, allow_unicode=True), encoding="utf-8")
                st.success(f"Kill switch updated: {'ON' if _ks_new else 'OFF'}")
            except Exception as _e:
                st.error(f"Failed to write auto_policy.yaml: {_e}")
except Exception:
    pass

# --- Components Inventory (Sidebar) ---
try:
    from pathlib import Path as _P
    import yaml  # type: ignore
    comp_path = _P("runtime/state/components.yaml")
    if comp_path.exists():
        comp_data = yaml.safe_load(comp_path.read_text(encoding="utf-8")) or {}
        comps = list(comp_data.get("components", []))
        exp = st.sidebar.expander("Components (Inventory)", expanded=False)
        with exp:
            # Quick action: validate all
            if st.button("Validate all (quick)"):
                try:
                    root = _P('.').resolve()
                    issues = []
                    for c in comps:
                        cpath = str(c.get('path',''))
                        fp = root / cpath if cpath and '*' not in cpath else None
                        if fp and not fp.exists():
                            issues.append(f"{c.get('name')}: missing path {cpath}")
                        for cfg in (c.get('config') or []):
                            cp = root / cfg
                            if not cp.exists():
                                issues.append(f"{c.get('name')}: missing config {cfg}")
                            elif cp.suffix.lower() in ('.yaml','.yml'):
                                try:
                                    _ = yaml.safe_load(cp.read_text(encoding='utf-8')) or {}
                                except Exception as e:
                                    issues.append(f"{c.get('name')}: invalid YAML {cfg}: {e}")
                        for lg in (c.get('logs') or []):
                            # Handle globs
                            if '*' in lg:
                                if not list(root.glob(lg)):
                                    issues.append(f"{c.get('name')}: no log matches {lg}")
                            else:
                                lp = root / lg
                                if not lp.exists():
                                    issues.append(f"{c.get('name')}: missing log {lg}")
                    if issues:
                        st.error("\n".join(issues))
                    else:
                        st.success("All components passed quick validation.")
                except Exception as e:
                    st.error(f"Validation failed: {e}")
            types = sorted({c.get("type", "") for c in comps})
            sel_type = st.selectbox("Filter by type", options=["(all)"] + types, index=0, key="comp_type")
            filtered = [c for c in comps if sel_type == "(all)" or c.get("type") == sel_type]
            names = [c.get("name", "") for c in filtered]
            if names:
                sel_name = st.selectbox("Component", options=names, key="comp_name")
                comp = next((c for c in filtered if c.get("name") == sel_name), {})
                st.write(f"Type: {comp.get('type','')}")
                st.write(f"Path: `{comp.get('path','')}`")
                st.write(f"Owner: {comp.get('owner','')}")
                st.write(f"Feature flag: {comp.get('feature_flag','') or '(none)'}")
                cfg = comp.get('config') or []
                logs = comp.get('logs') or []
                deps = comp.get('deps') or []
                if cfg:
                    st.write("Config:")
                    for p in cfg:
                        st.code(p, language="")
                if deps:
                    st.write("Deps:")
                    st.code(", ".join(deps), language="")
                if logs:
                    st.write("Logs:")
                    for p in logs:
                        st.code(p, language="")
                    # Tail the first log if available
                    if st.button("Tail primary log (last 200 lines)"):
                        try:
                            lp = _P(str(logs[0]))
                            if lp.exists():
                                txt = lp.read_text(encoding="utf-8", errors="ignore")
                                lines = txt.splitlines()[-200:]
                                st.text("\n".join(lines))
                            else:
                                st.warning(f"Log not found: {lp}")
                        except Exception as e:
                            st.error(f"Tail failed: {e}")
                # Per-component validation
                if st.button("Validate component"):
                    try:
                        root = _P('.').resolve()
                        problems = []
                        # path
                        cpath = comp.get('path','')
                        if cpath and '*' not in cpath:
                            fp = root / cpath
                            if not fp.exists():
                                problems.append(f"missing path {cpath}")
                        # configs
                        for cfg in cfg or []:
                            cp = root / cfg
                            if not cp.exists():
                                problems.append(f"missing config {cfg}")
                            elif cp.suffix.lower() in ('.yaml','.yml'):
                                try:
                                    _ = yaml.safe_load(cp.read_text(encoding='utf-8')) or {}
                                except Exception as e:
                                    problems.append(f"invalid YAML {cfg}: {e}")
                        # logs quick check
                        for lg in logs or []:
                            if '*' in lg:
                                if not list(root.glob(lg)):
                                    problems.append(f"no log matches {lg}")
                            else:
                                lp = root / lg
                                if not lp.exists():
                                    problems.append(f"missing log {lg}")
                        if problems:
                            st.error("; ".join(problems))
                        else:
                            st.success("Component passed validation.")
                    except Exception as e:
                        st.error(f"Validation failed: {e}")
            else:
                st.info("No components of this type.")
except Exception:
    pass

# --- Test Data (Sidebar) ---
try:
    from pathlib import Path as _TP
    td_exp = st.sidebar.expander("Test Data", expanded=False)
    with td_exp:
        root = _TP('.')
        test_root = _TP('runtime/test_data')
        if not test_root.exists():
            st.info("No test_data directory yet. Click 'Refresh test data' to create.")
        # Refresh collector
        try:
            from tools.collect_test_data import collect as _collect_test
            if st.button("Refresh test data"):
                res = _collect_test()
                st.json(res)
        except Exception:
            st.caption("Collector not available.")

        # Proposals list
        prop_dir = test_root / 'proposals'
        if prop_dir.exists():
            props = sorted(prop_dir.glob('proposal_*.md'), key=lambda p: p.stat().st_mtime, reverse=True)[:10]
            st.markdown("**Recent proposals**")
            for p in props:
                st.code(str(p), language="")
            if props and st.button("Open latest proposal (preview)"):
                try:
                    txt = props[0].read_text(encoding='utf-8', errors='ignore')
                    st.text("\n".join(txt.splitlines()[:80]))
                except Exception as e:
                    st.error(f"Read failed: {e}")
        else:
            st.caption("No proposals found.")

        # E2E runs
        e2e_dir = test_root / 'e2e_runs'
        if e2e_dir.exists():
            runs = sorted([p for p in e2e_dir.iterdir() if p.is_dir()], key=lambda p: p.stat().st_mtime, reverse=True)[:5]
            st.markdown("**Recent E2E runs**")
            for r in runs:
                st.code(str(r), language="")
            # Tail last trace
            if runs and st.button("Show last trace (tail)"):
                try:
                    tfile = runs[0] / 'trace.jsonl'
                    if tfile.exists():
                        txt = tfile.read_text(encoding='utf-8', errors='ignore')
                        st.text("\n".join(txt.splitlines()[-100:]))
                    else:
                        st.warning(f"trace.jsonl not found in {runs[0].name}")
                except Exception as e:
                    st.error(f"Trace read failed: {e}")
        else:
            st.caption("No E2E run data found.")
except Exception:
    pass

import os, sys, time, logging, importlib, base64, subprocess, signal
from dataclasses import asdict
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any, Dict, Optional, List, Tuple
import streamlit as st
from openai import OpenAI

# --- Tone Dashboard (Sidebar toggle + optional charts) ---
try:
    td_expander = st.sidebar.expander("Tone Dashboard", expanded=False)
    with td_expander:
        st.checkbox(
            "Enable tone dashboard (charts)",
            key="tone_dash_on",
            help="Shows recent tone selections and PAD/risk trends.",
        )
except Exception:
    pass

if st.session_state.get("tone_dash_on"):
    try:
        import json as _json
        from pathlib import Path as _TP
        tone_log_path = _TP("runtime/logs/tone.log")
        if tone_log_path.exists():
            rows = []
            for _line in tone_log_path.read_text(encoding="utf-8", errors="ignore").splitlines()[-300:]:
                try:
                    rows.append(_json.loads(_line))
                except Exception:
                    continue
            if rows:
                st.subheader("Tone dashboard")
                bases = [r.get("base") for r in rows if isinstance(r, dict)]
                accents = [r.get("accent") for r in rows if isinstance(r, dict)]
                intens = [r.get("intensity") for r in rows if isinstance(r, dict)]
                base_counts = {b: bases.count(b) for b in sorted({x for x in bases if x})}
                acc_counts = {a: accents.count(a) for a in sorted({x for x in accents if x})}
                c1, c2, c3 = st.columns(3)
                with c1:
                    st.write("Base counts")
                    for k, v in base_counts.items():
                        st.text(f"{k}: {v}")
                with c2:
                    st.write("Accent counts")
                    for k, v in acc_counts.items():
                        st.text(f"{k}: {v}")
                with c3:
                    st.write("Intensity (last 20)")
                    if intens:
                        st.line_chart(intens[-20:])
                st.caption("Source: runtime/logs/tone.log (latest 300 lines)")
        else:
            st.caption("No tone.log yet.")
    except Exception as _e:
        st.caption(f"Tone dashboard unavailable: {_e}")
try:
    from ava_core.mind import compute_scores, IdentityContinuityLogger, ReflectionManager
    from ava_core.mind.self_model import load_anchors as load_self_anchors, stance_block
    from ava_core.mind.reasoner import Reasoner
except Exception:
    compute_scores = None
    IdentityContinuityLogger = None
    ReflectionManager = None
    load_self_anchors = None
try:
    from ava_core.conductor import new_turn_ids, log_event
    from ava_core.contracts import Event
except Exception:
    new_turn_ids = None
    def log_event(_):
        pass
    class Event:  # type: ignore
        def __init__(self, *_, **__):
            pass

# ---------------- Logging ----------------
LOG_DIR = Path("ava_logs"); LOG_DIR.mkdir(exist_ok=True)
# Quiet root/console noise; send our app logs to rotating file only
root_logger = logging.getLogger()
root_logger.setLevel(logging.WARNING)
for h in list(root_logger.handlers):
    try:
        root_logger.removeHandler(h)
    except Exception:
        pass
class _RedactFilter(logging.Filter):
    def __init__(self, on: bool = True):
        super().__init__()
        self.on = on
    def filter(self, record: logging.LogRecord) -> bool:
        if not self.on:
            return True
        try:
            msg = record.getMessage()
            msg = msg.replace("\n", " ")
            # scrub keys/emails
            import re as _re
            msg = _re.sub(r"sk-[A-Za-z0-9]{20,}", "[REDACTED_KEY]", msg)
            msg = _re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+", "[REDACTED_EMAIL]", msg)
            # Replace formatted message and clear args to avoid "%s" formatting mismatch
            record.msg = msg
            record.args = ()
        except Exception:
            pass
        return True

_redact_filter = _RedactFilter(on=True)

file_handler = RotatingFileHandler(LOG_DIR / "run.log", maxBytes=5*1024*1024, backupCount=7, encoding="utf-8")
file_handler.setLevel(logging.INFO)
file_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
file_handler.addFilter(_redact_filter)
log = logging.getLogger("ava")
log.handlers.clear()
log.propagate = False
log.setLevel(logging.INFO)
log.addHandler(file_handler)

ENV_FLAG = LOG_DIR / ".env_reported"
def report_env():
    try:
        if ENV_FLAG.exists():
            return
        import streamlit as _st, openai as _openai
        log.info(f"Python: {sys.version}")
        log.info(f"Interpreter: {sys.executable}")
        log.info(f"streamlit={_st.__version__}, openai={_openai.__version__}")
        log.info(f"OPENAI_API_KEY present: {bool(os.getenv('OPENAI_API_KEY'))}")
        try:
            ENV_FLAG.write_text(str(time.time()), encoding="utf-8")
        except Exception:
            pass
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
st.set_page_config(page_title="AVA v3.7 — Chat + Skills", page_icon="🧩", layout="wide", initial_sidebar_state="collapsed")
# Session shorthand
ss = st.session_state

# Sidebar quick controls
with st.sidebar:
    st.markdown("### Modes")
    if "story_mode" not in ss:
        ss.story_mode = bool(os.getenv("FINALIZER_STORY_ENABLE", "false").lower() in ("1","true","yes"))
    ss.story_mode = st.toggle("Story Mode (Onboarding)", value=bool(ss.story_mode))
    if st.button("Start Story Episode"):
        ss.story_index = 0
        ss.story_mode = True
    st.caption("When Story Mode is on, AVA will render beats with chips and consent.")

    st.markdown("### Reading")
    ss.max_tts_secs = st.slider("Max TTS read time (s)", 5, 120, int(ss.get("max_tts_secs", 30)))
    ss.prefer_text_long_reads = st.checkbox("Prefer text for long reads", value=bool(ss.get("prefer_text_long_reads", True)))
    ss.news_brief_char_cap = st.number_input("News brief char cap", min_value=120, max_value=2000, value=int(ss.get("news_brief_char_cap", 320)))

    st.markdown("### News Auto‑learn")
    ss.auto_learn_news = st.toggle("Auto‑learn facts from news", value=bool(ss.get("auto_learn_news", True)))
    ss.news_daily_cap = st.number_input("Daily fact cap", min_value=0, max_value=200, value=int(ss.get("news_daily_cap", 15)))
    ss.news_min_sources = st.number_input("Min sources (politics)", min_value=1, max_value=5, value=int(ss.get("news_min_sources", 2)))
    ss.news_ttl_days = st.number_input("Fact TTL (days)", min_value=7, max_value=365, value=int(ss.get("news_ttl_days", 90)))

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
    
    /* Slide-in animations for dashboard elements */
    @keyframes slideInLeft {
        from {
            transform: translateX(-100px);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideInUp {
        from {
            transform: translateY(50px);
            opacity: 0;
        }
        to {
            transform: translateY(0);
            opacity: 1;
        }
    }
    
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
    ss.setdefault("enable_continuity", True)
    ss.setdefault("enable_reflection", True)
    ss.setdefault("_reflection_mgr", None)
    ss.setdefault("inject_anchors", True)
    ss.setdefault("_self_anchors", [])
    ss.setdefault("show_audio_controls", True)
    ss.setdefault("enable_hidden_autoplay", False)
    ss.setdefault("enable_reasoner", True)
    ss.setdefault("blend_enable", True)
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

def get_reflection_mgr():
    if ss.get("_reflection_mgr") is not None:
        return ss.get("_reflection_mgr")
    try:
        if ReflectionManager is None:
            return None
        rm = ReflectionManager()
        ss["_reflection_mgr"] = rm
        return rm
    except Exception:
        return None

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

    # One-time voice autoplay unlock (simple and visible)
    col_unlock, _ = st.columns([1, 5])
    with col_unlock:
        if st.button("Enable voice autoplay"):
            ss["audio_unlocked"] = True
            st.markdown(
                """
                <script>
                  (function(){
                    try{
                      const AC = window.AudioContext || window.webkitAudioContext;
                      if(AC){
                        const ctx = new AC();
                        ctx.resume && ctx.resume();
                        const osc = ctx.createOscillator();
                        const gain = ctx.createGain();
                        gain.gain.value = 0.00001;
                        osc.connect(gain).connect(ctx.destination);
                        osc.start();
                        osc.stop(ctx.currentTime + 0.05);
                      }
                      window._avaAudioUnlocked = true;
                      try{ localStorage.setItem('avaAudioUnlocked','1'); }catch(e){}
                    }catch(e){}
                  })();
                </script>
                """,
                unsafe_allow_html=True,
            )
    # Persist unlock across reloads
    st.markdown(
        """
        <script>
          (function(){
            try{ if(localStorage.getItem('avaAudioUnlocked')==='1'){ window._avaAudioUnlocked = true; } }catch(e){}
          })();
        </script>
        """,
        unsafe_allow_html=True,
    )

    # --- Audio Autoplay Diagnostics ---
    with st.expander("Audio Autoplay Diagnostics", expanded=False):
        # Show last TTS info if captured
        last_len = int(ss.get("_last_tts_len", 0) or 0)
        last_mime = ss.get("_last_tts_mime", "?")
        st.caption(f"last_tts_bytes={last_len} · mime={last_mime}")

        colD1, colD2 = st.columns(2)
        with colD1:
            if st.button("Render last TTS with JS player"):
                try:
                    b = ss.get("_last_tts_bytes")
                    if b:
                        import base64 as _b64
                        b64 = _b64.b64encode(b).decode("ascii")
                        _pid = f"avaDiag_{int(time.time()*1000)}"
                        _lid = f"avaDiagLog_{int(time.time()*1000)}"
                        _mime = last_mime or "audio/mp3"
                        html = (
                            """
                            <audio id=\"%PID%\" autoplay playsinline preload=\"auto\" controls style=\"\"></audio>
                            <pre id=\"%LID%\" style=\"background:#110; color:#faa; padding:6px; border:1px solid #500; border-radius:6px; max-height:160px; overflow:auto; font-size:11px;\"></pre>
                            <script>
                              (function(){
                                const el = document.getElementById('%PID%');
                                const logEl = document.getElementById('%LID%');
                                const log = (m)=>{ try{ if(logEl){ logEl.textContent += m + "\n"; logEl.scrollTop = logEl.scrollHeight; } }catch(e){} };
                                el.autoplay = true; el.src = '%SRC%'; el.load();
                                el.muted = true;
                                function kick(){ try { el.play().then(()=>{ log('play() OK'); setTimeout(()=>{ try{ el.muted = false; log('unmuted'); }catch(e){} }, 250); }).catch((err)=>{ log('play() rejected: ' + (err && (err.name||err.message))); }); } catch(e){} }
                                el.oncanplay = kick; kick();
                                el.addEventListener('play', ()=>log('event: play'));
                                el.addEventListener('playing', ()=>log('event: playing'));
                                el.addEventListener('pause', ()=>log('event: pause'));
                                el.addEventListener('ended', ()=>log('event: ended'));
                                el.addEventListener('error', (e)=>log('event: error'));
                                el.addEventListener('waiting', ()=>log('event: waiting'));
                                document.addEventListener('click', ()=>{ try { el.play().then(()=>log('user click→play OK')).catch((err)=>log('user click→play rejected: ' + (err && (err.name||err.message)))); } catch(e){} }, { once: true });
                              })();
                            </script>
                            """
                            .replace('%PID%', _pid)
                            .replace('%LID%', _lid)
                            .replace('%SRC%', f"data:{_mime};base64,{b64}")
                        )
                        st.markdown(html, unsafe_allow_html=True)
                    else:
                        st.info("No last TTS captured in this session.")
                except Exception as e:
                    st.error(f"Render failed: {e}")
        with colD2:
            if st.button("Render beep test with JS player"):
                try:
                    import math, struct, io, base64 as _b64
                    # Generate 300ms 440Hz sine WAV @16kHz mono
                    sr = 16000; dur = 0.3; freq = 440.0
                    n = int(sr * dur)
                    buf = io.BytesIO()
                    import wave as _wave
                    with _wave.open(buf, 'wb') as w:
                        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
                        for i in range(n):
                            sample = int(0.2 * 32767 * math.sin(2*math.pi*freq*i/sr))
                            w.writeframesraw(struct.pack('<h', sample))
                    wav_bytes = buf.getvalue()
                    b64 = _b64.b64encode(wav_bytes).decode('ascii')
                    _pid = f"avaBeep_{int(time.time()*1000)}"
                    _lid = f"avaBeepLog_{int(time.time()*1000)}"
                    html = (
                        """
                        <audio id=\"%PID%\" autoplay playsinline preload=\"auto\" controls style=\"\"></audio>
                        <pre id=\"%LID%\" style=\"background:#110; color:#faa; padding:6px; border:1px solid #500; border-radius:6px; max-height:160px; overflow:auto; font-size:11px;\"></pre>
                        <script>
                          (function(){
                            const el = document.getElementById('%PID%');
                            const logEl = document.getElementById('%LID%');
                            const log = (m)=>{ try{ if(logEl){ logEl.textContent += m + "\n"; logEl.scrollTop = logEl.scrollHeight; } }catch(e){} };
                            el.autoplay = true; el.src = '%SRC%'; el.load();
                            el.muted = true;
                            function kick(){ try { el.play().then(()=>{ log('play() OK'); setTimeout(()=>{ try{ el.muted = false; log('unmuted'); }catch(e){} }, 250); }).catch((err)=>{ log('play() rejected: ' + (err && (err.name||err.message))); }); } catch(e){} }
                            el.oncanplay = kick; kick();
                            el.addEventListener('play', ()=>log('event: play'));
                            el.addEventListener('playing', ()=>log('event: playing'));
                            el.addEventListener('pause', ()=>log('event: pause'));
                            el.addEventListener('ended', ()=>log('event: ended'));
                            el.addEventListener('error', (e)=>log('event: error'));
                            el.addEventListener('waiting', ()=>log('event: waiting'));
                            document.addEventListener('click', ()=>{ try { el.play().then(()=>log('user click→play OK')).catch((err)=>log('user click→play rejected: ' + (err && (err.name||err.message)))); } catch(e){} }, { once: true });
                          })();
                        </script>
                        """
                        .replace('%PID%', _pid)
                        .replace('%LID%', _lid)
                        .replace('%SRC%', f"data:audio/wav;base64,{b64}")
                    )
                    st.markdown(html, unsafe_allow_html=True)
                except Exception as e:
                    st.error(f"Beep failed: {e}")

    # Unlock button removed to simplify to Streamlit player only
    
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
        colp1, colp2 = st.columns([1,1])
        with colp1:
            ss.inject_anchors = st.checkbox("Inject anchors", value=ss.inject_anchors)
        with colp2:
            if st.button("Seed anchors to memory"):
                try:
                    if not load_self_anchors:
                        st.warning("Self-model loader unavailable")
                    else:
                        anchors = load_self_anchors()
                        ss._self_anchors = anchors
                        mem = get_memory()
                        if mem and anchors:
                            for a in anchors:
                                try:
                                    mem.collection.add(ids=[str(time.time())], documents=[a], metadatas=[{"role":"anchor","immutable":True,"tags":["core_identity","immutable"]}])
                                except Exception:
                                    pass
                        st.success(f"Seeded {len(anchors)} anchors")
                except Exception as e:
                    st.error(f"Seeding failed: {e}")

    # Windows Voice Access helper: auto-send chat after idle pause
    with st.expander("Voice Access helper (auto-send)", expanded=False):
        ss.auto_send_idle = st.checkbox("Auto-send on pause (Windows Voice Access)", value=ss.get("auto_send_idle", False))
        ss.auto_send_delay = st.slider("Idle before send (ms)", 300, 2000, int(ss.get("auto_send_delay", 800) or 800), 50)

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
            # Event: turn_started
            try:
                if new_turn_ids:
                    ss._turn_ids = new_turn_ids(ss.get("session_id") or "default")
                    log_event(Event(type="turn_started", ids=ss._turn_ids, data={"user_text": user_prompt}))
            except Exception:
                pass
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
            similar_reflections = []
            if memory:
                try:
                    retrieved = memory.retrieve(user_prompt, k=ss.recall_depth) or []
                except Exception as e:
                    log.error("Memory retrieve failed: %s", e)
                    st.toast("⚠️ Memory retrieval failed — continuing without persistence.", icon="⚠️")
                    reset_memory_handle()
                    memory = None
            try:
                rm = get_reflection_mgr()
                if rm is not None:
                    similar_reflections = rm.retrieve_similar(user_prompt, k=3) or []
            except Exception:
                similar_reflections = []

            # assemble prompt
            messages_for_api = [{"role": "system", "content": ss.persona_text}]
            # Compact stance block (identity/why/limits)
            try:
                if stance_block:
                    messages_for_api.append({"role": "system", "content": stance_block(user_prompt)})
            except Exception:
                pass
            # Optional tone blender + PolicyBundle gates
            try:
                if ss.get("blend_enable", True):
                    from ava_core.mind.style_blender import detect_and_choose
                    from ava_core.mind import safe_context
                    from ava_core.mind.affect import update_and_get_PAD
                    # Build a minimal ctx for policy
                    PAD_now = update_and_get_PAD(user_prompt, "")
                    pol = safe_context({
                        "flags": set(),
                        "mood_P": PAD_now[0],
                        "mood_A": PAD_now[1],
                        "rolling_p95_ms": float(ss.last_latency_ms or 0.0),
                        "fun_enabled": True,
                        "curiosity_enabled": True,
                    })
                    # Use neutral PAD and low risk initially; hook real PAD later
                    sel = detect_and_choose(user_text=user_prompt, reply_text="", PAD=PAD_now, risk=0.0)
                    messages_for_api.append({"role": "system", "content": sel.directive()})
            except Exception as _:
                pass
            # Inject immutable anchors (toggle)
            try:
                if ss.get("inject_anchors", True):
                    anchors = ss.get("_self_anchors") or (load_self_anchors() if load_self_anchors else [])
                    if anchors:
                        block = "\n".join(f"- {a}" for a in anchors[:20])
                        messages_for_api.append({"role": "system", "content": f"Core anchors (immutable identity):\n{block}"})
                        try:
                            try:
                                log.info(f"Injected {len(anchors[:20])} anchors into prompt")
                            except Exception:
                                pass
                        except Exception:
                            pass
            except Exception:
                pass

            if emo and getattr(emo, "enabled", False):
                messages_for_api.append({"role": "system", "content": emo.prompt_hint()})

            profile = get_profile()
            if profile and ss.inject_profile:
                facts = profile.export_for_prompt()
                if facts:
                    messages_for_api.append({"role": "system", "content": f"Known stable user profile facts:\n{facts}"})

            # Unified ask_memory scoring (minimal integration):
            ranked_snippets = []
            try:
                from modules.ask_memory import ask_memory
                cand = []
                for r in (retrieved or []):
                    cand.append({"text": r, "source_type": "recent_cache", "age_days": 0})
                ctx_m = {"candidates": cand}
                ans = ask_memory(user_prompt, ctx_m)
                ss["_last_memory_answer"] = ans
                ranked_snippets = [s.get("text", "") for s in ans.get("snippets", []) if s.get("text")]
                # news citation rule hint if applicable (handled in reply render downstream if needed)
            except Exception:
                ranked_snippets = retrieved or []
            if ranked_snippets:
                memory_block = "\n\n".join(ranked_snippets[:5])
                messages_for_api.append({"role": "system", "content": f"Relevant past memories:\n{memory_block}"})
            if similar_reflections:
                ref_block = "\n\n".join(similar_reflections[:3])
                messages_for_api.append({"role": "system", "content": f"Relevant reflections (internal learnings):\n{ref_block}"})

            messages_for_api.extend({"role": m["role"], "content": m["content"]} for m in ss.messages)

            if not client:
                raise RuntimeError("OpenAI client not initialized (missing OPENAI_API_KEY).")

            t0 = time.perf_counter()
            reply: str
            usage = {}
            # Intent-gated Reasoner: only for plan/apply/steps/admin-like asks
            lp = (user_prompt or "").lower()
            # Route onboarding intents directly to Story Mode
            try:
                _onboard_kw = ("onboarding", "story beat", "start story", "start onboarding", "run onboarding", "story mode")
                if any(k in lp for k in _onboard_kw):
                    ss.story_mode = True
                    if "story_index" not in ss:
                        ss.story_index = 0
            except Exception:
                pass
            _plan_kw = ("/plan", "plan:", "make a plan", "apply plan", "runner", "preview", "deploy", "install", "uninstall", "schedule", "task", "upgrade", "rollback", "steps")
            use_reasoner = bool(ss.get("enable_reasoner", True)) and any(k in lp for k in _plan_kw)
            if use_reasoner and 'Reasoner' in globals():
                try:
                    r = Reasoner().run(client, messages_for_api, temperature=ss.temperature)
                    reply = r.final_text
                    dt_ms = (time.perf_counter() - t0) * 1000.0
                    try:
                        if log_event and Event:
                            log_event(Event(type="reasoner_turn", ids=ss._turn_ids if getattr(ss, "_turn_ids", None) else new_turn_ids(ss.get("session_id") or "default"), data={"used": True, "keywords_hit": [k for k in _plan_kw if k in lp]}))
                    except Exception:
                        pass
                except Exception:
                    pass
            if 'reply' not in locals():
                resp = client.chat.completions.create(
                    model="gpt-4o",
                    messages=messages_for_api,
                    temperature=ss.temperature,
                )
                dt_ms = (time.perf_counter() - t0) * 1000.0
                reply = resp.choices[0].message.content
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
            # record for P80/P95
            try:
                from ava_core.mind.metrics import record_latency_ms
                record_latency_ms(dt_ms)
            except Exception:
                pass
            ss.last_memories = retrieved

            # E2E trace write (pre-render)
            try:
                if ss.get("e2e_run_dir"):
                    from ava_core.e2e.trace import write_turn
                    from pathlib import Path as _P
                    runp = _P(ss.get("e2e_run_dir"))
                    write_turn(runp, {
                        "ts": time.time(),
                        "thread_id": ss.get("session_id") or "default",
                        "turn_id": getattr(ss, "_turn_ids", None).turn_id if getattr(ss, "_turn_ids", None) else None,
                        "audit_id": getattr(ss, "_turn_ids", None).audit_id if getattr(ss, "_turn_ids", None) else None,
                        "latency_ms": float(ss.last_latency_ms or 0),
                        "llm": {"model": "gpt-4o", "temperature": ss.temperature, "usage": usage},
                        "finalizer": locals().get("choice").id if 'choice' in locals() else "EXEC_ANSWER",
                        "policy": {"mood": ss.get("PAD_now") if 'PAD_now' in globals() else None},
                        "memory": {"retrieved": len(retrieved or [])},
                    })
            except Exception:
                pass

            with st.chat_message("assistant"):
                # Optionally append a short banter line after the main reply
                try:
                    from ava_core.mind.charm import maybe_banter
                    banter = maybe_banter(user_text=user_prompt, answer_text=reply, anchors=retrieved, user_locale="en", thread_id=ss.session_id, user_salt="user")
                    if banter:
                        reply_to_show = reply + "\n\n" + banter
                    else:
                        reply_to_show = reply
                except Exception:
                    reply_to_show = reply
                _rendered = False
                # NLI-lite (fast contradiction check) on top snippets if budget allows
                try:
                    from ava_core.mind.metrics import read_p80_p95
                    p80, p95 = read_p80_p95()
                    nli_ok = p95 <= 6000
                except Exception:
                    nli_ok = False
                try:
                    if nli_ok and ranked_snippets:
                        from ava_core.mind.nli_lite import find_conflicts
                        pairs = find_conflicts(reply_to_show, ranked_snippets[:3], max_pairs=1)
                        if pairs:
                            reply_to_show += "\n\n" + "Note: potential contradiction detected; treating as unverified."
                except Exception:
                    pass
                # Finalizer selection (NEWS_BRIEF / ACTION_CHIPS / STORY_BEAT / EXEC_ANSWER)
                try:
                    from ava_core.mind.finalizer import evaluate_finalizer
                    from ava_core.story.engine import load_episode, consent_options, build_memory_entries
                    # Build minimal scope
                    ans = ss.get("_last_memory_answer") or {}
                    best = ans.get("best") or {}
                    has_news = (best.get("source_type") == "mem_news")
                    topics = [best.get("topic")] if best.get("topic") else []
                    two_sources = bool(len(best.get("sources") or []) >= 2)
                    from ava_core.mind import safe_context
                    pol = safe_context({
                        "flags": set(),
                        "mood_P": 0.0,
                        "mood_A": 0.0,
                        "rolling_p95_ms": float(ss.last_latency_ms or 0.0),
                        "fun_enabled": True,
                        "curiosity_enabled": True,
                    })
                    ui_health = {"maker_checker": "ok", "news_brief": "ok", "chips": "ok"}
                    runner_sc = {"ready": False, "blast_radius": "low", "elevation_required": False}
                    scope = {
                        "ctx": {"flags": {}, "risk": 0.0, "eta_ms": float(ss.last_latency_ms or 0.0), "app": {"known": False}},
                        "policy": {"admin": {"require_maker_checker": True}, "budget": {"selfcheck_enabled": True, "nli_enabled": True}},
                        "ui": {"health": ui_health},
                        "memory": {"has_news": has_news, "news_topics": topics, "politics_two_sources": two_sources},
                        "runner": {"preview": runner_sc},
                        "env": {
                            "PROGRESSIVE_SEND_ENABLE": False,
                            "FINALIZER_STORY_ENABLE": bool(ss.get("story_mode", False))
                        },
                    }
                    choice = evaluate_finalizer(scope)
                    if choice.id == "NEWS_BRIEF" and has_news:
                        # Freshness check: require recent sources before rendering
                        from datetime import datetime, timezone
                        def _parse_date_safe(s: str | None) -> datetime | None:
                            if not s:
                                return None
                            s = s.strip()
                            try:
                                # Try ISO first
                                return datetime.fromisoformat(s[:10]).replace(tzinfo=timezone.utc)
                            except Exception:
                                pass
                            for fmt in ("%B %d, %Y", "%b %d, %Y", "%Y-%m-%d"):
                                try:
                                    return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc)
                                except Exception:
                                    continue
                            return None
                        fresh_days = int(ss.get("news_fresh_days", 7) or 7)
                        src_dt = _parse_date_safe((ans.get("best") or {}).get("date") or (ans.get("best") or {}).get("published_date"))
                        age_days = None
                        if src_dt:
                            age_days = (datetime.now(timezone.utc) - src_dt).days
                        if age_days is None or age_days > fresh_days:
                            st.info(f"Skipping news brief: sources look stale ({(src_dt.date().isoformat() if src_dt else 'unknown date')}).")
                            _rendered = True
                        else:
                            # Render a compact brief
                            title = (best.get("title") or (best.get("text") or "").splitlines()[0] if best else "News")
                        url = best.get("url") or best.get("source_url")
                        date = best.get("date") or best.get("published_date")
                        st.markdown(f"**NEWS BRIEF:** {title}")
                        if date or url:
                            st.caption(f"{date or ''}  {url or ''}")
                        cap = int(ss.get("news_brief_char_cap", 320) or 320)
                        show_all = bool(ss.get("_show_news_details", False))
                        if not show_all and len(reply_to_show or "") > cap:
                            st.markdown((reply_to_show or "")[:cap] + "…")
                            if st.button("More details"):
                                ss["_show_news_details"] = True
                                st.experimental_rerun()
                        else:
                            st.markdown(reply_to_show)
                        _rendered = True

                        # Auto‑learn facts from the brief
                        try:
                            if bool(ss.get("auto_learn_news", True)):
                                # Gate: US politics requires multiple sources
                                politics_two_ok = bool(two_sources) if topics and ('us_politics' in topics or 'politics' in topics) else True
                                if politics_two_ok:
                                    # Extract simple atomic facts: split lines, keep short ones
                                    lines = [l.strip(" -*\t") for l in (reply_to_show or "").splitlines() if l.strip()]
                                    fact_like = []
                                    for l in lines:
                                        if l[:2].isdigit() or l[:1] in ("-", "•", "•", "*") or (len(l.split()) <= 24 and ("**" in l or ":" in l or "." in l)):
                                            fact_like.append(l.strip("- *•"))
                                    fact_like = [f for f in fact_like if len(f) >= 8][: int(ss.get("news_daily_cap", 15))]
                                    if fact_like:
                                        from modules.memory import get_or_create_collection
                                        mem = get_memory()
                                        url = best.get("url") or best.get("source_url")
                                        src_date = date or ""
                                        ttl_days = int(ss.get("news_ttl_days", 90))
                                        for f in fact_like:
                                            try:
                                                mem.collection.add(
                                                    ids=[str(time.time())+"-news"],
                                                    documents=[f],
                                                    metadatas=[{
                                                        "key": "news.fact",
                                                        "source": url,
                                                        "date": src_date,
                                                        "confidence": 0.7,
                                                        "ttl_days": ttl_days,
                                                        "topic": (topics[0] if topics else None),
                                                    }],
                                                )
                                            except Exception as _mw:
                                                log.error("News auto-learn failed: %s", _mw)
                                        st.caption(f"Saved {len(fact_like)} news facts to memory")
                        except Exception:
                            pass
                    elif choice.id == "ACTION_CHIPS":
                        colA, colB, colC = st.columns(3)
                        with colA:
                            if st.button("Run smoke tests"):
                                try:
                                    import subprocess as _sp
                                    proc = _sp.run([sys.executable, "tools/smoke_tests.py"], capture_output=True, text=True, timeout=40)
                                    out = (proc.stdout or "") + (proc.stderr or "")
                                    st.code(out or "(no output)")
                                except Exception as e:
                                    st.error(f"Smoke tests failed: {e}")
                            if st.button("Curiosity log (tail)"):
                                try:
                                    logp = Path("runtime/logs/curiosity_ledger.jsonl")
                                    if logp.exists():
                                        rows = logp.read_text(encoding="utf-8", errors="ignore").splitlines()[-12:]
                                        st.code("\n".join(rows), language="json")
                                except Exception:
                                    pass
                        with colB:
                            if st.button("Finalizer trace (tail)"):
                                try:
                                    logp = Path("runtime/logs/finalizer_trace.jsonl")
                                    if logp.exists():
                                        rows = logp.read_text(encoding="utf-8", errors="ignore").splitlines()[-12:]
                                        st.code("\n".join(rows), language="json")
                                except Exception:
                                    pass
                            if st.button("Decisions (tail)"):
                                try:
                                    logp = Path("runtime/logs/decisions.jsonl")
                                    if logp.exists():
                                        rows = logp.read_text(encoding="utf-8", errors="ignore").splitlines()[-12:]
                                        st.code("\n".join(rows), language="json")
                                except Exception:
                                    pass
                            if st.button("Fun: toggle enable"):
                                try:
                                    from ava_core.mind.charm import _load_fun as _fun_load, _save_fun as _fun_save
                                    cfg = _fun_load(); cfg["FUN_ENABLE"] = not bool(cfg.get("FUN_ENABLE", True)); _fun_save(cfg)
                                    st.success(f"FUN_ENABLE={cfg['FUN_ENABLE']}")
                                except Exception as e:
                                    st.error(f"Toggle failed: {e}")
                        with colC:
                            if st.button("Tray: start (5m)"):
                                try:
                                    py = Path(".venv311")/"Scripts"/"python.exe"
                                    exe = str(py) if py.exists() else sys.executable
                                    args = [exe, str(Path("services/tray_agent/agent.py")), "--interval-seconds", "300"]
                                    creationflags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
                                    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, creationflags=creationflags)
                                    (Path("runtime/state").mkdir(parents=True, exist_ok=True))
                                    (Path("runtime/state")/"curiosity_agent.pid").write_text(str(proc.pid), encoding="utf-8")
                                    st.success(f"Tray PID {proc.pid}")
                                except Exception as e:
                                    st.error(f"Start failed: {e}")
                            if st.button("Tray: stop"):
                                try:
                                    pidp = Path("runtime/state")/"curiosity_agent.pid"
                                    pid = int(pidp.read_text(encoding="utf-8").strip()) if pidp.exists() else None
                                    if pid and os.name == "nt":
                                        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
                                        st.success("Stopped")
                                    elif pid:
                                        os.kill(pid, signal.SIGTERM); st.success("Stopped")
                                except Exception as e:
                                    st.error(f"Stop failed: {e}")
                        _rendered = True
                        st.divider()
                        st.markdown("**Plan Controls**")
                        plan = {"id": "demo", "steps": [{"op":"noop"}], "undo_plan": [{"op":"noop_undo"}]}
                        a1, a2 = st.columns(2)
                        with a1:
                            if st.button("Apply Plan"):
                                try:
                                    from modules.runner_client import apply_plan
                                    res = apply_plan(plan)
                                    try:
                                        audit_id = getattr(ss.get('turn_ids', None), 'audit_id', '?')
                                    except Exception:
                                        audit_id = '?'
                                    log.info("Runner Apply audit_id=%s steps=%d", str(audit_id), len(plan.get('steps', [])))
                                    st.success(f"Apply ok: {res}")
                                except Exception as e:
                                    st.error(f"Apply failed: {e}")
                        with a2:
                            if st.button("Undo Plan"):
                                try:
                                    from modules.runner_client import undo_plan
                                    res = undo_plan(plan)
                                    try:
                                        audit_id = getattr(ss.get('turn_ids', None), 'audit_id', '?')
                                    except Exception:
                                        audit_id = '?'
                                    log.info("Runner Undo audit_id=%s steps=%d", str(audit_id), len(plan.get('undo_plan', [])))
                                    st.success(f"Undo ok: {res}")
                                except Exception as e:
                                    st.error(f"Undo failed: {e}")
                    elif choice.id == "STORY_BEAT":
                        # Render a single story beat (simple renderer)
                        eps = load_episode()
                        beat = eps[min(len(eps)-1, int(ss.get('story_index', 0)))] if eps else None
                        if beat:
                            st.markdown(f"### {beat.scene}")
                            choice_chip = st.radio("Choose one", beat.chips, horizontal=True) if beat.chips else None
                            free_text_val = None
                            if getattr(beat, 'allow_free_text', True):
                                free_text_val = st.text_input("Say it your way (optional)")
                            consent = st.selectbox("Consent", consent_options(), index=0)
                            col1, col2 = st.columns(2)
                            with col1:
                                if st.button("Save & Next"):
                                    store, _ = ("vault", False)
                                    if consent.startswith("Add to Vault"): store = "vault"
                                    elif consent.startswith("Add to General"): store = "general"
                                    elif consent.startswith("Just this chat"): store = "chat"
                                    if store != "skip":
                                        entries = build_memory_entries(beat, choice_chip, free_text_val)
                                        # Persist via normal memory for now (no DPAPI yet)
                                        mem = get_memory()
                                        for e in entries:
                                            try:
                                                meta = {
                                                    "source": e.get("source"),
                                                    "key": e.get("key"),
                                                    "confidence": e.get("confidence"),
                                                    "vault": {"enabled": store=="vault", "encrypted": False, "access_tag": "private"}
                                                }
                                                mem.collection.add(ids=[str(time.time())], documents=[str(e.get("value"))], metadatas=[meta])
                                            except Exception as _me:
                                                log.error("Story memory write failed: %s", _me)
                                        ss['story_index'] = int(ss.get('story_index', 0)) + 1
                                        st.experimental_rerun()
                            with col2:
                                st.caption("Private Mode by default. You can Undo in Summary at the end (coming next).")
                        else:
                            st.info("Story complete.")
                            ss['story_index'] = 0
                        _rendered = True
                    else:
                        st.markdown(reply_to_show)
                        _rendered = True
                except Exception:
                    st.markdown(reply_to_show)
                    _rendered = True
                # If best memory snippet requires date+source, append citation when available
                try:
                    ans = ss.get("_last_memory_answer") or {}
                    best = ans.get("best") or {}
                    if best.get("require_date_source"):
                        url = best.get("url") or best.get("source_url")
                        date = best.get("date") or best.get("published_date")
                        if url or date:
                            cite = "\n\n" + f"Source: {url or ''} {('(' + date + ')') if date else ''}"
                            reply_to_show += cite
                        else:
                            reply_to_show += "\n\n" + "Note: citation required (date + source link). Treating as unverified."
                except Exception:
                    pass
                if not _rendered:
                    st.markdown(reply_to_show)
                # If voice auto-play is enabled, synthesize and auto-play audio for the reply
                try:
                    from modules.voice import load_settings, synthesize_tts, synthesize_tts_chunks, guess_audio_mime
                    vs = load_settings()
                    # Force single-shot TTS for replies (bypass chunked playback for reliability)
                    try:
                        vs["chunked_tts"] = False
                    except Exception:
                        pass
                    # TTS gating for long reads (with one-click override)
                    words = len((reply or "").split())
                    est_secs = words / 2.5 if words else 0.0
                    force_once = bool(ss.get("_force_tts_once", False))
                    allow_tts = True
                    if bool(ss.get("prefer_text_long_reads", True)) and est_secs > float(ss.get("max_tts_secs", 30) or 30):
                        allow_tts = False
                        if st.button("Read aloud (long)"):
                            ss["_force_tts_once"] = True
                            st.experimental_rerun()
                    if force_once:
                        allow_tts = True
                    # Simplify: always allow TTS when available; remove JS autoplay paths
                    force_autoplay = False
                    allow_tts = True
                    if client is not None and allow_tts:
                        if False:
                            pass
                        else:
                            audio_bytes = synthesize_tts(client, reply, vs)
                            mime = guess_audio_mime(audio_bytes)
                            # Mini HTML5 audio (primary) with visible controls and unmuted autoplay
                            try:
                                import base64 as _b64
                                b64 = _b64.b64encode(audio_bytes).decode("ascii")
                                # Use the actual mime (e.g., audio/mpeg) exactly as in the working test app
                                data_mime = mime
                                _aid = f"avaAuto_{int(time.time()*1000)}"
                                html = (
                                    """
                                    <audio id=\"%ID%\" autoplay playsinline preload=\"auto\" controls style=\"display:block; width: 320px; margin-top: 4px;\">
                                      <source src=\"%SRC%\" type=\"%MIME%\">
                                    </audio>
                                    <script>
                                      (function(){
                                        const el = document.getElementById('%ID%');
                                        if(!el) return;
                                        // Not muted
                                        el.autoplay = true; try{ el.muted=false; el.defaultMuted=false; }catch(e){};
                                        // Robust unmute helper
                                        const ensureUnmuted = ()=>{ try{ el.muted=false; try{ el.defaultMuted=false; }catch(e){}; el.volume=1.0; try{ el.removeAttribute('muted'); }catch(e){}; try{ el.dispatchEvent(new Event('volumechange')); }catch(e){} }catch(e){} };
                                        const kick = ()=>{ try{ el.play().then(()=>{ setTimeout(ensureUnmuted,150); }).catch(()=>{}); }catch(e){} };
                                        el.oncanplay = kick;
                                        el.addEventListener('playing', ensureUnmuted);
                                        kick();
                                        // One-time user gesture fallback
                                        document.addEventListener('click', ()=>{ ensureUnmuted(); try{ el.play().catch(()=>{}); }catch(e){} }, { once:true });
                                        // Retry unmute in case browser flips it back
                                        setTimeout(ensureUnmuted, 200);
                                        setTimeout(ensureUnmuted, 600);
                                      })();
                                    </script>
                                    """
                                    .replace('%ID%', _aid)
                                    .replace('%SRC%', f"data:{data_mime};base64,{b64}")
                                    .replace('%MIME%', data_mime)
                                )
                                st.markdown(html, unsafe_allow_html=True)
                            except Exception:
                                pass
                            # Capture last TTS for diagnostics
                            try:
                                ss["_last_tts_bytes"] = audio_bytes
                                ss["_last_tts_mime"] = mime
                                ss["_last_tts_len"] = len(audio_bytes)
                            except Exception:
                                pass
                            st.caption(f"TTS: single via Streamlit")
                except Exception as _e:
                    log.error("Voice playback failed: %s", _e)
                finally:
                    try:
                        st.caption(f"Autoplay debug → allow_tts={allow_tts} force_autoplay={force_autoplay} est_secs={est_secs:.1f} prefer_text_long_reads={bool(ss.get('prefer_text_long_reads', True))} max_tts_secs={int(ss.get('max_tts_secs',30))}")
                    except Exception:
                        pass
                    if ss.get("_force_tts_once"):
                        try:
                            del ss["_force_tts_once"]
                        except Exception:
                            pass
            ss.messages.append({"role": "assistant", "content": reply})
            try:
                if getattr(ss, "_turn_ids", None):
                    log_event(Event(type="turn_finished", ids=ss._turn_ids, data={"latency_ms": float(ss.last_latency_ms or 0), "finalizer": choice.id if 'choice' in locals() else 'EXEC_ANSWER'}))
            except Exception:
                pass

            if emo:
                emo.update_from_ai(reply)
                save_emotions()

            if memory:
                try:
                    memory.add("assistant", reply)
                except Exception as e:
                    log.error("Memory add (assistant) failed: %s", e)

            # Phase 1: continuity scoring + logging
            try:
                if compute_scores and ss.get("enable_continuity", True):
                    scores = compute_scores(user_prompt, reply, ss.last_memories or [])
                    try:
                        scores.latency_ms = float(ss.last_latency_ms or 0)
                    except Exception:
                        pass
                    if IdentityContinuityLogger:
                        IdentityContinuityLogger().log(scores, {
                            "user_text": user_prompt,
                            "assistant_text": reply,
                            "retrieved_count": len(ss.last_memories or []),
                        })
            except Exception:
                pass

            # Phase 1: reflection generation (budgeted)
            try:
                if ss.get("enable_reflection", True):
                    rm = get_reflection_mgr()
                    if rm is not None:
                        text_ref = rm.make_reflection(user_prompt, reply)
                        rm.save_reflection(text_ref, {"source": "reflection", "weight": 0.75})
            except Exception:
                pass

        except Exception as e:
            log.exception("Top-level chat handler crashed")
            st.error("Unexpected error in chat handler. See ava_logs\\run.log for details.")
            st.exception(e)

    # Inject small JS helper to auto-send chat on idle pause for Windows Voice Access
    if ss.get("auto_send_idle"):
        delay = int(ss.get("auto_send_delay", 800) or 800)
        js = """
        <script>
        (function(){
          const DELAY=%d;
          window._avaAutoSendEnabled = true;
          if(window._avaAutoSendHook) return;
          window._avaAutoSendHook = true;
          function findBox(){
            var el = document.querySelector('[data-testid=\"stChatInput\"] textarea');
            if(el) return el;
            var edits = document.querySelectorAll('[contenteditable=\"true\"][role=\"textbox\"]');
            if(edits.length) return edits[edits.length-1];
            var areas = document.querySelectorAll('textarea');
            for(const a of areas){ var ph=a.getAttribute('placeholder')||''; if(ph.indexOf('Talk to AVA')>=0) return a; }
            return null;
          }
          function submitBox(t){
            var form = t.closest('form');
            if(form && form.requestSubmit){ form.requestSubmit(); return; }
            if(form){ var btn=form.querySelector('button[type=submit]'); if(btn){ btn.click(); return; } }
            t.dispatchEvent(new KeyboardEvent('keydown', {key:'Enter', code:'Enter', bubbles:true}));
            t.dispatchEvent(new KeyboardEvent('keyup', {key:'Enter', code:'Enter', bubbles:true}));
          }
          function attach(){
            var t = findBox();
            if(!t){ setTimeout(attach, 700); return; }
            var timer=null;
            t.addEventListener('input', function(){
              if(!window._avaAutoSendEnabled) return;
              if(timer) clearTimeout(timer);
              timer = setTimeout(function(){
                if(!window._avaAutoSendEnabled) return;
                if(!t.value) return;
                submitBox(t);
              }, DELAY);
            });
          }
          attach();
        })();
        </script>
        """ % delay
        st.markdown(js, unsafe_allow_html=True)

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
        # Process VAD segments + live meter with short refresh loop
        if webrtc_ctx and webrtc_ctx.audio_processor:
            proc = webrtc_ctx.audio_processor
            meter_ph = st.empty()
            info_ph = st.empty()
            out_ph = st.empty()
            with st.expander("VAD tuning", expanded=False):
                col1, col2, col3 = st.columns(3)
                vad_mode = col1.slider("Aggressiveness (0=soft,3=aggr)", 0, 3, 2)
                min_voice = col2.slider("Min voice (ms)", 60, 1000, 250, 10)
                end_sil = col3.slider("End silence (ms)", 120, 1000, 350, 10)
                if st.button("Apply VAD params"):
                    try:
                        proc.set_params(vad_mode=vad_mode, min_voice_ms=min_voice, end_silence_ms=end_sil)
                        st.success("Applied")
                    except Exception as _:
                        st.warning("Param set failed")
            with st.expander("Capture options", expanded=False):
                save_segments = st.toggle("Save raw captures", value=True)
                st.caption("Files will be written to data/audio/captured")

            playing = bool(getattr(webrtc_ctx.state, 'playing', False))
            loops = 0
            # 10s refresh loop while listening
            while playing and loops < 50:
                loops += 1
                lvl = float(getattr(proc, "level", 0.0) or 0.0)
                state = getattr(proc, 'state', 'idle') or 'idle'
                frames = int(getattr(proc, 'frames_seen', 0) or 0)
                last_err = getattr(proc, 'last_error', None)
                info_ph.caption(f"Listening: {playing} | Mic level: {lvl:.2f} | State: {state} | Frames: {frames}")
                meter_ph.progress(min(max(lvl, 0.0), 1.0))
                if last_err:
                    info_ph.caption(f"Audio error: {last_err}")

                # Auto-unduck window expiry
                if ss.get("duck_until") and time.time() > ss.get("duck_until"):
                    try:
                        proc.set_ducking(False)
                    except Exception:
                        pass
                    ss["duck_until"] = None

                # Segment ready?
                if getattr(proc, "segment_ready", False) and getattr(proc, "segment_bytes", None):
                    try:
                        seg = proc.segment_bytes
                        proc.clear_segment()
                        # ensure WAV wrap
                        try:
                            from modules.realtime_voice import pcm16_to_wav_bytes
                            wav = pcm16_to_wav_bytes(seg, 16000)
                            # save a debug copy
                            try:
                                from pathlib import Path
                                dbg = Path("data/audio/captured"); dbg.mkdir(parents=True, exist_ok=True)
                                with open(dbg / f"handsfree_{int(time.time())}.wav", "wb") as f:
                                    f.write(wav)
                            except Exception:
                                pass
                            text = transcribe_audio(client, wav, filename="handsfree.wav", settings=settings)
                        except Exception:
                            text = transcribe_audio(client, seg, filename="handsfree.wav", settings=settings)
                        out_ph.success(f"You said: {text}")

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
                        out_ph.info(f"AVA: {reply_text}")

                        # Duck mic during playback to avoid feedback
                        try:
                            proc.set_ducking(True)
                        except Exception:
                            pass
                        est_sec = max(1.5, len(reply_text) / 13.0)
                        ss["duck_until"] = time.time() + est_sec

                        audio_bytes = synthesize_tts(client, reply_text, settings)
                        from modules.voice import guess_audio_mime
                        # Force play via hidden HTML5 audio to avoid Streamlit buffering quirks
                        try:
                            import base64 as _b64
                            mime = guess_audio_mime(audio_bytes)
                            b64 = _b64.b64encode(audio_bytes).decode('ascii')
                            src = f"data:{mime};base64,{b64}"
                            _pid = f"avaPlayer_{int(time.time()*1000)}"
                            out_ph.markdown(f"""
                            <audio id='{_pid}' autoplay playsinline preload='auto' controls style='display:none'></audio>
                            <script>
                              (function(){{
                                const el = document.getElementById('{_pid}');
                                el.autoplay = true; el.src = '{src}'; el.load();
                                function kick(){{ try {{ el.play().catch(()=>{{}}); }} catch(e){{}} }}
                                el.oncanplay = kick; kick();
                              }})();
                            </script>
                            """, unsafe_allow_html=True)
                        except Exception:
                            out_ph.audio(audio_bytes, format=guess_audio_mime(audio_bytes))
                        try:
                            proc.keep_listening = True
                        except Exception:
                            pass
                    except Exception as e:
                        out_ph.error(f"Hands‑free failed: {e}")

                time.sleep(0.2)
                playing = bool(getattr(webrtc_ctx.state, 'playing', False))

            # keep page updating while still listening
            if playing:
                st.experimental_rerun()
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
        st.markdown("**Recent Writes (tail)**")
        try:
            # naive tail: show last 12 assistant/user messages stored (from current collection)
            cur = get_memory()
            data = cur.collection.get(include=["ids","documents","metadatas"]) if cur else {}
            ids = data.get("ids") or []
            docs = data.get("documents") or []
            metas = data.get("metadatas") or []
            if ids and isinstance(ids[0], list):
                ids, docs, metas = ids[0], docs[0], metas[0]
            tail_n = 12
            rows = []
            for i in range(max(0, len(ids)-tail_n), len(ids)):
                meta = metas[i] if i < len(metas) else {}
                key = meta.get("key") if isinstance(meta, dict) else None
                src = meta.get("source") if isinstance(meta, dict) else None
                role = meta.get("role") if isinstance(meta, dict) else None
                rows.append({
                    "id": ids[i],
                    "role": role,
                    "key": key,
                    "source": src,
                    "value": (docs[i] if i < len(docs) else "")[:160]
                })
            st.code("\n".join([str(r) for r in rows]) or "(no rows)")
        except Exception as e:
            st.caption(f"Tail unavailable: {e}")
        st.markdown("**Collections**")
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
    st.subheader("E2E Trace")
    if "e2e_run_dir" not in ss:
        ss.e2e_run_dir = ""
    c1, c2 = st.columns([1,1])
    with c1:
        if st.button("Start E2E Run"):
            try:
                from ava_core.e2e.trace import ensure_run
                run_path = ensure_run()
                ss.e2e_run_dir = str(run_path)
                st.success(f"E2E run started: {ss.e2e_run_dir}")
            except Exception as e:
                st.error(f"Start failed: {e}")
    with c2:
        if st.button("Stop E2E Run"):
            ss.e2e_run_dir = ""
            st.info("E2E run stopped")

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
        try:
            from ava_core.mind.metrics import read_p80_p95
            p80, p95 = read_p80_p95()
            st.caption(f"Latency (recent): P80={int(p80)}ms  P95={int(p95)}ms")
            if p95 > 6000:
                st.error("Degrade: high P95 detected (>6000ms)")
        except Exception:
            pass

    st.divider()
    st.subheader("Identity Continuity & Reflection")
    colA, colB = st.columns([1,1])
    with colA:
        ss.enable_continuity = st.toggle("Enable continuity metrics", value=ss.get("enable_continuity", True))
        ss.enable_reflection = st.toggle("Enable reflection saving", value=ss.get("enable_reflection", True))
        ss.enable_reasoner = st.toggle("Enable Maker–Checker (Reasoner)", value=ss.get("enable_reasoner", True))
        ss.blend_enable = st.toggle("Enable Tone Blender", value=ss.get("blend_enable", True))
        ss.show_audio_controls = st.toggle("Show audio controls for TTS", value=ss.get("show_audio_controls", False))
    with colB:
        st.caption("Logs → runtime/logs/identity_continuity.jsonl (rotating)")
        # Show last anchor injection count found in run.log
        try:
            log_path = Path("ava_logs") / "run.log"
            inj = ""
            if log_path.exists():
                lines = log_path.read_text(encoding="utf-8", errors="ignore").splitlines()
                for line in reversed(lines):
                    if "Injected" in line and "anchors into prompt" in line:
                        inj = line
                        break
            if inj:
                st.caption(inj)
        except Exception:
            pass

    # Show last 10 continuity rows if file exists
    try:
        log_path = Path("runtime/logs/identity_continuity.jsonl")
        if log_path.exists() and st.button("Show last 10 continuity rows"):
            rows = log_path.read_text(encoding="utf-8", errors="ignore").splitlines()[-10:]
            st.code("\n".join(rows), language="json")
    except Exception as e:
        st.warning(f"Continuity log read failed: {e}")

    st.divider()
    st.subheader("Decision System")
    try:
        from ava_core.mind.decision_system import decide as _decide
        cold1, cold2 = st.columns([2,1])
        with cold1:
            test_cmd = st.text_input("/decide <command>", value="greet")
        with cold2:
            if st.button("Run /decide"):
                out = _decide(test_cmd)
                st.json(out)
        # Tail last 5 decisions
        try:
            logp = Path("runtime/logs/decisions.jsonl")
            if logp.exists():
                rows = logp.read_text(encoding="utf-8", errors="ignore").splitlines()[-5:]
                st.code("\n".join(rows), language="json")
        except Exception:
            pass
    except Exception as e:
        st.caption(f"Decision system unavailable: {e}")

    st.divider()
    st.subheader("Runner Preview (Maker–Checker)")
    try:
        from modules.runner_client import preview_plan, PlanPreview
        plan_json = st.text_area("Plan JSON", value='{"steps":[{"driver":"files","action":"write","args":{"path":"README.md"}}]}', height=120)
        if st.button("Preview plan"):
            try:
                import json as _json
                plan = _json.loads(plan_json)
                pv = preview_plan(plan)
                st.json({
                    "steps": pv.steps,
                    "blast_radius": pv.blast_radius,
                    "diffs": pv.diffs,
                    "elevation_required": pv.elevation_required,
                    "consent": pv.consent,
                    "est_duration_ms": pv.est_duration_ms,
                })
                if pv.elevation_required:
                    st.error("Apply disabled: elevation required")
            except Exception as e:
                st.error(f"Preview failed: {e}")
    except Exception as e:
        st.caption(f"Runner client unavailable: {e}")
    st.subheader("PolicyBundle (sample)")
    try:
        from ava_core.mind import safe_context
        ctx = {
            "flags": set(),
            "mood_P": 0.0,
            "mood_A": 0.0,
            "rolling_p95_ms": float(ss.last_latency_ms or 0.0),
            "fun_enabled": True,
            "curiosity_enabled": True,
        }
        pb = safe_context(ctx)
        st.json({
            "banter": pb.banter.__dict__,
            "nudge": pb.nudge.__dict__,
            "toast": pb.toast.__dict__,
            "admin": pb.admin.__dict__,
            "budget": pb.budget.__dict__,
        })
    except Exception as e:
        st.caption(f"Policy unavailable: {e}")

    # Events breakdown by finalizer
    try:
        from pathlib import Path as _P
        import json as _json
        fp = _P("runtime/logs/finalizer_trace.jsonl")
        if fp.exists():
            counts = {}
            for line in fp.read_text(encoding="utf-8", errors="ignore").splitlines()[-200:]:
                try:
                    obj = _json.loads(line)
                    f = obj.get("finalizer")
                    if f:
                        counts[f] = counts.get(f, 0) + 1
                except Exception:
                    pass
            st.subheader("Events breakdown (finalizers)")
            st.json(counts or {"(no data)": 0})
    except Exception:
        pass

    st.divider()
    st.subheader("Finalizer Selector")
    try:
        from ava_core.mind.finalizer import evaluate_finalizer
        clar = st.toggle("Force clarifier flag", value=False)
        if st.button("Evaluate finalizer"):
            ctx = {"flags": {"clarifier": clar}}
            choice = evaluate_finalizer(ctx)
            st.json({"finalizer": choice.id, "reason": choice.reason})
            try:
                from pathlib import Path as _P
                trace = _P("runtime/logs/finalizer_trace.jsonl")
                if trace.exists():
                    rows = trace.read_text(encoding="utf-8", errors="ignore").splitlines()[-5:]
                    st.code("\n".join(rows), language="json")
            except Exception:
                pass
    except Exception as e:
        st.caption(f"Finalizer evaluator unavailable: {e}")

    st.divider()
    st.subheader("Quick Smoke Tests")

    st.divider()
    st.subheader("Prefs Live‑Reload")
    try:
        from ava_core.mind.prefs import PrefsManager
        if "_prefs_mgr" not in ss:
            ss._prefs_mgr = None
        status_ph = st.empty()

        def _apply_prefs(prefs: dict, version: str) -> None:
            # Consumers: style_blender (tone), charm (fun), curiosity
            try:
                from ava_core.mind.style_blender import save_prefs
                if isinstance(prefs, dict) and prefs:
                    save_prefs(prefs)
            except Exception:
                pass
            # Forward fun.* subtree to fun.yaml if present
            try:
                from ava_core.mind.charm import _save_fun as save_fun
                fun_block = prefs.get("fun") or prefs.get("FUN")
                if isinstance(fun_block, dict) and fun_block:
                    save_fun(fun_block)
            except Exception:
                pass
            # Forward curiosity.* subtree to curiosity.yaml
            try:
                import yaml
                from pathlib import Path as _P
                cur = prefs.get("curiosity")
                if isinstance(cur, dict):
                    path = _P("runtime/state/curiosity.yaml")
                    path.write_text(yaml.safe_dump(cur, sort_keys=False), encoding="utf-8")
            except Exception:
                pass
            status_ph.info(f"prefs.changed → {version}")

        colpm1, colpm2 = st.columns([1,1])
        if colpm1.button("Start watcher"):
            try:
                if ss._prefs_mgr is None:
                    ss._prefs_mgr = PrefsManager(_apply_prefs, debounce_ms=150)
                ss._prefs_mgr.start()
                st.success("Prefs watcher started")
            except Exception as e:
                st.error(f"Start failed: {e}")
        if colpm2.button("Stop watcher"):
            try:
                if ss._prefs_mgr:
                    ss._prefs_mgr.stop()
                    st.success("Prefs watcher stopped")
            except Exception as e:
                st.error(f"Stop failed: {e}")
        st.caption("Edit `runtime/state/prefs.yaml` to trigger live‑reload. Changes apply next turn.")
        # Quick empathy/terse tuning
        try:
            from ava_core.mind.style_blender import load_prefs as _load_prefs, save_prefs as _save_prefs
            tp = _load_prefs()
            st.write("")
            st.markdown("**Tone tuning** (applies to prefs.yaml):")
            c1, c2 = st.columns(2)
            with c1:
                emp = st.slider("Empathy bias", min_value=0.5, max_value=1.5, value=float(tp.get("tone_bias",{}).get("empathetic",1.0)), step=0.05)
                trs = st.slider("Terse bias", min_value=0.5, max_value=1.5, value=float(tp.get("tone_bias",{}).get("terse",1.0)), step=0.05)
            with c2:
                istep = st.slider("Intensity step max", min_value=1, max_value=3, value=int(tp.get("tone_profile",{}).get("intensity_step_max",2)))
            if st.button("Apply tone tuning"):
                tp.setdefault("tone_bias",{})
                tp["tone_bias"]["empathetic"] = float(emp)
                tp["tone_bias"]["terse"] = float(trs)
                tp.setdefault("tone_profile",{})
                tp["tone_profile"]["intensity_step_max"] = int(istep)
                _save_prefs(tp)
                st.success("Tone tuning saved; takes effect next turn.")
        except Exception:
            pass
    except Exception as e:
        st.caption(f"Prefs panel unavailable: {e}")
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

    st.divider()
    st.subheader("Nightly Reflection Merge")
    colm1, colm2 = st.columns([1,2])
    with colm1:
        if st.button("Run merge now"):
            try:
                # Import and run the merge directly
                import importlib.util
                from pathlib import Path as _Path
                mod_path = _Path("tools/nightly_reflection_merge.py").resolve()
                spec = importlib.util.spec_from_file_location("nightly_reflection_merge", str(mod_path))
                if spec and spec.loader:
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)  # type: ignore
                    kept = mod.merge_and_age() if hasattr(mod, "merge_and_age") else None
                    st.success(f"Merge ran. kept={kept}")
                else:
                    st.warning("Could not import merge script.")
            except Exception as e:
                st.error(f"Merge failed: {e}")
    with colm2:
        try:
            from pathlib import Path as _P
            logp = _P("runtime/logs/reflection_merge.log")
            if logp.exists():
                rows = logp.read_text(encoding="utf-8", errors="ignore").splitlines()[-10:]
                st.code("\n".join(rows), language="")
            else:
                st.caption("No merge log yet.")
        except Exception:
            pass

    st.divider()
    st.subheader("Charm Pack (Fun)")
    try:
        try:
            from ava_core.mind.charm import _load_fun as _fun_load, _save_fun as _fun_save
        except Exception as _e:
            _fun_load = None; _fun_save = None
        if _fun_load is None:
            st.caption("Charm module unavailable")
        else:
            cfg = _fun_load()
            colf1, colf2 = st.columns([1,1])
            with colf1:
                cfg["FUN_ENABLE"] = st.toggle("Enable banter", value=bool(cfg.get("FUN_ENABLE", True)))
                cfg["FUN_ALLOW_SARCASM"] = st.toggle("Sarcasm (experimental)", value=bool(cfg.get("FUN_ALLOW_SARCASM", True)))
                cfg["FUN_RELEVANCE_GATE"] = st.toggle("Relevance gate", value=bool(cfg.get("FUN_RELEVANCE_GATE", True)))
                cfg["FUN_LOCALE_SAFETY"] = st.toggle("Locale softening", value=bool(cfg.get("FUN_LOCALE_SAFETY", True)))
            with colf2:
                cfg["FUN_RELEVANCE_MIN_JACCARD"] = st.slider("Min Jaccard", 0.0, 0.6, float(cfg.get("FUN_RELEVANCE_MIN_JACCARD", 0.2)), 0.01)
                cfg["FUN_TEMPLATE_COOLDOWN"] = int(st.number_input("Template cooldown", min_value=0, max_value=50, value=int(cfg.get("FUN_TEMPLATE_COOLDOWN", 10))))
                cfg["FUN_SHADOW_MODE"] = st.toggle("Shadow mode", value=bool(cfg.get("FUN_SHADOW_MODE", True)))
                cfg["FUN_SHADOW_RATE"] = st.slider("Shadow rate", 0.0, 1.0, float(cfg.get("FUN_SHADOW_RATE", 0.5)), 0.05)
            if st.button("Save Fun settings"):
                try:
                    _fun_save(cfg)
                    st.success("Saved fun.yaml")
                except Exception as e:
                    st.error(f"Save failed: {e}")
            # Tail fun log
            try:
                from pathlib import Path as _Pf
                flog = _Pf("runtime/logs/fun.log")
                if flog.exists():
                    st.caption("fun.log (tail 10)")
                    rows = flog.read_text(encoding="utf-8", errors="ignore").splitlines()[-10:]
                    st.code("\n".join(rows), language="json")
            except Exception:
                pass
    except Exception as e:
        st.caption(f"Charm panel unavailable: {e}")

    st.divider()
    st.subheader("Curiosity Pack")
    try:
        try:
            from ava_core.mind.curiosity import CuriosityEngine, CuriosityConfig, load_tastes, save_tastes, set_topic_muted
        except Exception as _e:
            CuriosityEngine = None
        if CuriosityEngine is None:
            st.caption("Curiosity module unavailable")
        else:
            # Controls
            colc1, colc2 = st.columns([1,1])
            # We keep enable only in-session for now; persist via tastes.yaml if needed
            if "curiosity_enable" not in ss:
                ss.curiosity_enable = True
            with colc1:
                ss.curiosity_enable = st.toggle("Enable curiosity", value=bool(ss.get("curiosity_enable", True)))
                min_gap = st.slider("Min gap (minutes)", 5, 120, 30, 5)
                daily_budget = st.slider("Daily budget", 0, 20, 8, 1)
            with colc2:
                per_topic_cooldown = st.slider("Per-topic cooldown (hours)", 0, 12, 3, 1)
                st.caption("Mood gate: P ≥ -0.1 and A ≤ 0.6 (fixed)")
                tastes = load_tastes()
                st.json({"tastes": tastes})
                # Quick mute/unmute UI for politics
                if st.button("Mute US politics"):
                    set_topic_muted("us_politics", True)
                    st.success("Muted us_politics")
                if st.button("Unmute US politics"):
                    set_topic_muted("us_politics", False)
                    st.success("Unmuted us_politics")

            cfg = CuriosityConfig(
                enable=bool(ss.curiosity_enable),
                daily_budget=int(daily_budget),
                min_gap_minutes=int(min_gap),
                per_topic_cooldown_hours=int(per_topic_cooldown),
            )
            eng = CuriosityEngine(cfg)
            coltc1, coltc2 = st.columns([1,1])
            with coltc1:
                if st.button("Fire test ping (neutral mood)"):
                    payload = eng.maybe_ping(PAD=(0.0, 0.0, 1.0), context="idle")
                    if payload:
                        st.success("Ping candidate built")
                        st.json(payload)
                    else:
                        st.warning("No ping (gates/budget/cooldowns)")
            with coltc2:
                stats = eng.stats_today()
                st.caption("Today stats")
                st.json(stats)

            st.markdown("---")
            st.markdown("**Tray Agent Controls**")
            colta1, colta2, colta3 = st.columns([1,1,1])

            def _agent_pid_path():
                return Path("runtime/state/curiosity_agent.pid")

            def _read_pid():
                try:
                    p = _agent_pid_path()
                    if p.exists():
                        return int(p.read_text(encoding="utf-8").strip())
                except Exception:
                    return None
                return None

            def _is_running(pid: int) -> bool:
                try:
                    # On Windows, os.kill(pid, 0) raises OSError if not running
                    os.kill(pid, 0)
                    return True
                except Exception:
                    return False

            def _start_agent(interval_s: int = 300):
                py = Path(".venv311/\Scripts/python.exe")
                exe = str(py) if py.exists() else sys.executable
                script = str(Path("services/tray_agent/agent.py"))
                args = [exe, script, "--interval-seconds", str(interval_s)]
                try:
                    # Detach on Windows
                    creationflags = 0
                    if os.name == "nt":
                        creationflags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
                    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, creationflags=creationflags)
                    _agent_pid_path().parent.mkdir(parents=True, exist_ok=True)
                    _agent_pid_path().write_text(str(proc.pid), encoding="utf-8")
                    return proc.pid
                except Exception as e:
                    st.error(f"Start failed: {e}")
                    return None

            def _stop_agent():
                pid = _read_pid()
                if not pid:
                    st.info("No PID recorded.")
                    return False
                try:
                    if os.name == "nt":
                        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
                    else:
                        os.kill(pid, signal.SIGTERM)
                    try:
                        _agent_pid_path().unlink(missing_ok=True)
                    except Exception:
                        pass
                    return True
                except Exception as e:
                    st.error(f"Stop failed: {e}")
                    return False

            with colta1:
                if st.button("Start tray (5 min)"):
                    pid = _start_agent(300)
                    if pid:
                        st.success(f"Started tray agent PID {pid}")
            with colta2:
                if st.button("Snooze 1h"):
                    py = Path(".venv311/\Scripts/python.exe")
                    exe = str(py) if py.exists() else sys.executable
                    script = str(Path("services/tray_agent/agent.py"))
                    try:
                        subprocess.run([exe, script, "--snooze-1h"], capture_output=True)
                        st.success("Snoozed curiosity for 1 hour")
                    except Exception as e:
                        st.error(f"Snooze failed: {e}")
            with colta3:
                if st.button("Stop tray"):
                    if _stop_agent():
                        st.success("Stopped tray agent")
            pid = _read_pid()
            if pid and _is_running(pid):
                st.caption(f"Tray status: running (PID {pid})")
            else:
                st.caption("Tray status: not running")

            with st.expander("Ledger tail (last 5)", expanded=False):
                try:
                    logp = Path("runtime/logs/curiosity_ledger.jsonl")
                    if logp.exists():
                        rows = logp.read_text(encoding="utf-8", errors="ignore").splitlines()[-5:]
                        st.code("\n".join(rows), language="json")
                    else:
                        st.caption("No ledger yet.")
                except Exception as e:
                    st.caption(f"Ledger read failed: {e}")

            with st.expander("Autostart at logon (Scheduled Task)", expanded=False):
                def _task_exists():
                    try:
                        r = subprocess.run(["schtasks", "/Query", "/TN", "AVA_Curiosity_Tray"], capture_output=True, text=True)
                        return r.returncode == 0
                    except Exception:
                        return False
                def _task_status():
                    try:
                        r = subprocess.run(["schtasks", "/Query", "/TN", "AVA_Curiosity_Tray", "/FO", "LIST", "/V"], capture_output=True, text=True)
                        return r.stdout.strip() or r.stderr.strip()
                    except Exception as e:
                        return f"status failed: {e}"
                colb1, colb2, colb3, colb4 = st.columns([1,1,1,2])
                if colb1.button("Query status"):
                    st.code(_task_status())
                if colb2.button("Start now"):
                    try:
                        subprocess.run(["schtasks", "/Run", "/TN", "AVA_Curiosity_Tray"], capture_output=True, text=True)
                        st.success("Started task")
                    except Exception as e:
                        st.error(f"Start failed: {e}")
                if colb3.button("Remove task"):
                    try:
                        subprocess.run(["schtasks", "/Delete", "/TN", "AVA_Curiosity_Tray", "/F"], capture_output=True, text=True)
                        st.success("Removed task")
                    except Exception as e:
                        st.error(f"Remove failed: {e}")
                with colb4:
                    if st.button("Create (current user)"):
                        try:
                            exe = str(Path('.venv311/\\Scripts/python.exe'))
                            if not Path(exe).exists():
                                exe = sys.executable
                            script = str(Path('services/tray_agent/agent.py').resolve())
                            tr = f"cmd /c \"\"{exe}\" \"{script}\" --interval-seconds 300\""
                            subprocess.run(["schtasks", "/Create", "/TN", "AVA_Curiosity_Tray", "/TR", tr, "/SC", "ONLOGON", "/RL", "LIMITED", "/F"], capture_output=True, text=True)
                            st.success("Created task (if permitted)")
                        except Exception as e:
                            st.error(f"Create failed: {e}")
                st.caption(f"Exists: {_task_exists()}")
    except Exception as e:
        st.caption(f"Curiosity panel unavailable: {e}")
