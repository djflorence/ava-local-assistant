from __future__ import annotations
import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, List, Dict, Optional, Tuple
import time

LOG_DIR = Path("runtime/logs"); LOG_DIR.mkdir(parents=True, exist_ok=True)
INTROSPECT_PATH = LOG_DIR / "introspection.jsonl"


@dataclass
class ReasonerResult:
    final_text: str
    rationale: str
    step_latencies_ms: Tuple[float, float]


class Reasoner:
    """Minimal Maker–Checker with two LLM calls (plan→critique→final).

    Design goals:
    - Toggleable; small latency tax (typically +200–300 ms depending on model)
    - Emits a 1–2 line rationale to introspection log for auditability
    - No new deps
    """

    def __init__(self, log_path: Path = INTROSPECT_PATH) -> None:
        self.log_path = log_path

    def _log(self, payload: Dict[str, Any]) -> None:
        try:
            rec = {"ts": datetime.utcnow().isoformat(), **payload}
            with self.log_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        except Exception:
            pass

    def _one_line(self, text: str, max_chars: int = 160) -> str:
        s = (text or "").replace("\n", " ").strip()
        return s[:max_chars]

    def run(
        self,
        client: Any,
        messages_for_api: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> ReasonerResult:
        # Step 1: Maker (plan + draft)
        t0 = time.perf_counter()
        maker_msgs = [
            {"role": "system", "content": "You are the Maker. Propose a brief plan and a short draft answer. Use headings: PLAN:, DRAFT:. Keep it concise."},
            *messages_for_api,
        ]
        mk = client.chat.completions.create(
            model="gpt-4o",
            messages=maker_msgs,
            temperature=temperature,
        )
        maker_text = mk.choices[0].message.content or ""
        t1 = time.perf_counter()

        # Step 2: Checker (critique + final)
        checker_msgs = [
            {"role": "system", "content": "You are the Checker. Critique the draft for accuracy and clarity, then provide FINAL:. Keep both sections short."},
            {"role": "user", "content": maker_text},
        ]
        ck = client.chat.completions.create(
            model="gpt-4o",
            messages=checker_msgs,
            temperature=max(0.2, min(temperature, 0.8)),
        )
        checker_text = ck.choices[0].message.content or ""
        t2 = time.perf_counter()

        # Extract FINAL and CRITIQUE short rationale
        final = checker_text
        rationale = ""
        try:
            up = checker_text.upper()
            if "FINAL:" in up:
                idx = up.index("FINAL:")
                final = checker_text[idx + len("FINAL:"):].strip()
            if "CRITIQUE:" in up:
                cidx = up.index("CRITIQUE:")
                segment = checker_text[cidx + len("CRITIQUE:"):]
                if "FINAL:" in up:
                    segment = checker_text[cidx + len("CRITIQUE:"): up.index("FINAL:")]
                rationale = self._one_line(segment)
        except Exception:
            final = checker_text
            rationale = self._one_line(checker_text)

        # Log
        self._log({
            "maker_len": len(maker_text or ""),
            "checker_len": len(checker_text or ""),
            "rationale": rationale,
            "latencies_ms": {
                "maker": (t1 - t0) * 1000.0,
                "checker": (t2 - t1) * 1000.0,
            }
        })

        return ReasonerResult(
            final_text=final.strip() or (maker_text.strip() or ""),
            rationale=rationale,
            step_latencies_ms=((t1 - t0) * 1000.0, (t2 - t1) * 1000.0),
        )


