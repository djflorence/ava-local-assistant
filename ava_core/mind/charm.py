from __future__ import annotations
import json, random, re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

STATE_DIR = Path("runtime/state"); STATE_DIR.mkdir(parents=True, exist_ok=True)
FUN_PATH = STATE_DIR / "fun.yaml"
FUN_STATE = STATE_DIR / "fun_state.json"
LOG_DIR = Path("runtime/logs"); LOG_DIR.mkdir(parents=True, exist_ok=True)
FUN_LOG = LOG_DIR / "fun.log"

try:
    import yaml  # optional
except Exception:
    yaml = None  # type: ignore


DEFAULT_FUN: Dict[str, Any] = {
    # Core
    "FUN_ENABLE": True,
    "FUN_INTENSITY_DEFAULT": 2,
    "FUN_ALLOW_SARCASM": True,              # per request: on by default
    "FUN_MAX_TOKENS": 20,
    "FUN_MIN_MAIN_WORDS": 40,
    "FUN_CONTEXTS_ON": "brainstorm,social,success,waiting,light_planning,answer_tag",
    "FUN_CONTEXTS_OFF": "clarifier,admin,risky,bad_news,high_contradiction",
    # Safety & relevance
    "FUN_SARCASM_EXPERIMENTAL": True,
    "FUN_LOCALE_SAFETY": True,
    "FUN_INTENSITY_LOCALE_DELTA": -1,
    "FUN_RELEVANCE_GATE": True,
    "FUN_RELEVANCE_MIN_JACCARD": 0.20,
    "FUN_REQUIRE_SLOT_IF_LOW_SIM": True,
    # Variety
    "FUN_TEMPLATE_COOLDOWN": 10,
    "FUN_FLAVOR_ROTATION": True,
    "FUN_SELECTION_SALT": "user",  # user|thread|random
    # A/B
    "FUN_SHADOW_MODE": True,
    "FUN_SHADOW_RATE": 0.50,
}


def _load_fun() -> Dict[str, Any]:
    if FUN_PATH.exists():
        try:
            if yaml is not None:
                return yaml.safe_load(FUN_PATH.read_text(encoding="utf-8")) or DEFAULT_FUN
            return json.loads(FUN_PATH.read_text(encoding="utf-8"))
        except Exception:
            return dict(DEFAULT_FUN)
    _save_fun(DEFAULT_FUN)
    return dict(DEFAULT_FUN)


def _save_fun(cfg: Dict[str, Any]) -> None:
    try:
        if yaml is not None:
            FUN_PATH.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
        else:
            FUN_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    except Exception:
        pass


_WORD = re.compile(r"[a-zA-Z][a-zA-Z'-]{2,}")
_STOP = set("the a an and or but for with this that from into onto about to of is are was were have has had do did will would can could should may might you your yours me my we our it they them their on in at as by not just more most very really also".split())


def _key_terms(text: str) -> set:
    words = {w.lower() for w in _WORD.findall(text or "") if len(w) > 2}
    return {w for w in words if w not in _STOP}


def _jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / float(len(a | b))


@dataclass
class Template:
    id: str
    flavor: str  # dry|playful|sarcastic_mild
    intensity_max: int
    text: str    # may contain {task}


TEMPLATES: List[Template] = [
    Template(id="succ_003", flavor="dry", intensity_max=2, text="{task} finished. I resisted adding confetti. Barely."),
    Template(id="wait_001", flavor="playful", intensity_max=2, text="If loading takes any longer, I’ll start humming hold music."),
    Template(id="soc_010", flavor="sarcastic_mild", intensity_max=2, text="Noted. I’ll add it to the list right after ‘invent time travel’."),
]


def _choose_template(flavor_cycle: List[str], history: List[str], cooldown: int, salt: str) -> Template:
    # rotate flavors; skip cooldowned ids
    usable = [t for t in TEMPLATES if t.flavor in flavor_cycle and t.id not in set(history[-cooldown:])]
    if not usable:
        usable = TEMPLATES
    rnd = random.Random(salt)
    return rnd.choice(usable)


def maybe_banter(
    user_text: str,
    answer_text: str,
    anchors: Optional[List[str]] = None,
    user_locale: str = "en",
    thread_id: str = "default",
    user_salt: str = "user",
) -> Optional[str]:
    cfg = _load_fun()
    if not bool(cfg.get("FUN_ENABLE", True)):
        return None

    # Simple context: allow in most generic chat
    # Relevance gate
    if bool(cfg.get("FUN_RELEVANCE_GATE", True)):
        U = _key_terms(user_text)
        if anchors:
            for a in anchors[:3]:
                U |= _key_terms(a)
        A = _key_terms(answer_text)
        j = _jaccard(U, A)
        if j < float(cfg.get("FUN_RELEVANCE_MIN_JACCARD", 0.20)):
            # If low similarity, allow only if a slot can be filled
            if not bool(cfg.get("FUN_REQUIRE_SLOT_IF_LOW_SIM", True)):
                pass
            else:
                # require a {task} slot and fillable topic
                has_slot = True
                topic = next(iter(U), None)
                if not topic:
                    return None
        # else OK

    # Variety & flavor rotation
    try:
        state = json.loads(FUN_STATE.read_text(encoding="utf-8")) if FUN_STATE.exists() else {}
    except Exception:
        state = {}
    hist: List[str] = state.get("history", [])

    flavors = ["dry", "playful"]
    if bool(cfg.get("FUN_ALLOW_SARCASM", True)):
        flavors.append("sarcastic_mild")

    salt_mode = str(cfg.get("FUN_SELECTION_SALT", "user"))
    salt = user_salt if salt_mode == "user" else thread_id if salt_mode == "thread" else str(random.random())
    tpl = _choose_template(flavors, hist, int(cfg.get("FUN_TEMPLATE_COOLDOWN", 10)), salt)

    # Locale softening
    intensity = int(cfg.get("FUN_INTENSITY_DEFAULT", 2))
    if bool(cfg.get("FUN_LOCALE_SAFETY", True)) and user_locale and not user_locale.lower().startswith("en"):
        intensity = max(0, intensity + int(cfg.get("FUN_INTENSITY_LOCALE_DELTA", -1)))
        if tpl.flavor == "sarcastic_mild":
            tpl = _choose_template(["playful", "dry"], hist, int(cfg.get("FUN_TEMPLATE_COOLDOWN", 10)), salt)

    text = tpl.text
    # Slot fill
    topic = next(iter((_key_terms(user_text) or _key_terms(answer_text)) or {"it"}), "it")
    text = text.replace("{task}", topic)

    # Shadow mode
    kept = True
    shadow = False
    if bool(cfg.get("FUN_SHADOW_MODE", True)):
        if random.random() < float(cfg.get("FUN_SHADOW_RATE", 0.5)):
            shadow = True
            kept = False

    # Log
    try:
        with FUN_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps({
                "tpl": tpl.id,
                "flavor": tpl.flavor,
                "intensity": intensity,
                "kept": kept,
                "shadow": shadow,
                "salt": salt_mode,
            }) + "\n")
    except Exception:
        pass

    # Update cooldown history if shown
    try:
        if kept:
            hist.append(tpl.id)
            hist = hist[-50:]
            state["history"] = hist
            FUN_STATE.write_text(json.dumps(state), encoding="utf-8")
    except Exception:
        pass

    return text if kept else None



