NAME = "status"
VERSION = "1.0"
DESCRIPTION = "Report basic runtime status"
COMMANDS = ["status"]

def run(cmd: str, arg: str = ""):
    # Minimal health snapshot; avoid heavy imports
    import os, sys
    from pathlib import Path
    from datetime import datetime
    try:
        import streamlit as _st
        st_ver = _st.__version__
    except Exception:
        st_ver = "?"
    try:
        import openai as _openai
        oa_ver = _openai.__version__
    except Exception:
        oa_ver = "?"
    ok_api = bool(os.getenv("OPENAI_API_KEY"))
    msg = (
        f"Status @ {datetime.utcnow().isoformat()}\n"
        f"Python: {sys.version.split()[0]}  Streamlit: {st_ver}  OpenAI: {oa_ver}\n"
        f"OPENAI_API_KEY present: {ok_api}\n"
        f"Data dir: {Path('data').resolve()}"
    )
    return {"ok": True, "result": msg}


