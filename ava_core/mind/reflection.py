from __future__ import annotations
import os, time
from dataclasses import dataclass
from typing import Optional, Dict, Any, List
from modules import memory as mem_mod  # reuse existing chroma wrapper

DEFAULT_BUDGET = int(os.getenv("REFLECTIONS_DAILY_BUDGET", "40") or 40)
SIM_THRESHOLD = float(os.getenv("REFLECTIONS_SIM_THRESHOLD", "0.28") or 0.28)

def _today_key() -> str:
    return time.strftime("%Y-%m-%d")

_DAILY_COUNT: Dict[str, int] = {}

@dataclass
class ReflectionConfig:
    daily_budget: int = DEFAULT_BUDGET
    sim_threshold: float = SIM_THRESHOLD
    collection_name: str = "mem_reflections"

class ReflectionManager:
    def __init__(self, config: Optional[ReflectionConfig] = None):
        self.cfg = config or ReflectionConfig()
        self._mem = mem_mod.get_or_create_collection(self.cfg.collection_name)

    def _within_budget(self) -> bool:
        today = _today_key()
        cnt = _DAILY_COUNT.get(today, 0)
        if cnt < self.cfg.daily_budget:
            _DAILY_COUNT[today] = cnt + 1
            return True
        return False

    def make_reflection(self, user_text: str, assistant_text: str) -> str:
        # Keep it brief and practical
        user_text = (user_text or "").strip()
        assistant_text = (assistant_text or "").strip()
        return (
            f"Reflection: The user said: '{user_text[:160]}'. "
            f"I answered concisely and should next time verify assumptions explicitly and reference any relevant prior facts."
        )

    def save_reflection(self, text: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        if not text:
            return
        try:
            self._mem.add(ids=[str(time.time())], documents=[text], metadatas=[metadata or {"source": "reflection", "weight": 0.75}])
        except Exception:
            pass

    def retrieve_similar(self, query: str, k: int = 3) -> List[str]:
        try:
            res = self._mem.query(query_texts=[query], n_results=max(1, k), include=["documents", "distances"])
            docs = (res.get("documents") or [[]])[0]
            dists = (res.get("distances") or [[]])[0]
            out = []
            for d, dist in zip(docs, dists):
                # Chroma returns smaller distance for closer; use simple gate
                # If distance missing, include conservatively
                if dist is None or dist <= (1.0 - self.cfg.sim_threshold):
                    out.append(d)
            return out
        except Exception:
            return []


