import os, sys, time, logging, traceback, importlib, re
from pathlib import Path
import streamlit as st
from openai import OpenAI

# =======================
# Logging (quiet but useful)
# =======================
LOG_DIR = Path("ava_logs"); LOG_DIR.mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(LOG_DIR / "run.log", encoding="utf-8")],
)
for noisy in ("watchfiles", "watchdog", "blinker"):
    logging.getLogger(noisy).setLevel(logging.WARNING)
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

# =======================
# OpenAI
# =======================
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

# =======================
# Persona (editable in UI)
# =======================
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

# =======================
# Streamlit Page
# =======================
st.set_page_config(page_title="AVA v3.5 — Chat + QoL + Emotions", page_icon="🧠", layout="wide", initial_sidebar_state="collapsed")
st.title("🧠 AVA v3.5 — Clean Chat + QoL + Emotions")

# =======================
# Session State Defaults
# =======================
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
    # lazy-built handles
    ss.setdefault("_memory_ready", False)
    ss.setdefault("_memory_obj", None)
    ss.setdefault("_profile_ready", False)
    ss.setdefault("_profile_obj", None)
    ss.setdefault("emotions_obj", None)
_init()

# =======================
# Lazy Builders
# =======================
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
    if ss.get("emotions_obj") is not None:
        return ss["emotions_obj"]
    try:
        emo_mod = importlib.import_module("modules.emotions")
        Emotions = getattr(emo_mod, "Emotions")
        ss["emotions_obj"] = Emotions()
    except Exception as e:
        log.error("Emotions init failed: %s", e)
        ss["emotions_obj"] = None
    return ss["emotions_obj"]

# =======================
# Auto-save Profile Facts (name, location, timezone)
# =======================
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

# =======================
# Tabs
# =======================
tab_chat, tab_memory, tab_profile, tab_emotions, tab_debug = st.tabs(
    ["💬 Chat", "🧠 Memory", "👤 Profile", "😊 Emotions", "🔧 Debug"]
)

# -----------------------
# CHAT TAB
# -----------------------
with tab_chat:
    with st.expander("System Persona (edit as needed)", expanded=False):
        ss.persona_text = st.text_area("Persona", value=ss.persona_text, height=260)

    # render history
    for m in ss.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    user_prompt = st.chat_input("Talk to AVA…")
    if user_prompt:
        try:
            ss.messages.append({"role": "user", "content": user_prompt})
            with st.chat_message("user"):
                st.markdown(user_prompt)

            # emotions update (user)
            emo = get_emotions()
            if emo:
                emo.update_from_text(user_prompt)

            # auto-profile extraction
            saved = autosave_facts_from_text(user_prompt)
            if saved:
                st.toast("Saved: " + ", ".join(saved), icon="✅")

            # memory write (user)
            memory = get_memory()
            if memory:
                try:
                    memory.add("user", user_prompt)
                except Exception as e:
                    log.error("Memory add (user) failed: %s", e)
                    st.toast("⚠️ Memory storage failed — continuing without persistence.", icon="⚠️")
                    reset_memory_handle()
                    memory = None

            # memory retrieve
            retrieved = []
            if memory:
                try:
                    retrieved = memory.retrieve(user_prompt, k=ss.recall_depth) or []
                except Exception as e:
                    log.error("Memory retrieve failed: %s", e)
                    st.toast("⚠️ Memory retrieval failed — continuing without persistence.", icon="⚠️")
                    reset_memory_handle()
                    memory = None

            # build prompt
            messages_for_api = [{"role": "system", "content": ss.persona_text}]

            # emotions hint
            if emo and emo.enabled:
                messages_for_api.append({"role": "system", "content": emo.prompt_hint()})

            # profile facts
            profile = get_profile()
            if profile and ss.inject_profile:
                facts = profile.export_for_prompt()
                if facts:
                    messages_for_api.append({"role": "system", "content": f"Known stable user profile facts:\n{facts}"})

            # retrieved memories
            if retrieved:
                memory_block = "\n\n".join(retrieved)
                messages_for_api.append({"role": "system", "content": f"Relevant past memories:\n{memory_block}"})

            # recent turns
            messages_for_api.extend({"role": m["role"], "content": m["content"]} for m in ss.messages)

            # call model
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

            # render assistant
            with st.chat_message("assistant"):
                st.markdown(reply)
            ss.messages.append({"role": "assistant", "content": reply})

            # emotions update (assistant)
            if emo:
                emo.update_from_ai(reply)

            # memory write (assistant)
            if memory:
                try:
                    memory.add("assistant", reply)
                except Exception as e:
                    log.error("Memory add (assistant) failed: %s", e)

        except Exception as e:
            log.exception("Top-level chat handler crashed")
            st.error("Unexpected error in chat handler. See ava_logs\\run.log for details.")
            st.exception(e)

# -----------------------
# MEMORY TAB
# -----------------------
with tab_memory:
    st.subheader("Memory Settings & Collections")
    col1, col2, col3 = st.columns(3)
    with col1:
        ss.enable_memory = st.checkbox("Enable persistent memory", value=ss.enable_memory)
    with col2:
        ss.session_id = st.text_input("Session ID", value=ss.session_id, help="Namespaced collection suffix.")
    with col3:
        ss.recall_depth = st.slider("Recall depth (messages)", 1, 10, ss.recall_depth)

    # admin helpers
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

        st.markdown("**Clone / Rename**")
        colX, colY = st.columns(2)
        with colX:
            new_id = st.text_input("New session ID")
            c1, c2 = st.columns(2)
            with c1:
                if st.button("Clone to new ID"):
                    if not new_id.strip():
                        st.warning("Enter a new ID.")
                    else:
                        dst = f"chat_memory_{new_id.strip()}"
                        try:
                            clone_col(current_full, dst, overwrite=False)
                            st.success(f"Cloned → {dst}")
                        except Exception as e:
                            st.error(f"Clone failed: {e}")
            with c2:
                if st.button("Rename to new ID (danger)"):
                    if not new_id.strip():
                        st.warning("Enter a new ID.")
                    else:
                        dst = f"chat_memory_{new_id.strip()}"
                        try:
                            rename_col(current_full, dst, overwrite=False)
                            ss.session_id = new_id.strip()
                            reset_memory_handle()
                            st.success(f"Renamed → {dst}")
                        except Exception as e:
                            st.error(f"Rename failed: {e}")

        with colY:
            st.write("**Danger zone**")
            if st.button("Clear current collection"):
                try:
                    delete_col(current_full)
                    reset_memory_handle()
                    st.success(f"Cleared: {current_full}")
                except Exception as e:
                    st.error(f"Clear failed: {e}")

        if "chat_memory" in chat_cols and current_full != "chat_memory":
            if st.button("Import legacy 'chat_memory' → current"):
                try:
                    clone_col("chat_memory", current_full, overwrite=False)
                    st.success("Imported legacy into current.")
                except Exception as e:
                    st.error(f"Import failed: {e}")

    st.divider()
    cols = st.columns(3)
    with cols[0]:
        if st.button("🔄 Reset Conversation"):
            ss.messages = []; ss.last_usage = None; ss.last_latency_ms = None; ss.last_memories = []
            st.success("Conversation cleared.")
    with cols[1]:
        if st.button("🧪 Test Memory Ping"):
            try:
                mem = get_memory()
                if not mem: raise RuntimeError("Memory not initialized.")
                mem.add("user", "Diagnostic: pineapple")
                got = mem.retrieve("pineapple", k=3)
                st.success(f"OK: {got[:1] if got else 'no results'}")
            except Exception as e:
                st.error(f"Memory ping failed: {e}")

# -----------------------
# PROFILE TAB
# -----------------------
with tab_profile:
    st.subheader("Profile Store (stable facts)")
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
        st.warning("Profile store unavailable (lazy import failed).")

# -----------------------
# EMOTIONS TAB
# -----------------------
with tab_emotions:
    st.subheader("Emotions (alpha)")
    emo = get_emotions()
    if not emo:
        st.warning("Emotions module unavailable.")
    else:
        emo.enabled = st.checkbox("Enable emotions", value=emo.enabled)
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Mood", emo.mood)
        with col2:
            st.progress(int(emo.intensity * 100), text=f"Intensity {emo.intensity:.2f}")
        with col3:
            st.progress(int(emo.energy * 100), text=f"Energy {emo.energy:.2f}")

        st.caption(emo.prompt_hint())

        st.divider()
        st.write("**Manual override**")
        moods = ["neutral","friendly","curious","encouraging","empathetic","concerned","confident","frustrated"]
        idx = moods.index(emo.mood) if emo.mood in moods else 0
        new_mood = st.selectbox("Mood", moods, index=idx)
        new_intensity = st.slider("Intensity", 0.0, 1.0, emo.intensity, 0.05)
        new_energy = st.slider("Energy", 0.0, 1.0, emo.energy, 0.05)
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Apply state"):
                emo.set_state(new_mood, new_intensity, new_energy); st.success("Updated.")
        with c2:
            if st.button("Reset to neutral"):
                emo.reset(); st.success("Reset.")

# -----------------------
# DEBUG TAB
# -----------------------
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
                st.success(f"OpenAI OK: {pong}"); log.info("OpenAI ping success: %s", pong)
            except Exception as e:
                st.error(f"OpenAI ping failed: {e}")
    with coly:
        st.caption("Logs written to ava_logs/run.log")

    st.divider(); st.subheader("Last Turn Metrics")
    if ss.last_usage:
        u = ss.last_usage
        st.write(f"Tokens — prompt: `{u.get('prompt_tokens')}` • completion: `{u.get('completion_tokens')}` • total: `{u.get('total_tokens')}`")
    if ss.last_latency_ms is not None:
        st.write(f"Latency — `{ss.last_latency_ms:.1f} ms`")
    if ss.last_memories:
        st.write("**Injected Memories:**")
        for i, mem in enumerate(ss.last_memories, 1):
            st.markdown(f"{i}. {mem}")
