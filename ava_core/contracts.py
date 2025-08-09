from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class TurnIds:
    thread_id: str
    turn_id: str
    audit_id: str


@dataclass
class Event:
    type: str
    ids: TurnIds
    data: Dict[str, Any]


