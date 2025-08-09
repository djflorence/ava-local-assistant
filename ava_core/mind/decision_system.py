from __future__ import annotations
import json
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

LOG_DIR = Path("runtime/logs"); LOG_DIR.mkdir(parents=True, exist_ok=True)
DECISION_LOG = LOG_DIR / "decisions.jsonl"
POLICY_PATH = Path(__file__).with_name("policy.json")


def _load_policy() -> Dict[str, Any]:
    try:
        data = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
        return data or {}
    except Exception:
        return {"rules": {}, "fallback_text": "No policy loaded."}


def decide(command: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    policy = _load_policy()
    cmd = (command or "").strip().lower()
    rule = (policy.get("rules") or {}).get(cmd)
    if rule:
        text = rule.get("text") or ""
        skill = rule.get("skill")
        result = {"ok": True, "command": cmd, "text": text, "skill": skill}
        # If a skill is specified, attempt to run it
        if skill:
            try:
                from modules.skills_runtime import SkillManager
                mgr = SkillManager()
                out = mgr.dispatch("/" + skill)
                if out and out.get("ok"):
                    result["skill_result"] = out.get("result")
                else:
                    result["skill_error"] = out
            except Exception as e:
                result["skill_error"] = f"{type(e).__name__}: {e}"
    else:
        result = {"ok": False, "command": cmd, "text": policy.get("fallback_text")}

    # Log decision
    try:
        rec = {"ts": datetime.utcnow().isoformat(), "input": cmd, "result": result}
        with DECISION_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:
        pass
    return result


