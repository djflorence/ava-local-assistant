# modules/skills_runtime.py
# ----------------------------------------------------------------------
# AVA Skills Runtime (compatible + persistent)
# - Discovers skills under <project>/skills
# - Builds a registry with commands/aliases/paths
# - Persists registry to <project>/data/capabilities.json on each load
# - Persists per-skill enabled/disabled state to <project>/data/skills_state.json
# - Provides both functional API and a SkillManager class with legacy methods:
#     list(), enable(), disable(), is_enabled(), dispatch(), etc.
# ----------------------------------------------------------------------

from __future__ import annotations

import importlib.util
import json
import sys
import time
import json
from dataclasses import dataclass, asdict, field
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Optional, Tuple
import time
import logging

# ---------- Paths ----------

def get_project_root() -> Path:
    """Resolve AVA project root by walking up from this file until we see /skills."""
    here = Path(__file__).resolve()
    for p in [here] + list(here.parents):
        if (p / "skills").exists():
            return p
    return Path.cwd()

PROJECT_ROOT = get_project_root()
SKILLS_ROOT  = (PROJECT_ROOT / "skills").resolve()
DATA_DIR     = (PROJECT_ROOT / "data").resolve()
DATA_DIR.mkdir(parents=True, exist_ok=True)

CAPS_PATH  = DATA_DIR / "capabilities.json"
STATE_PATH = DATA_DIR / "skills_state.json"

# ---------- Data models ----------

@dataclass
class SkillMeta:
    key: str
    name: str
    version: str
    description: str
    commands: List[str]
    aliases: List[str]
    module_path: str
    enabled: bool = True
    status: Optional[Dict[str, Any]] = None
    # ensure UI-safe key exists
    errors: List[str] = field(default_factory=list)

    @staticmethod
    def from_raw(key: str, path: Path, raw: Dict[str, Any]) -> "SkillMeta":
        def _norm_cmds(v: Any) -> List[str]:
            if not v:
                return []
            if isinstance(v, str):
                v = [v]
            out = []
            for c in v:
                c = str(c).strip()
                if not c:
                    continue
                if not c.startswith("/"):
                    c = "/" + c
                out.append(c)
            # uniq
            seen = set()
            uniq = []
            for c in out:
                if c not in seen:
                    seen.add(c)
                    uniq.append(c)
            return uniq

        return SkillMeta(
            key=key,
            name=str(raw.get("name") or key),
            version=str(raw.get("version") or "v1.0"),
            description=str(raw.get("description") or ""),
            commands=_norm_cmds(raw.get("commands")),
            aliases=_norm_cmds(raw.get("aliases")),
            module_path=str(path),
            enabled=bool(raw.get("enabled", True)),
            status=None,
            errors=list(raw.get("errors") or []),
        )

# ---------- Utilities ----------

def _hashish(s: str) -> str:
    """Tiny deterministic tag for import namespace."""
    h = 2166136261
    for ch in s:
        h ^= ord(ch)
        h *= 16777619
        h &= 0xFFFFFFFF
    return f"{h:08x}"

def _safe_import(py_path: Path) -> Tuple[Optional[ModuleType], Optional[str]]:
    """Import a module from an arbitrary file path, returning (module, error)."""
    try:
        tag = _hashish(str(py_path))
        mod_name = f"ava_skill_{tag}"
        spec = importlib.util.spec_from_file_location(mod_name, str(py_path))
        if spec is None or spec.loader is None:
            return None, "spec/loader not found"
        mod = importlib.util.module_from_spec(spec)
        sys.modules[mod_name] = mod
        spec.loader.exec_module(mod)  # type: ignore
        return mod, None
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"

def _derive_key_from_path(py_path: Path) -> str:
    """
    Create a stable key from a skill path.
    e.g., skills/calc/skill_calc.py -> 'calc'
          skills/memory/skill.py    -> 'memory'
          skills/skill_profile.py   -> 'profile'
    """
    parent = py_path.parent
    stem   = py_path.stem

    if parent.name != "skills":
        return parent.name.lower()

    s = stem.lower()
    if s.startswith("skill_"):
        s = s[len("skill_"):]
    elif s == "skill":
        s = "skill"
    return s

def _extract_metadata(mod: ModuleType) -> Dict[str, Any]:
    """
    Accepts any of:
      - METADATA / metadata dict
      - get_metadata() -> dict
      - register() -> dict  (legacy)
      - loose attrs: NAME, VERSION, DESCRIPTION, COMMANDS, ALIASES
    """
    for k in ("METADATA", "metadata"):
        if hasattr(mod, k):
            md = getattr(mod, k)
            if isinstance(md, dict):
                return md

    for fn in ("get_metadata", "register"):
        if hasattr(mod, fn) and callable(getattr(mod, fn)):
            try:
                md = getattr(mod, fn)()
                if isinstance(md, dict):
                    return md
            except Exception:
                pass

    md = {}
    if hasattr(mod, "NAME"):        md["name"] = getattr(mod, "NAME")
    if hasattr(mod, "VERSION"):     md["version"] = getattr(mod, "VERSION")
    if hasattr(mod, "DESCRIPTION"): md["description"] = getattr(mod, "DESCRIPTION")
    if hasattr(mod, "COMMANDS"):    md["commands"] = getattr(mod, "COMMANDS")
    if hasattr(mod, "ALIASES"):     md["aliases"] = getattr(mod, "ALIASES")

    # Fallback: pull metadata from a class-based Skill definition without importing globals
    if not md and hasattr(mod, "Skill"):
        SkillClass = getattr(mod, "Skill")
        md = {
            "name": getattr(SkillClass, "name", None),
            "version": getattr(SkillClass, "version", None),
            "description": getattr(SkillClass, "description", None),
            "commands": getattr(SkillClass, "commands", None),
            "aliases": getattr(SkillClass, "aliases", None),
        }
    return md

def _call_status(mod: ModuleType) -> Optional[Dict[str, Any]]:
    try:
        fn = getattr(mod, "status", None)
        if callable(fn):
            out = fn()
            if isinstance(out, dict):
                return out
    except Exception:
        pass
    return None

# ---------- State file (enabled/disabled) ----------

def _read_state(path: Path = STATE_PATH) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def _write_state(state: Dict[str, Any], path: Path = STATE_PATH) -> None:
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)
    tmp.replace(path)

# ---------- Discovery / Registry ----------

def discover_skill_files(skills_root: Path) -> List[Path]:
    """
    Find skill Python files:
      - skills/**/skill*.py (one level deep)
      - skills/skill*.py    (loose files)
    """
    files: List[Path] = []
    if not skills_root.exists():
        return files

    for sub in sorted(p for p in skills_root.iterdir() if p.is_dir()):
        if sub.name.startswith(".") or sub.name == "__pycache__":
            continue
        for py in sorted(sub.glob("skill*.py")):
            if "__pycache__" in str(py):
                continue
            files.append(py)

    for py in sorted(skills_root.glob("skill*.py")):
        if "__pycache__" in str(py):
            continue
        files.append(py)

    return files

def build_registry(skills_root: Path = SKILLS_ROOT) -> Dict[str, Any]:
    """Import each discovered skill and build a registry dict."""
    registry_skills: Dict[str, SkillMeta] = {}
    commands_map: Dict[str, str] = {}

    for py in discover_skill_files(skills_root):
        mod, err = _safe_import(py)
        if err:
            print(f"[skills] WARN: failed to import {py}: {err}")
            # don't include broken modules in registry
            continue
        if mod is None:
            continue

        raw_md = _extract_metadata(mod)
        key    = _derive_key_from_path(py)
        meta   = SkillMeta.from_raw(key=key, path=py, raw=raw_md)

        meta.status = _call_status(mod)

        for c in meta.commands + meta.aliases:
            commands_map[c] = meta.key

        registry_skills[key] = meta

    registry = {
        "skills": {k: asdict(v) for k, v in registry_skills.items()},
        "commands": commands_map,
        "loaded_at": int(time.time()),
        "root": str(skills_root),
    }
    return registry

# ---------- Persistence ----------

def write_capabilities(registry: Dict[str, Any], path: Path = CAPS_PATH) -> None:
    """Write capabilities.json atomically."""
    tmp = path.with_name(path.name + ".tmp")
    payload = {
        "updated_at": int(time.time()),
        "project_root": str(PROJECT_ROOT),
        "data_dir": str(DATA_DIR),
        "registry": registry,
    }
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    tmp.replace(path)

# ---------- Functional API ----------

def load_skills() -> Dict[str, Any]:
    reg = build_registry(SKILLS_ROOT)

    # Merge enabled/disabled state
    state = _read_state()
    skills = reg.get("skills", {})
    if isinstance(state, dict):
        for k, v in state.items():
            if k in skills and isinstance(v, dict) and "enabled" in v:
                skills[k]["enabled"] = bool(v["enabled"])

    # Always guarantee 'errors' key exists for UI safety
    for info in skills.values():
        info.setdefault("errors", [])

    try:
        write_capabilities(reg, CAPS_PATH)
    except Exception as e:
        print(f"[skills] ERROR writing capabilities.json: {e}")
    # ensure skills log exists for audit visibility
    try:
        log_dir = Path("runtime/logs"); log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / "skills.log"
        if not log_path.exists():
            log_path.touch()
    except Exception:
        pass
    return reg

def reload_skills() -> Dict[str, Any]:
    return load_skills()

def get_capabilities_path() -> str:
    return str(CAPS_PATH)

def parse_command(text: str) -> Tuple[Optional[str], str]:
    t = (text or "").strip()
    if not t.startswith("/"):
        return None, t
    parts = t.split(maxsplit=1)
    cmd = parts[0]
    arg = parts[1] if len(parts) > 1 else ""
    return cmd, arg

def dispatch(text: str, registry: Dict[str, Any]) -> Dict[str, Any]:
    cmd, arg = parse_command(text)
    if not cmd:
        return {"ok": False, "reason": "not_a_command"}

    target_key = registry.get("commands", {}).get(cmd)
    if not target_key:
        return {"ok": False, "reason": "unknown_command", "command": cmd}

    skill_info = registry["skills"].get(target_key)
    if not skill_info:
        return {"ok": False, "reason": "skill_not_found", "skill": target_key}

    # respect enabled flag
    if not bool(skill_info.get("enabled", True)):
        return {"ok": False, "reason": "skill_disabled", "skill": target_key}

    py_path = Path(skill_info["module_path"])
    mod, err = _safe_import(py_path)
    if err or mod is None:
        return {"ok": False, "reason": "import_error", "error": err}

    def _append_skill_error(skill_key: str, error_type: str, error_message: str) -> None:
        try:
            agents_dir = Path("runtime/logs/agents"); agents_dir.mkdir(parents=True, exist_ok=True)
            err_path = agents_dir / "skills_errors.jsonl"
            row = {"ts": time.time(), "skill": skill_key, "error_type": error_type, "error_message": error_message}
            with err_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")
        except Exception:
            pass

    def _run_with_retry(callable_fn, *args, **kwargs) -> Dict[str, Any]:
        attempts = 2
        last_exc: Optional[BaseException] = None
        for i in range(attempts):
            try:
                out = callable_fn(*args, **kwargs)
                if isinstance(out, dict):
                    return out
                return {"ok": True, "result": out}
            except Exception as e:  # structured error
                last_exc = e
                if i < attempts - 1:
                    time.sleep(0.15 * (i + 1))
                else:
                    res = {
                        "ok": False,
                        "reason": "skill_exception",
                        "error_type": type(e).__name__,
                        "error_message": str(e),
                    }
                    # emit error row for watchdog agent
                    try:
                        _append_skill_error(target_key, res["error_type"], res["error_message"])  # type: ignore[name-defined]
                    except Exception:
                        pass
                    return res
        # fallback (should not reach)
        return {"ok": False, "reason": "skill_exception", "error": str(last_exc) if last_exc else "unknown"}

    # 1) Module-level function entrypoints
    for fn_name in ("run", "handle", "handle_command", "dispatch"):
        fn = getattr(mod, fn_name, None)
        if callable(fn):
            return _run_with_retry(fn, cmd, arg)

    # 2) Class-based Skill API (instantiate and call .run)
    SkillClass = getattr(mod, "Skill", None)
    if SkillClass is not None:
        try:
            inst = SkillClass()
            text_full = (cmd + (" " + arg if arg else "")).strip()
            # optional can_handle
            can = True
            if hasattr(inst, "can_handle") and callable(getattr(inst, "can_handle")):
                try:
                    can = bool(inst.can_handle(text_full))
                except Exception:
                    can = True
            if hasattr(inst, "run") and callable(getattr(inst, "run")):
                res = _run_with_retry(inst.run, text_full, {"cmd": cmd, "arg": arg})
                if isinstance(res, dict):
                    res.setdefault("skill", target_key)
                    return res
                return res
        except Exception as e:
            return {"ok": False, "reason": "skill_exception", "error_type": type(e).__name__, "error_message": str(e)}

    return {
        "ok": True,
        "result": {
            "skill": target_key,
            "command": cmd,
            "arg": arg,
            "note": "no runnable entrypoint found; metadata only",
        },
    }

# ---------- Class API (backward-compatible) ----------

class SkillManager:
    """
    Backward-compatible wrapper used by the app.
    Keeps the old import path: `from modules.skills_runtime import SkillManager`.
    Exposes: list(), enable(), disable(), is_enabled(), dispatch(), etc.
    """

    def __init__(self, skills_root: Optional[str] = None, data_dir: Optional[str] = None):
        self.project_root = PROJECT_ROOT
        self.skills_root  = Path(skills_root).resolve() if skills_root else SKILLS_ROOT
        self.data_dir     = Path(data_dir).resolve() if data_dir else DATA_DIR
        self.capabilities_path: Path = self.data_dir / "capabilities.json"
        self.state_path: Path = self.data_dir / "skills_state.json"
        self.registry: Dict[str, Any] = {}
        self.state: Dict[str, Any] = _read_state(self.state_path)
        self.reload()

    # ----- internal helpers -----

    def _save_registry(self) -> None:
        try:
            write_capabilities(self.registry, self.capabilities_path)
        except Exception as e:
            print(f"[skills] ERROR writing capabilities.json: {e}")

    def _save_state(self) -> None:
        try:
            _write_state(self.state, self.state_path)
        except Exception as e:
            print(f"[skills] ERROR writing skills_state.json: {e}")

    def _resolve_key(self, ident: str) -> Optional[str]:
        """Resolve a skill key from key/name/prefix or command alias."""
        if not ident:
            return None
        s = ident.strip().lower()

        skills = self.get_skills()
        # exact key
        if s in skills:
            return s

        # exact name
        for k, info in skills.items():
            nm = str(info.get("name", "")).strip().lower()
            if nm == s:
                return k

        # prefix/contains on name or key
        for k, info in skills.items():
            nm = str(info.get("name", "")).lower()
            if s.startswith(k.lower()) or nm.startswith(s) or s in nm:
                return k

        # try command alias (/calc or calc)
        cmds = self.get_commands()
        if not s.startswith("/"):
            s_slash = "/" + s
        else:
            s_slash = s
        if s_slash in cmds:
            return cmds[s_slash]
        if s in cmds:
            return cmds[s]

        return None

    # ----- load/reload -----

    def load(self) -> Dict[str, Any]:
        reg = build_registry(self.skills_root)

        # merge state enabled flags
        skills = reg.get("skills", {})
        for k, vs in skills.items():
            if k in self.state and isinstance(self.state[k], dict) and "enabled" in self.state[k]:
                vs["enabled"] = bool(self.state[k]["enabled"])

        # guarantee 'errors' for UI
        for vs in skills.values():
            vs.setdefault("errors", [])

        self.registry = reg
        self._save_registry()
        return self.registry

    def reload(self) -> Dict[str, Any]:
        return self.load()

    # ----- getters -----

    def get_registry(self) -> Dict[str, Any]:
        return self.registry

    def get_commands(self) -> Dict[str, str]:
        return self.registry.get("commands", {})

    def get_skills(self) -> Dict[str, Any]:
        return self.registry.get("skills", {})

    def get_capabilities_path(self) -> str:
        return str(self.capabilities_path)

    def status(self) -> Dict[str, Any]:
        return {k: v.get("status") for k, v in self.get_skills().items()}

    def list(self, enabled_only: bool = False) -> List[Dict[str, Any]]:
        """Return a sorted list of skill dicts used by the Streamlit UI."""
        out: List[Dict[str, Any]] = []
        for key, info in self.get_skills().items():
            if enabled_only and not info.get("enabled", True):
                continue
            item = dict(info)
            item.setdefault("key", key)
            item.setdefault("errors", [])  # <-- prevent KeyError in UI
            out.append(item)
        out.sort(key=lambda x: (x.get("name") or x.get("key") or "").lower())
        return out

    # ----- enable/disable (legacy-compat) -----

    def set_enabled(self, ident: str, on: bool) -> bool:
        key = self._resolve_key(ident)
        if not key:
            return False
        skills = self.get_skills()
        if key not in skills:
            return False
        skills[key]["enabled"] = bool(on)
        self.state.setdefault(key, {})["enabled"] = bool(on)
        self._save_state()
        self._save_registry()
        return True

    def enable(self, ident: str, on: bool = True) -> bool:
        return self.set_enabled(ident, True if on is None else bool(on))

    def disable(self, ident: str) -> bool:
        return self.set_enabled(ident, False)

    def is_enabled(self, ident: str) -> Optional[bool]:
        key = self._resolve_key(ident)
        if not key:
            return None
        info = self.get_skills().get(key)
        if not info:
            return None
        return bool(info.get("enabled", True))

    # ----- command dispatch passthrough -----

    def dispatch(self, text: str) -> Dict[str, Any]:
        return dispatch(text, self.registry)

# ---------- Script mode (manual test) ----------

if __name__ == "__main__":
    print(f"[skills] Project root : {PROJECT_ROOT}")
    print(f"[skills] Skills root  : {SKILLS_ROOT}")
    print(f"[skills] Data dir     : {DATA_DIR}")
    mgr = SkillManager()
    reg = mgr.get_registry()
    print(f"[skills] Loaded {len(reg.get('skills', {}))} skills; commands={sorted(reg.get('commands', {}).keys())}")
    size = Path(mgr.get_capabilities_path()).stat().st_size if Path(mgr.get_capabilities_path()).exists() else 0
    print(f"[skills] Capabilities : {mgr.get_capabilities_path()} ({size} bytes)")
    items = mgr.list()
    print(f"[skills] list() -> {len(items)} items")
    if items:
        first = items[0]["key"]
        print(f"[skills] Toggling {first} off/on...")
        mgr.disable(first)
        print("  is_enabled:", mgr.is_enabled(first))
        mgr.enable(first, True)
        print("  is_enabled:", mgr.is_enabled(first))
