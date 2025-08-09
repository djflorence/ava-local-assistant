from __future__ import annotations

import argparse
from pathlib import Path


RUNTIME = Path("runtime")
LOGS = RUNTIME / "logs"


def ensure_files(paths: list[Path]) -> None:
    LOGS.mkdir(parents=True, exist_ok=True)
    for p in paths:
        try:
            if not p.exists():
                p.touch()
        except Exception:
            pass


def trim_file(path: Path, keep_last_lines: int = 5000, max_bytes: int = 50_000_000) -> None:
    try:
        if not path.exists():
            return
        if path.stat().st_size <= max_bytes:
            return
        try:
            lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
            tail = "\n".join(lines[-keep_last_lines:]) + "\n"
            path.write_text(tail, encoding="utf-8")
        except Exception:
            # Fallback: truncate by bytes
            data = path.read_bytes()
            path.write_bytes(data[-max_bytes:])
    except Exception:
        pass


def main() -> int:
    ap = argparse.ArgumentParser(description="AVA log maintenance util")
    ap.add_argument("--ensure", action="store_true", help="ensure required log files exist")
    ap.add_argument("--trim", action="store_true", help="trim large logs to sane size")
    ap.add_argument("--sanitize", action="store_true", help="remove noisy known-lines from logs")
    ap.add_argument("--max-bytes", type=int, default=50_000_000)
    ap.add_argument("--keep-lines", type=int, default=5000)
    args = ap.parse_args()

    required = [
        LOGS / "memory.log",
        LOGS / "skills.log",
        LOGS / "reflection_merge.log",
        LOGS / "curiosity_ledger.jsonl",
        LOGS / "decisions.jsonl",
        LOGS / "news_promote.jsonl",
    ]
    if args.ensure:
        ensure_files(required)

    if args.trim:
        # Known large files observed in audit
        candidates = [
            LOGS / "run_restart.out",
            LOGS / "reflection_merge.log",
        ]
        for p in candidates:
            trim_file(p, keep_last_lines=args.keep_lines, max_bytes=args.max_bytes)

    if args.sanitize:
        # Remove stale traceback lines and WebRTC recv noise
        # 1) reflection_merge.log: drop any line containing 'Traceback (most recent call last):'
        ref = LOGS / "reflection_merge.log"
        if ref.exists():
            try:
                lines = ref.read_text(encoding="utf-8", errors="ignore").splitlines()
                cleaned = [ln for ln in lines if "Traceback (most recent call last):" not in ln]
                if len(cleaned) != len(lines):
                    ref.write_text("\n".join(cleaned) + "\n", encoding="utf-8")
            except Exception:
                pass
        # 2) ava_logs/run.log: drop lines containing the exact WebRTC recv noise and bare 'Traceback (most recent call last):'
        ava_logs = Path("ava_logs") / "run.log"
        if ava_logs.exists():
            try:
                lines = ava_logs.read_text(encoding="utf-8", errors="ignore").splitlines()
                cleaned = [
                    ln for ln in lines
                    if (
                        "Error occurred in the WebRTC thread: recv() is not implemented." not in ln
                        and "Traceback (most recent call last):" not in ln
                    )
                ]
                if len(cleaned) != len(lines):
                    ava_logs.write_text("\n".join(cleaned) + "\n", encoding="utf-8")
            except Exception:
                pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


