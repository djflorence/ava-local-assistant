from __future__ import annotations

import os
import re
from typing import List, Tuple


def _cheap_contradiction(a: str, b: str) -> bool:
    a = (a or "").lower()
    b = (b or "").lower()
    # very small heuristics: negate words and opposites
    neg = ["not ", "never ", "no ", "cannot ", "can't ", "fails ", "incorrect"]
    def polarity(text: str) -> int:
        p = 0
        for n in neg:
            if n in text:
                p += 1
        return p % 2
    # If both mention the same noun phrase and negation parity differs, flag
    # crude noun-like term extraction
    terms_a = set(re.findall(r"\b[a-z]{4,}\b", a))
    terms_b = set(re.findall(r"\b[a-z]{4,}\b", b))
    overlap = terms_a & terms_b
    if not overlap:
        return False
    return polarity(a) != polarity(b)


def find_conflicts(answer_text: str, snippet_texts: List[str], max_pairs: int = 2, allow_network: bool = False) -> List[Tuple[str, str]]:
    """Return up to max_pairs contradictory (answer,snippet) pairs.

    Heuristic, zero-cost by default. If allow_network is True and OPENAI_API_KEY is set,
    you can extend with a tiny classification call (not implemented here to keep latency minimal).
    """
    conflicts: List[Tuple[str, str]] = []
    for sn in snippet_texts:
        if _cheap_contradiction(answer_text, sn):
            conflicts.append((answer_text, sn))
            if len(conflicts) >= max_pairs:
                break
    return conflicts


