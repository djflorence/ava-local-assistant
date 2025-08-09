from __future__ import annotations

import os, json, time
from pathlib import Path
from typing import Any, Dict

import shutil


AUTO_DIR = Path("runtime/logs/autoimprove"); AUTO_DIR.mkdir(parents=True, exist_ok=True)
PREFS_PATH = Path("runtime/state/prefs.yaml")


def _latest_suggestions() -> Dict[str, Any]:
    files = sorted(AUTO_DIR.glob("suggestions_*.json"))
    if not files:
        raise SystemExit("No suggestions found. Run tools/auto_improve.py first.")
    return json.loads(files[-1].read_text(encoding="utf-8"))


def _load_yaml(text: str) -> Dict[str, Any]:
    try:
        import yaml  # type: ignore
    except Exception:
        # minimal fallback: very naive key: value reader
        data: Dict[str, Any] = {}
        for line in text.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                data[k.strip()] = v.strip()
        return data
    return (yaml.safe_load(text) or {})


def _dump_yaml(data: Dict[str, Any]) -> str:
    try:
        import yaml  # type: ignore
        return yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
    except Exception:
        # naive fallback
        return "\n".join(f"{k}: {v}" for k, v in data.items()) + "\n"


def _merge_dict(dst: Dict[str, Any], src: Dict[str, Any]) -> Dict[str, Any]:
    for k, v in (src or {}).items():
        if isinstance(v, dict):
            dst[k] = _merge_dict(dst.get(k, {}) if isinstance(dst.get(k), dict) else {}, v)
        else:
            dst[k] = v
    return dst


def apply_from_suggestions(sug: Dict[str, Any]) -> Dict[str, Any]:
    # Load prefs
    if PREFS_PATH.exists():
        current = _load_yaml(PREFS_PATH.read_text(encoding="utf-8"))
    else:
        current = {}

    # Backup
    ts = time.strftime("%Y%m%d_%H%M%S")
    backup_dir = PREFS_PATH.parent / "backups"; backup_dir.mkdir(parents=True, exist_ok=True)
    if PREFS_PATH.exists():
        shutil.copy2(PREFS_PATH, backup_dir / f"prefs_{ts}.yaml")

    # Apply proposed prefs changes conservatively
    for item in sug.get("suggestions", []):
        if item.get("type") == "prefs_hint":
            proposed = item.get("proposed_prefs") or {}
            current = _merge_dict(current, proposed)

    # Ensure identity preface toggle for self/arch prompts (consumed by app if supported)
    convo = current.get("conversation", {}) if isinstance(current.get("conversation"), dict) else {}
    if True:
        convo["identity_preface_for_self_queries"] = True
        current["conversation"] = convo

    # Write prefs
    PREFS_PATH.parent.mkdir(parents=True, exist_ok=True)
    PREFS_PATH.write_text(_dump_yaml(current), encoding="utf-8")

    return {"backup": str(backup_dir), "prefs": str(PREFS_PATH)}


def main() -> None:
    sug = _latest_suggestions()
    res = apply_from_suggestions(sug)
    print(json.dumps({
        "applied": True,
        "prefs_path": res.get("prefs"),
        "backup_dir": res.get("backup"),
    }, indent=2))


if __name__ == "__main__":
    main()


