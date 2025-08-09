from __future__ import annotations

import json
import random
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import yaml


RUNTIME_DIR = Path("runtime")
STATE_DIR = RUNTIME_DIR / "state"
LOGS_DIR = RUNTIME_DIR / "logs"
LEDGER_PATH = LOGS_DIR / "curiosity_ledger.jsonl"
DECISIONS_PATH = LOGS_DIR / "decisions.jsonl"
NEWS_LEDGER_PATH = LOGS_DIR / "news_promote.jsonl"
CURIOSITY_PREFS_PATH = STATE_DIR / "curiosity.yaml"
TASTES_PATH = STATE_DIR / "tastes.yaml"


def _ensure_dirs() -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)


@dataclass
class CuriosityConfig:
    enable: bool = True
    tastes: List[str] = field(
        default_factory=lambda: [
            "ai_trends",
            "ai_news",
            "agi",
            "space_discoveries",
            "us_politics",
            "sci_fi",
        ]
    )
    daily_budget: int = 8
    min_gap_minutes: int = 30
    per_topic_cooldown_hours: int = 3
    mode: str = "ask_and_offer"
    quiet_hours: str = "none"
    never_on: List[str] = field(
        default_factory=lambda: [
            "clarifier",
            "admin",
            "risky",
            "bad_news",
            "high_contradiction",
        ]
    )
    # PAD-lite mood gate: P >= -0.1, A <= 0.6
    mood_gate_min_P: float = -0.1
    mood_gate_max_A: float = 0.6
    adaptive_throttle: bool = True
    adaptive_ignores_to_trigger: int = 3
    adaptive_reduced_budget: int = 2


def _read_yaml_safe(path: Path) -> Dict:
    try:
        if not path.exists():
            return {}
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        return {}


def _append_jsonl(path: Path, obj: Dict) -> None:
    try:
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")
    except Exception:
        pass
def _append_decision(kind: str, event: str, data: Dict) -> None:
    row = {
        "ts": time.time(),
        "kind": kind,
        "event": event,
        "data": data,
        "version": 1,
    }
    _append_jsonl(DECISIONS_PATH, row)



def _read_jsonl(path: Path, max_lines: int = 5000) -> List[Dict]:
    if not path.exists():
        return []
    rows: List[Dict] = []
    try:
        with path.open("r", encoding="utf-8", errors="ignore") as f:
            for i, line in enumerate(f):
                if i > max_lines:
                    break
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except Exception:
                    continue
    except Exception:
        return []
    return rows


def _midnight_epoch(ts: Optional[float] = None) -> int:
    t = int(ts or time.time())
    # Derive local midnight by flooring to days
    return t - (t % 86400)


def load_tastes() -> Dict[str, float]:
    _ensure_dirs()
    data = _read_yaml_safe(TASTES_PATH)
    weights: Dict[str, float] = {}
    topics = data.get("topics") or {}
    for k, v in topics.items():
        try:
            weights[k] = float(v)
        except Exception:
            continue
    # If empty, initialize defaults
    if not weights:
        weights = {
            "ai_trends": 1.0,
            "ai_news": 1.0,
            "agi": 1.0,
            "space_discoveries": 0.7,
            "us_politics": 0.5,
            "sci_fi": 0.8,
        }
        save_tastes(weights)
    return weights


def save_tastes(weights: Dict[str, float]) -> None:
    _ensure_dirs()
    doc = {
        "version": 1,
        "topics": weights,
        "muted": list((_read_yaml_safe(TASTES_PATH).get("muted") or [])),
        "updated_ts": time.time(),
    }
    TASTES_PATH.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")


def load_muted_topics() -> List[str]:
    data = _read_yaml_safe(TASTES_PATH)
    m = data.get("muted") or []
    return [str(x) for x in m]


def set_topic_muted(topic: str, muted: bool) -> None:
    doc = _read_yaml_safe(TASTES_PATH)
    muted_list = set([str(x) for x in (doc.get("muted") or [])])
    if muted:
        muted_list.add(topic)
    else:
        muted_list.discard(topic)
    doc["muted"] = sorted(muted_list)
    doc["updated_ts"] = time.time()
    _ensure_dirs()
    TASTES_PATH.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")


def daily_stats(now_ts: Optional[float] = None) -> Dict[str, int]:
    rows = _read_jsonl(LEDGER_PATH, max_lines=20000)
    mid = _midnight_epoch(now_ts)
    day_rows = [r for r in rows if int(r.get("midnight", 0)) == mid]
    out = {
        "count_total": len(day_rows),
        "count_delivered": sum(1 for r in day_rows if r.get("delivered")),
        "count_clicked": sum(1 for r in day_rows if r.get("clicked")),
        "count_ignored": sum(1 for r in day_rows if (r.get("delivered") and not r.get("clicked")))
    }
    return out


def last_ping_ts() -> Optional[float]:
    rows = _read_jsonl(LEDGER_PATH, max_lines=5000)
    for r in reversed(rows):
        if "ts" in r:
            try:
                return float(r["ts"])  # seconds
            except Exception:
                continue
    return None


class CuriosityEngine:
    def __init__(self, config: Optional[CuriosityConfig] = None) -> None:
        _ensure_dirs()
        self.config = config or CuriosityConfig()
        # Optional file-based overrides (runtime/state/curiosity.yaml)
        try:
            if CURIOSITY_PREFS_PATH.exists():
                raw = yaml.safe_load(CURIOSITY_PREFS_PATH.read_text(encoding="utf-8")) or {}
                if isinstance(raw, dict):
                    self.config.daily_budget = int(raw.get("daily_budget", self.config.daily_budget))
                    self.config.min_gap_minutes = int(raw.get("min_gap_minutes", self.config.min_gap_minutes))
                    self.config.per_topic_cooldown_hours = int(raw.get("per_topic_cooldown_hours", self.config.per_topic_cooldown_hours))
        except Exception:
            pass
        self.weights = load_tastes()
        self.muted = set(load_muted_topics())

    # -------------- Selection & Gates --------------
    def _eligible_topics(self, now_ts: Optional[float] = None) -> List[str]:
        topics = [t for t, w in self.weights.items() if w > 0.0 and t not in self.muted]
        # Apply per-topic cooldown by reading ledger
        cooldown_s = max(0, int(self.config.per_topic_cooldown_hours)) * 3600
        if cooldown_s <= 0:
            return topics
        rows = _read_jsonl(LEDGER_PATH, max_lines=10000)
        cutoff = (now_ts or time.time()) - cooldown_s
        recent = {r.get("topic") for r in rows if (r.get("topic") and float(r.get("ts", 0)) >= cutoff)}
        return [t for t in topics if t not in recent]

    def _pick_topic_weighted(self, eligible: List[str]) -> Optional[str]:
        if not eligible:
            return None
        pool = []
        for t in eligible:
            w = float(self.weights.get(t, 0.0) or 0.0)
            # clamp minimal positive to avoid zero-prob topics
            if w <= 0.0:
                continue
            pool.append((t, w))
        if not pool:
            return None
        # Weighted random choice
        total = sum(w for _, w in pool)
        r = random.random() * total
        upto = 0.0
        for t, w in pool:
            if upto + w >= r:
                return t
            upto += w
        return pool[-1][0]

    def _budget_ok(self, now_ts: Optional[float] = None) -> bool:
        stats = daily_stats(now_ts)
        budget = int(self.config.daily_budget)
        if self.config.adaptive_throttle and stats.get("count_ignored", 0) >= int(self.config.adaptive_ignores_to_trigger):
            budget = min(budget, int(self.config.adaptive_reduced_budget))
        return stats.get("count_total", 0) < budget

    def _gap_ok(self, now_ts: Optional[float] = None) -> bool:
        gap_min = int(self.config.min_gap_minutes)
        last_ts = last_ping_ts()
        if last_ts is None:
            return True
        return (now_ts or time.time()) - last_ts >= gap_min * 60

    def _mood_ok(self, PAD: Optional[Tuple[float, float, float]]) -> bool:
        if not PAD:
            return True
        P, A, _D = PAD
        return (P >= self.config.mood_gate_min_P) and (A <= self.config.mood_gate_max_A)

    def _context_ok(self, context: Optional[str]) -> bool:
        if not context:
            return True
        return context not in set(self.config.never_on)

    # -------------- Payloads --------------
    def build_title(self, topic: str) -> str:
        mapping = {
            "ai_trends": "AI trends",
            "ai_news": "AI news",
            "agi": "AGI",
            "space_discoveries": "Space discoveries",
            "us_politics": "US politics",
            "sci_fi": "Sci‑fi",
        }
        return mapping.get(topic, topic)

    def build_question_offer(self, topic: str) -> Tuple[str, str]:
        # Short copy per spec; keep under char limits
        examples = {
            "ai_trends": ("Tiny question: agents useful yet—or just louder?", "Skim today’s agent evals?"),
            "ai_news": ("Quick peek: a new red‑team report dropped—curious?", "Open the short brief?"),
            "agi": ("Your bet: iterative AGI or a big jump?", "Open compare‑notes thread?"),
            "space_discoveries": ("JWST found odd early galaxies—30s version?", "Open the snapshot?"),
            "us_politics": ("Budget talk heating up—want a 60s neutral run?", "Open fact‑only brief?"),
            "sci_fi": ("Off‑duty brain: fresh novella rec or skip?", "Show the rec?"),
        }
        return examples.get(topic, ("Quick thought—interested?", "Open a brief?"))

    def build_payload(self, topic: str) -> Dict:
        title = f"{self.build_title(topic)}"
        q, offer = self.build_question_offer(topic)
        payload = {
            "topic": topic,
            "title": title,
            "question": q,
            "offer": offer,
            "actions": [
                {"id": "open_chat", "label": "Open Chat", "deeplink": "ava://open?topic=" + topic},
                {"id": "snooze", "label": "Snooze 1h"},
                {"id": "mute_topic", "label": "Mute topic"},
            ],
        }
        return payload

    # -------------- Public API --------------
    def maybe_ping(
        self,
        PAD: Optional[Tuple[float, float, float]] = None,
        context: Optional[str] = None,
    ) -> Optional[Dict]:
        now_ts = time.time()
        if not self.config.enable:
            return None
        if not self._mood_ok(PAD):
            return None
        if not self._context_ok(context):
            return None
        if not self._budget_ok(now_ts):
            return None
        if not self._gap_ok(now_ts):
            return None
        topic = self._pick_topic_weighted(self._eligible_topics(now_ts))
        if not topic:
            return None
        payload = self.build_payload(topic)
        self._write_ledger({
            "ts": now_ts,
            "midnight": _midnight_epoch(now_ts),
            "topic": topic,
            "delivered": False,  # updated by tray when actually shown
            "clicked": False,
            "muted": topic in self.muted,
            "context": context,
            "mood_P": PAD[0] if PAD else None,
            "mood_A": PAD[1] if PAD else None,
        })
        return payload

    def record_delivery(self, topic: str, delivered: bool) -> None:
        self._write_ledger({
            "ts": time.time(),
            "midnight": _midnight_epoch(),
            "topic": topic,
            "event": "delivered",
            "delivered": bool(delivered),
        })

    def record_click(self, topic: str, action: str) -> None:
        self._write_ledger({
            "ts": time.time(),
            "midnight": _midnight_epoch(),
            "topic": topic,
            "event": "clicked",
            "action": action,
            "clicked": True,
        })

    def record_mute(self, topic: str, muted: bool) -> None:
        set_topic_muted(topic, muted)
        self._write_ledger({
            "ts": time.time(),
            "midnight": _midnight_epoch(),
            "topic": topic,
            "event": "mute_changed",
            "muted": bool(muted),
        })

    def stats_today(self) -> Dict[str, int]:
        return daily_stats()

    def _write_ledger(self, row: Dict) -> None:
        _ensure_dirs()
        _append_jsonl(LEDGER_PATH, row)
        # Mirror to decisions log for uniform observability
        evt = str(row.get("event")) if row.get("event") else "log"
        try:
            _append_decision("curiosity", evt, row)
        except Exception:
            pass


# Optional: minimal memory promotion scaffolding (news -> memory)
def promote_news_item(
    title: str,
    url: str,
    published_date: str,
    topic: str,
    sources: Optional[List[str]] = None,
    reason: str = "cited+engaged",
) -> bool:
    """Promote a news item into a dedicated `mem_news` Chroma collection with provenance.

    Returns True on success, False otherwise.
    """
    """Apply caps and record a ledger entry; on success write to mem_news collection.

    Caps (default per spec):
      - Total ≤5 promotions/day; ≤2 per topic/day; ≥20 minutes between promotions
      - US politics requires at least two independent sources
    """
    try:
        # Basic validations
        if topic == "us_politics" and len(sources or []) < 2:
            _append_jsonl(NEWS_LEDGER_PATH, {
                "ts": time.time(),
                "midnight": _midnight_epoch(),
                "ok": False,
                "reason": "insufficient_sources",
                "topic": topic,
                "title": title,
                "url": url,
            })
            return False

        # Load recent news ledger for caps
        rows = _read_jsonl(NEWS_LEDGER_PATH, max_lines=20000)
        mid = _midnight_epoch()
        day = [r for r in rows if int(r.get("midnight", 0)) == mid and r.get("ok")]
        total_today = len(day)
        per_topic_today = sum(1 for r in day if r.get("topic") == topic)
        # Enforce min gap 20 min since last success
        last_ts = 0.0
        for r in reversed(rows):
            if r.get("ok"):
                try:
                    last_ts = float(r.get("ts", 0.0) or 0.0)
                except Exception:
                    pass
                break
        if total_today >= 5 or per_topic_today >= 2 or (time.time() - last_ts) < (20 * 60):
            _append_jsonl(NEWS_LEDGER_PATH, {
                "ts": time.time(),
                "midnight": mid,
                "ok": False,
                "reason": "caps_exceeded_or_gap",
                "topic": topic,
                "title": title,
                "url": url,
            })
            return False

        # Write to memory collection
        from modules import memory as _mem
        coll = "mem_news"
        store = _mem.Memory(collection_name=coll)
        doc = f"{title}\n{url}\nPublished: {published_date}\nTopic: {topic}"
        meta = {
            "kind": "news",
            "url": url,
            "published_date": published_date,
            "topic": topic,
            "sources": sources or [],
            "promotion_reason": reason,
            "ts": time.time(),
            "version": 1,
            "ttl_days": 90,
        }
        store.collection.add(ids=[str(time.time())], documents=[doc], metadatas=[meta])
        ok_row = {
            "ts": time.time(),
            "midnight": mid,
            "ok": True,
            "topic": topic,
            "title": title,
            "url": url,
        }
        _append_jsonl(NEWS_LEDGER_PATH, ok_row)
        _append_decision("news_promote", "added", ok_row)
        return True
    except Exception:
        _append_jsonl(NEWS_LEDGER_PATH, {
            "ts": time.time(),
            "midnight": _midnight_epoch(),
            "ok": False,
            "reason": "exception",
            "topic": topic,
            "title": title,
            "url": url,
        })
        return False


