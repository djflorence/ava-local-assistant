from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List


def load_yaml(path: Path) -> Dict[str, Any]:
    try:
        import yaml  # type: ignore
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception as e:
        raise SystemExit(f"Failed to load YAML {path}: {e}")


def render_markdown(components: List[Dict[str, Any]]) -> str:
    lines: List[str] = []
    lines.append("# AVA Components Inventory")
    lines.append("")
    lines.append("This file is generated from `runtime/state/components.yaml`. Edit that file to update the inventory.")
    lines.append("")
    lines.append("| Name | Type | Path | Owner | Feature Flag | Config | Logs | Deps |")
    lines.append("|------|------|------|-------|--------------|--------|------|------|")
    for c in components:
        name = c.get("name", "")
        ctype = c.get("type", "")
        path = c.get("path", "")
        owner = c.get("owner", "")
        flag = c.get("feature_flag", "") or ""
        cfg = ", ".join(c.get("config", []) or [])
        logs = ", ".join(c.get("logs", []) or [])
        deps = ", ".join(c.get("deps", []) or [])
        lines.append(f"| {name} | {ctype} | `{path}` | {owner} | {flag} | `{cfg}` | `{logs}` | `{deps}` |")
    lines.append("")
    lines.append("## Notes")
    lines.append("- Feature flags should be defined/enforced in `runtime/state/auto_policy.yaml` or `runtime/state/prefs.yaml`.")
    lines.append("- Keep paths and owners accurate; the Debug UI can reference this file.")
    return "\n".join(lines)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    comp_path = root / "runtime/state/components.yaml"
    out_md = root / "docs/COMPONENTS.md"
    out_dep = root / "runtime/logs/dep_graph.json"

    data = load_yaml(comp_path)
    components = list(data.get("components", []))

    # Write markdown summary
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(render_markdown(components), encoding="utf-8")

    # Very simple dep graph payload
    nodes = [c.get("name") for c in components]
    edges = []
    for c in components:
        src = c.get("name")
        for dep in c.get("deps", []) or []:
            edges.append({"from": src, "to": dep})
    out_dep.parent.mkdir(parents=True, exist_ok=True)
    out_dep.write_text(json.dumps({"nodes": nodes, "edges": edges}, indent=2), encoding="utf-8")

    print(json.dumps({
        "written": str(out_md),
        "dep_graph": str(out_dep),
        "count": len(components),
    }, indent=2))


if __name__ == "__main__":
    main()


