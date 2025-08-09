from __future__ import annotations

import shutil
from pathlib import Path
from typing import Dict, Any, List


def _copy_tree(src: Path, dst: Path, max_files: int | None = None) -> int:
    if not src.exists():
        return 0
    dst.mkdir(parents=True, exist_ok=True)
    count = 0
    if src.is_dir():
        for item in sorted(src.iterdir(), key=lambda p: p.stat().st_mtime):
            if max_files is not None and count >= max_files:
                break
            if item.is_dir():
                # Mirror directory
                shutil.copytree(item, dst / item.name, dirs_exist_ok=True)
                count += 1
            else:
                shutil.copy2(item, dst / item.name)
                count += 1
    else:
        shutil.copy2(src, dst / src.name)
        count += 1
    return count


def collect() -> Dict[str, Any]:
    root = Path(__file__).resolve().parents[1]
    out_root = root / "runtime/test_data"
    out_root.mkdir(parents=True, exist_ok=True)

    summary: Dict[str, Any] = {"dest": str(out_root)}

    # E2E runs
    e2e_src = root / "runtime/logs/e2e"
    e2e_dst = out_root / "e2e_runs"
    summary["e2e_runs"] = _copy_tree(e2e_src, e2e_dst)

    # Proposals
    prop_src = root / "runtime/logs/autoimprove/proposals"
    prop_dst = out_root / "proposals"
    summary["proposals"] = _copy_tree(prop_src, prop_dst)

    # Suggestions files
    sugg_src = root / "runtime/logs/autoimprove"
    sugg_dst = out_root / "suggestions"
    sugg_dst.mkdir(parents=True, exist_ok=True)
    sugg_count = 0
    if sugg_src.exists():
        for f in sugg_src.glob("suggestions_*.json"):
            shutil.copy2(f, sugg_dst / f.name)
            sugg_count += 1
    summary["suggestions"] = sugg_count

    # Dependency graph
    dep_src = root / "runtime/logs/dep_graph.json"
    dep_dst = out_root / "dep_graph"
    dep_dst.mkdir(parents=True, exist_ok=True)
    dep_count = 0
    if dep_src.exists():
        shutil.copy2(dep_src, dep_dst / dep_src.name)
        dep_count = 1
    summary["dep_graph"] = dep_count

    # Captured audio
    cap_src = root / "data/audio/captured"
    cap_dst = out_root / "captured_audio"
    summary["captured_audio"] = _copy_tree(cap_src, cap_dst)

    return summary


def main() -> None:
    import json
    res = collect()
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()


