from __future__ import annotations

from typing import TypedDict, Dict, Any, List, Tuple
import time


class MemoryAnswer(TypedDict):
    snippets: List[Dict[str, Any]]
    best: Dict[str, Any]
    conflicts: List[Tuple[Dict[str, Any], Dict[str, Any]]]


def _trust(source_type: str) -> float:
    order = {
        "persona": 1.0,
        "reflections": 0.9,
        "mem_news": 0.8,
        "recent_cache": 0.6,
        "local_rag": 0.5,
    }
    return float(order.get(source_type, 0.4))


def _recency_bonus(days: float) -> float:
    if days < 7:
        return 0.3
    if days < 30:
        return 0.15
    return 0.0


def _score(snippet: Dict[str, Any]) -> float:
    s = _trust(str(snippet.get("source_type", "")))
    try:
        days = float(snippet.get("age_days", 9999.0))
    except Exception:
        days = 9999.0
    s += _recency_bonus(days)
    s += float(snippet.get("topic_relevance", 0.0))  # 0..0.3
    s += float(snippet.get("engagement_bonus", 0.0))  # 0..0.2
    return s


def ask_memory(query: str, ctx: Dict[str, Any]) -> MemoryAnswer:
    """Return ranked memory snippets with a best pick and conflict markers.

    This is a minimal, deterministic scorer. It expects upstream retrieval
    to supply candidate snippets with keys: text, source_type, url?, date?, age_days?,
    topic_relevance?, engagement_bonus?.
    """
    # Upstream retrieval hook (plug real retrieval later)
    candidates: List[Dict[str, Any]] = ctx.get("candidates", [])  # type: ignore
    for sn in candidates:
        sn["score"] = _score(sn)

    # Sort by score desc
    ranked = sorted(candidates, key=lambda x: float(x.get("score", 0.0)), reverse=True)
    best = ranked[0] if ranked else {}

    # Simple contradiction detector stub: compare "claim_id" collisions with differing polarity
    conflicts: List[Tuple[Dict[str, Any], Dict[str, Any]]] = []
    seen = {}
    for sn in ranked:
        cid = sn.get("claim_id")
        pol = sn.get("polarity")
        if cid is None:
            continue
        if cid in seen and seen[cid] != pol:
            # Pair the first seen with current as a conflict
            other = next((x for x in ranked if x.get("claim_id") == cid and x is not sn), None)
            if other:
                conflicts.append((other, sn))
        else:
            seen[cid] = pol

    # Enforce news citation rule: when citing mem_news, require date+source in downstream reply
    if best.get("source_type") == "mem_news":
        best.setdefault("require_date_source", True)

    return MemoryAnswer(snippets=ranked, best=best, conflicts=conflicts)


