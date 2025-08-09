import json
import sys
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Protocol
import importlib.util

CONFIG_PATH = Path("skills_config.json")


class SkillProtocol(Protocol):
    name: str
    version: str
    description: str
    commands: List[str]
    enabled: bool

    def can_handle(self, command: str) -> bool: ...
    def help(self) -> str: ...
    def run(self, text: str, context: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]: ...


@dataclass
class LoadedSkill:
    instance: SkillProtocol
    path: Path
    errors: List[str] = field(default_factory=list)


class SkillManager:
    """
    Dynamic skill loader & router.
    - Discovers skills in ./skills/<skill_name>/skill.py
    - Each skill exposes class Skill implementing SkillProtocol
    - Maintains enable/disable state in skills_config.json
    """

    def __init__(self, skills_root: Path | str = "skills"):
        self.root = Path(skills_root)
        self.root.mkdir(exist_ok=True, parents=True)
        self._skills: Dict[str, LoadedSkill] = {}  # key = skill name
        self._by_command: Dict[str, str] = {}      # cmd -> skill name
        self._config = self._load_config()
        self.reload()

    # --------- public API ----------
    def reload(self) -> None:
        self._skills.clear()
        self._by_command.clear()

        for sub in sorted(self.root.iterdir()):
            if not sub.is_dir():
                continue
            skill_py = sub / "skill.py"
            if not skill_py.exists():
                continue
            loaded = self._load_skill_module(skill_py)
            if not loaded:
                continue
            inst = loaded.instance
            # enable state: config overrides instance.enabled default
            inst.enabled = bool(self._config.get("enabled", {}).get(inst.name, getattr(inst, "enabled", True)))
            self._skills[inst.name] = loaded
            for cmd in inst.commands:
                self._by_command[cmd.lower()] = inst.name

    def list(self) -> List[Dict[str, Any]]:
        out = []
        for name, ls in sorted(self._skills.items(), key=lambda kv: kv[0]):
            s = ls.instance
            out.append({
                "name": s.name,
                "version": s.version,
                "enabled": s.enabled,
                "commands": s.commands,
                "description": s.description,
                "path": str(ls.path),
                "errors": ls.errors,
            })
        return out

    def enable(self, skill_name: str, value: bool) -> None:
        if skill_name in self._skills:
            self._skills[skill_name].instance.enabled = bool(value)
            self._config.setdefault("enabled", {})[skill_name] = bool(value)
            self._save_config()

    def handle(self, text: str, context: Dict[str, Any]) -> Optional[Tuple[str, Dict[str, Any], str]]:
        """
        If text begins with a known slash command, route to that skill.
        Returns (reply_text, meta, skill_name) or None if not handled.
        """
        stripped = text.strip()
        if not stripped.startswith("/"):
            return None
        first = stripped.split(maxsplit=1)[0].lower()  # "/calc", "/profile", "/mem", etc.

        if first == "/help":
            return (self.help_text(), {"skill": "builtin.help"}, "builtin.help")

        skill_name = self._by_command.get(first)
        if not skill_name:
            # unknown command -> surface gentle help
            return (f"Unknown command `{first}`.\n\n{self.help_text()}", {"skill": "builtin.unknown"}, "builtin.unknown")

        loaded = self._skills.get(skill_name)
        if not loaded or not loaded.instance.enabled:
            return (f"Skill `{skill_name}` is disabled.", {"skill": skill_name, "status": "disabled"}, skill_name)

        try:
            reply, meta = loaded.instance.run(text, context)
            meta = meta or {}
            meta.setdefault("skill", skill_name)
            return (reply, meta, skill_name)
        except Exception as e:
            tb = traceback.format_exc(limit=2)
            return (f"Skill `{skill_name}` crashed: {e}", {"skill": skill_name, "error": str(e), "trace": tb}, skill_name)

    def help_text(self) -> str:
        parts = ["**Available commands**:"]
        for info in self.list():
            if info["enabled"]:
                cmds = ", ".join(info["commands"])
                parts.append(f"- `{cmds}` — {info['description']}")
        parts.append("\nExample: `/calc 3*(4+5)` or `/profile set location=MA`")
        return "\n".join(parts)

    # --------- internals ----------
    def _load_skill_module(self, file_path: Path) -> Optional[LoadedSkill]:
        name = f"skill_{file_path.parent.name}"
        spec = importlib.util.spec_from_file_location(name, file_path)
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)
        try:
            sys.modules[name] = module
            spec.loader.exec_module(module)  # type: ignore
        except Exception as e:
            return LoadedSkill(instance=_DummySkill(f"broken:{file_path.parent.name}", str(e)), path=file_path, errors=[str(e)])
        if not hasattr(module, "Skill"):
            return LoadedSkill(instance=_DummySkill(f"broken:{file_path.parent.name}", "Skill class not found"), path=file_path, errors=["Skill class not found"])
        try:
            inst = module.Skill()  # type: ignore
        except Exception as e:
            return LoadedSkill(instance=_DummySkill(f"broken:{file_path.parent.name}", f"Failed to instantiate: {e}"), path=file_path, errors=[str(e)])
        return LoadedSkill(instance=inst, path=file_path)

    def _load_config(self) -> Dict[str, Any]:
        try:
            if CONFIG_PATH.exists():
                return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
        return {"enabled": {}}

    def _save_config(self) -> None:
        try:
            CONFIG_PATH.write_text(json.dumps(self._config, indent=2), encoding="utf-8")
        except Exception:
            pass


class _DummySkill:
    """Used to represent a broken skill in the registry without exploding."""
    def __init__(self, name: str, error: str):
        self.name = name
        self.version = "0"
        self.description = f"(unloadable) {error}"
        self.commands = []
        self.enabled = False

    def can_handle(self, _command: str) -> bool:
        return False

    def help(self) -> str:
        return self.description

    def run(self, _text: str, _context: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
        return ("Skill not available.", {"status": "error"})
