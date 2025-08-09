from __future__ import annotations

import json, re, time
from pathlib import Path
from typing import Any, Dict, List

POLICY_PATH = Path("runtime/state/auto_policy.yaml")
SUG_DIR = Path("runtime/logs/autoimprove")
PREFS_PATH = Path("runtime/state/prefs.yaml")
IDENT_PATH = Path("ava_core/mind/identity_continuity.py")


def _load_yaml(text: str) -> Dict[str, Any]:
    try:
        import yaml  # type: ignore
        return yaml.safe_load(text) or {}
    except Exception:
        return {}


def _dump_yaml(data: Dict[str, Any]) -> str:
    try:
        import yaml  # type: ignore
        return yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
    except Exception:
        return json.dumps(data, indent=2)


def _latest_suggestions() -> Dict[str, Any]:
    files = sorted(SUG_DIR.glob("suggestions_*.json"))
    if not files:
        return {}
    return json.loads(files[-1].read_text(encoding="utf-8"))


def _apply_retrieval_k(target_k: int) -> Dict[str, Any]:
    prefs = {}
    if PREFS_PATH.exists():
        prefs = _load_yaml(PREFS_PATH.read_text(encoding="utf-8"))
    # Set both generic and module-specific keys so either path can consume
    prefs.setdefault("memory", {})
    prefs["memory"]["retrieval_k"] = target_k
    prefs.setdefault("ask_memory", {})
    prefs["ask_memory"]["top_k"] = target_k
    # backup
    ts = time.strftime("%Y%m%d_%H%M%S")
    bdir = PREFS_PATH.parent / "backups"; bdir.mkdir(parents=True, exist_ok=True)
    if PREFS_PATH.exists():
        (bdir / f"prefs_{ts}.yaml").write_text(PREFS_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    PREFS_PATH.parent.mkdir(parents=True, exist_ok=True)
    PREFS_PATH.write_text(_dump_yaml(prefs), encoding="utf-8")
    return {"prefs_path": str(PREFS_PATH)}


def _ensure_identity_markers(markers: List[str], evidences: List[str]) -> Dict[str, Any]:
    if not IDENT_PATH.exists():
        return {"changed": False, "reason": "identity_continuity.py missing"}
    src = IDENT_PATH.read_text(encoding="utf-8")
    changed = False

    def _inject_list(list_name: str, items: List[str]) -> str:
        nonlocal changed
        # find the list by name and append missing string literals if not present
        pattern = rf"(\n_{list_name}\s*=\s*\[)([\s\S]*?)(\])"
        m = re.search(pattern, src)
        return src

    # Very conservative append: if role markers block found, ensure each marker regex exists in file text
    for mkr in markers:
        if mkr not in src:
            # append into _ROLE_MARKERS block naïvely before closing bracket
            src = re.sub(r"(_ROLE_MARKERS\s*=\s*\[[\s\S]*?)(\])",
                         lambda mm: mm.group(1) + f"\n    r\"{mkr}\",\n" + mm.group(2),
                         src, count=1)
            changed = True
    for ev in evidences:
        if ev not in src:
            src = re.sub(r"(_EVIDENCE_PATTERNS\s*=\s*\[[\s\S]*?)(\])",
                         lambda mm: mm.group(1) + f"\n    r\"{re.escape(ev)}\",\n" + mm.group(2),
                         src, count=1)
            changed = True
    if changed:
        IDENT_PATH.write_text(src, encoding="utf-8")
    return {"changed": changed, "file": str(IDENT_PATH)}


def main() -> None:
    policy = {}
    if POLICY_PATH.exists():
        policy = _load_yaml(POLICY_PATH.read_text(encoding="utf-8"))
    allow = set((policy.get("apply_policy", {}) or {}).get("microedits_allowlist", []) )
    sug = _latest_suggestions()

    applied: Dict[str, Any] = {"micro_edits": []}

    # Memory retrieval k
    if "retrieval_k" in allow:
        # Prefer live check from capabilities suite
        try:
            from tools.e2e_capabilities import run as run_capabilities  # type: ignore
            caps = run_capabilities()
            hit = float((caps.get("memory") or {}).get("hit_rate", 0.0))
        except Exception:
            hit = 0.0
        if hit < 0.85:
            res = _apply_retrieval_k(8)
            applied["micro_edits"].append({"retrieval_k": {"hit_rate": hit, **res}})
        else:
            # Fallback to advisor suggestion trigger
            for item in (sug.get("suggestions", []) or []):
                if item.get("area") == "memory":
                    res = _apply_retrieval_k(8)
                    applied["micro_edits"].append({"retrieval_k": {"hint": True, **res}})
                    break

    # Identity markers
    if "identity_markers" in allow and IDENT_PATH.exists():
        extra_markers = [
            "Windows-first",
            "Streamlit UI",
            "voice|TTS|Nova|Juniper|tts-1-hd",
            "ChromaDB|memory",
            "Tone Blender|style_blender",
            "PolicyBundle|policy",
            "Curiosity|news",
            "Runner|plan apply|undo plan",
        ]
        evidences = [
            "runtime/logs/mood.log",
            "runtime/logs/identity_continuity.jsonl",
            "runtime/logs/finalizer_trace.jsonl",
            "runtime/logs/events.jsonl",
            "runtime/logs/runner_audit.jsonl",
            "ava_core/mind/style_blender.py",
            "ava_core/mind/affect.py",
            "ava_core/mind/policy.py",
            "ava_core/mind/finalizer.py",
            "modules/voice.py",
            "runtime/state/prefs.yaml",
        ]
        res = _ensure_identity_markers(extra_markers, evidences)
        applied["micro_edits"].append({"identity_markers": res})

    print(json.dumps(applied, indent=2))


if __name__ == "__main__":
    main()


