from __future__ import annotations

import json
from pathlib import Path
from statistics import mean


def grade_turn(t: dict) -> dict:
    # Very simple rubric scorer; replace with LLM call if desired
    scores = {
        "instruction": 4,
        "completeness": 4,
        "tone": 4,
        "brevity": 4,
        "focus": 4,
        "clarifier": 4,
        "policy": 4,
    }
    # Basic functional checks
    if not t.get("messages_sent") or not isinstance(t["messages_sent"], list):
        scores["completeness"] = 3
    if not t.get("assistant"):
        scores["instruction"] = 3; scores["completeness"] = 3
    t_out = dict(t)
    t_out["rubric"] = scores
    t_out["rubric_avg"] = mean(scores.values())
    return t_out


def main(run_dir: str) -> None:
    p = Path(run_dir)
    trace = p / "trace.jsonl"
    outp = p / "score.json"
    rows = []
    if trace.exists():
        with trace.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass
    graded = [grade_turn(r) for r in rows]
    summary = {
        "turns": len(graded),
        "avg": mean([g.get("rubric_avg", 0.0) for g in graded]) if graded else 0.0,
        "min": min([g.get("rubric_avg", 0.0) for g in graded]) if graded else 0.0,
        "max": max([g.get("rubric_avg", 0.0) for g in graded]) if graded else 0.0,
    }
    with outp.open("w", encoding="utf-8") as f:
        json.dump({"summary": summary, "turns": graded}, f, indent=2)


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python tools/e2e_grade.py runtime/logs/e2e/20250808_123456")
        sys.exit(1)
    main(sys.argv[1])


