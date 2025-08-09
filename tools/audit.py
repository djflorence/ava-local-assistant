from __future__ import annotations

import json, re, subprocess, sys
from pathlib import Path
from typing import Dict, Any, List


def load_yaml_safe(path: Path) -> tuple[bool, str]:
    try:
        import yaml  # type: ignore
        _ = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return True, "ok"
    except Exception as e:
        return False, str(e)


def validate_components(root: Path) -> Dict[str, Any]:
    comp_path = root / "runtime/state/components.yaml"
    result: Dict[str, Any] = {"missing": [], "bad_yaml": [], "missing_logs": [], "ok": True}
    if not comp_path.exists():
        result["ok"] = False
        result["error"] = "components.yaml not found"
        return result
    try:
        import yaml  # type: ignore
        data = yaml.safe_load(comp_path.read_text(encoding="utf-8")) or {}
    except Exception as e:
        result["ok"] = False
        result["error"] = f"components.yaml invalid: {e}"
        return result

    for c in data.get("components", []) or []:
        name = c.get("name", "")
        cpath = c.get("path", "")
        if cpath and '*' not in cpath:
            fp = root / cpath
            if not fp.exists():
                result["missing"].append({"component": name, "path": cpath})
        for cfg in c.get("config", []) or []:
            cp = root / cfg
            if not cp.exists():
                result["missing"].append({"component": name, "config": cfg})
            elif cp.suffix.lower() in (".yaml", ".yml"):
                ok, err = load_yaml_safe(cp)
                if not ok:
                    result["bad_yaml"].append({"component": name, "config": cfg, "error": err})
        for lg in c.get("logs", []) or []:
            if '*' in lg:
                if not list(root.glob(lg)):
                    result["missing_logs"].append({"component": name, "log_glob": lg})
            else:
                lp = root / lg
                if not lp.exists():
                    result["missing_logs"].append({"component": name, "log": lg})
    if result["missing"] or result["bad_yaml"] or result["missing_logs"]:
        result["ok"] = False
    return result


def scan_logs(root: Path, pattern: str = r"(ERROR|Traceback)") -> Dict[str, Any]:
    rx = re.compile(pattern)
    hits: List[Dict[str, Any]] = []
    log_dirs = [root / "ava_logs", root / "runtime/logs"]
    for d in log_dirs:
        if not d.exists():
            continue
        for p in d.rglob("*.log"):
            try:
                txt = p.read_text(encoding="utf-8", errors="ignore")
                for i, line in enumerate(txt.splitlines()[-1000:]):
                    if rx.search(line):
                        hits.append({"file": str(p), "line": line.strip()})
                        break
            except Exception:
                continue
        # jsonl
        for p in d.rglob("*.jsonl"):
            try:
                txt = p.read_text(encoding="utf-8", errors="ignore")
                for i, line in enumerate(txt.splitlines()[-500:]):
                    if rx.search(line):
                        hits.append({"file": str(p), "line": line.strip()})
                        break
            except Exception:
                continue
    return {"pattern": pattern, "hits": hits, "ok": len(hits) == 0}


def largest_files(root: Path, under: str, top_n: int = 10) -> List[Dict[str, Any]]:
    base = root / under
    out: List[tuple[int, Path]] = []
    if base.exists():
        for p in base.rglob("*"):
            try:
                if p.is_file():
                    out.append((p.stat().st_size, p))
            except Exception:
                continue
    out.sort(reverse=True, key=lambda t: t[0])
    return [{"size": sz, "path": str(p)} for sz, p in out[:top_n]]


def scheduled_tasks(names: List[str]) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    for n in names:
        try:
            cp = subprocess.run(["schtasks", "/Query", "/TN", n, "/FO", "LIST"], capture_output=True, text=True)
            ok = cp.returncode == 0
            result[n] = {"present": ok, "raw": cp.stdout.strip() if ok else cp.stderr.strip()}
        except Exception as e:
            result[n] = {"present": False, "error": str(e)}
    return result


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    report: Dict[str, Any] = {"root": str(root)}
    report["components"] = validate_components(root)
    report["logs_scan"] = scan_logs(root)
    report["largest_runtime_logs"] = largest_files(root, "runtime/logs")
    report["largest_captured_audio"] = largest_files(root, "data/audio/captured")
    report["tasks"] = scheduled_tasks(["AVA_AutoLoop_10min", "AVA_Proposal_Hourly"])
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()


