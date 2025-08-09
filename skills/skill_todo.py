# -*- coding: utf-8 -*-
from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Any, Dict, List, Tuple, Optional

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True, parents=True)
STORE_PATH = DATA_DIR / "todos.json"


@dataclass
class Task:
    id: int
    title: str
    status: str = "open"   # "open" | "done"
    created_at: str = datetime.utcnow().isoformat(timespec="seconds") + "Z"
    due: Optional[str] = None   # free text or YYYY-MM-DD
    priority: Optional[str] = None  # "low" | "med" | "high"

    def short(self) -> str:
        bits = [self.title]
        if self.priority:
            bits.append(f"[{self.priority}]")
        if self.due:
            bits.append(f"(due {self.due})")
        if self.status == "done":
            bits.append("✓")
        return " ".join(bits)


class TodoStore:
    """
    Lightweight JSON store.
    Structure:
      {
        "<session_id>": {
           "next_id": 3,
           "tasks": [ Task, ... ]
        },
        ...
      }
    """
    def __init__(self, path: Path):
        self.path = path
        self.data: Dict[str, Dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        try:
            if self.path.exists():
                self.data = json.loads(self.path.read_text(encoding="utf-8"))
            else:
                self.data = {}
        except Exception:
            self.data = {}

    def _save(self) -> None:
        try:
            self.path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _bucket(self, session_id: str) -> Dict[str, Any]:
        b = self.data.setdefault(session_id, {"next_id": 1, "tasks": []})
        b.setdefault("next_id", 1)
        b.setdefault("tasks", [])
        return b

    def list(self, session_id: str, which: str = "open") -> List[Task]:
        b = self._bucket(session_id)
        items = [Task(**t) for t in b["tasks"]]
        if which == "all":
            return items
        if which == "done":
            return [t for t in items if t.status == "done"]
        return [t for t in items if t.status != "done"]

    def add(self, session_id: str, task: Task) -> Task:
        b = self._bucket(session_id)
        task.id = b["next_id"]
        b["next_id"] += 1
        b["tasks"].append(asdict(task))
        self._save()
        return task

    def get(self, session_id: str, task_id: int) -> Optional[Task]:
        b = self._bucket(session_id)
        for t in b["tasks"]:
            if int(t["id"]) == int(task_id):
                return Task(**t)
        return None

    def update(self, session_id: str, task: Task) -> bool:
        b = self._bucket(session_id)
        for i, t in enumerate(b["tasks"]):
            if int(t["id"]) == int(task.id):
                b["tasks"][i] = asdict(task)
                self._save()
                return True
        return False

    def delete(self, session_id: str, task_id: int) -> bool:
        b = self._bucket(session_id)
        before = len(b["tasks"])
        b["tasks"] = [t for t in b["tasks"] if int(t["id"]) != int(task_id)]
        self._save()
        return len(b["tasks"]) < before

    def clear(self, session_id: str, which: str = "done") -> int:
        b = self._bucket(session_id)
        if which == "all":
            n = len(b["tasks"])
            b["tasks"] = []
            b["next_id"] = 1
            self._save()
            return n
        before = len(b["tasks"])
        b["tasks"] = [t for t in b["tasks"] if t.get("status") != "done"]
        self._save()
        return before - len(b["tasks"])


def _parse_add_text(raw: str) -> Task:
    """
    Parse:
      "Finish report due:2025-08-10 p:high"
    into Task(title, due, priority).
    """
    title_parts: List[str] = []
    due: Optional[str] = None
    prio: Optional[str] = None
    for tok in raw.split():
        low = tok.lower()
        if low.startswith("due:"):
            due = tok.split(":", 1)[1]
        elif low.startswith("p:") or low.startswith("prio:"):
            prio = tok.split(":", 1)[1].lower()
            if prio not in {"low", "med", "high"}:
                prio = "med"
        else:
            title_parts.append(tok)
    title = " ".join(title_parts).strip() or raw.strip()
    return Task(id=0, title=title, due=due, priority=prio)


def _render_tasks(tasks: List[Task]) -> str:
    if not tasks:
        return "_(no tasks)_"
    lines = [f"- **#{t.id}**: {t.short()}" for t in tasks]
    return "\n".join(lines)


def _parse_due_date(s: Optional[str]) -> Optional[date]:
    if not s:
        return None
    try:
        # Accept YYYY-MM-DD only; ignore other free text
        if len(s) == 10:
            return datetime.strptime(s, "%Y-%m-%d").date()
    except Exception:
        return None
    return None


class Skill:
    name = "todo"
    version = "1.1"
    description = "Personal task list. Add/list/done/delete/clear/rename."
    commands = ["/todo", "/tasks"]
    enabled = True

    def can_handle(self, command: str) -> bool:
        c = command.lower()
        return any(c.startswith(cmd) for cmd in self.commands)

    def help(self) -> str:
        return (
            "Usage:\n"
            "  /todo add <text> [due:YYYY-MM-DD] [p:low|med|high]\n"
            "  /todo list [open|done|all]\n"
            "  /todo done <id>\n"
            "  /todo delete <id>\n"
            "  /todo rename <id> <new title>\n"
            "  /todo clear [done|all]\n"
            "Aliases: /tasks ...\n"
            "Example: /todo add Finish report due:2025-08-10 p:high"
        )

    # -------- awareness hooks (optional) --------
    def status(self, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Return quick counters for an awareness banner."""
        session_id = str(context.get("session_id", "default"))
        store = TodoStore(STORE_PATH)
        all_tasks = store.list(session_id, which="all")
        if not all_tasks:
            return {"open": 0, "done": 0, "overdue": 0, "due_today": 0, "due_soon": 0}

        today = date.today()
        soon_cutoff = today + timedelta(days=2)
        open_cnt = sum(1 for t in all_tasks if t.status != "done")
        done_cnt = len(all_tasks) - open_cnt
        overdue = 0
        due_today = 0
        due_soon = 0
        for t in all_tasks:
            if t.status == "done":
                continue
            d = _parse_due_date(t.due)
            if not d:
                continue
            if d < today:
                overdue += 1
            elif d == today:
                due_today += 1
            elif today < d <= soon_cutoff:
                due_soon += 1
        return {
            "open": open_cnt,
            "done": done_cnt,
            "overdue": overdue,
            "due_today": due_today,
            "due_soon": due_soon,
        }

    def on_startup(self, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """One-time digest; UI can show this as a banner."""
        s = self.status(context) or {}
        open_cnt = s.get("open", 0)
        overdue = s.get("overdue", 0)
        due_today = s.get("due_today", 0)
        if open_cnt == 0:
            msg = "No open tasks."
        else:
            parts = [f"You have {open_cnt} open task(s)"]
            details = []
            if overdue:
                details.append(f"{overdue} overdue")
            if due_today:
                details.append(f"{due_today} due today")
            if details:
                parts.append("— " + ", ".join(details))
            msg = " ".join(parts) + "."
        return {"digest": msg}

    # ------------- main command handler -------------
    def run(self, text: str, context: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
        session_id = str(context.get("session_id", "default"))
        store = TodoStore(STORE_PATH)

        parts = text.split(maxsplit=2)
        if len(parts) == 1 or parts[1].lower() in {"help", "-h", "--help"}:
            return (self.help(), {"ok": True})

        cmd = parts[1].lower()

        if cmd == "add":
            if len(parts) < 3 or not parts[2].strip():
                return ("Format: /todo add <text> [due:YYYY-MM-DD] [p:low|med|high]", {"ok": False})
            task = _parse_add_text(parts[2])
            task = store.add(session_id, task)
            return (f"➕ Added **#{task.id}**: {task.short()}", {"ok": True, "id": task.id})

        if cmd == "list":
            which = "open"
            if len(parts) >= 3:
                arg = parts[2].strip().lower()
                if arg in {"open", "done", "all"}:
                    which = arg
            tasks = store.list(session_id, which=which)
            return (f"**Tasks ({which})**\n" + _render_tasks(tasks), {"ok": True, "count": len(tasks)})

        if cmd == "done":
            if len(parts) < 3:
                return ("Format: /todo done <id>", {"ok": False})
            try:
                tid = int(parts[2].strip())
            except ValueError:
                return ("Task id must be a number.", {"ok": False})
            task = store.get(session_id, tid)
            if not task:
                return (f"Task #{tid} not found.", {"ok": False})
            task.status = "done"
            store.update(session_id, task)
            return (f"✅ Marked **#{task.id}** done.", {"ok": True, "id": task.id})

        if cmd == "delete":
            if len(parts) < 3:
                return ("Format: /todo delete <id>", {"ok": False})
            try:
                tid = int(parts[2].strip())
            except ValueError:
                return ("Task id must be a number.", {"ok": False})
            if store.delete(session_id, tid):
                return (f"🗑️ Deleted **#{tid}**.", {"ok": True, "id": tid})
            return (f"Task #{tid} not found.", {"ok": False})

        if cmd == "rename":
            if len(parts) < 3:
                return ("Format: /todo rename <id> <new title>", {"ok": False})
            tail = parts[2].strip()
            first, _, rest = tail.partition(" ")
            if not rest:
                return ("Provide a new title after the id.", {"ok": False})
            try:
                tid = int(first)
            except ValueError:
                return ("Task id must be a number.", {"ok": False})
            task = store.get(session_id, tid)
            if not task:
                return (f"Task #{tid} not found.", {"ok": False})
            task.title = rest.strip()
            store.update(session_id, task)
            return (f"✏️ Renamed **#{task.id}** to: {task.title}", {"ok": True, "id": task.id})

        if cmd == "clear":
            which = "done"
            if len(parts) >= 3 and parts[2].strip().lower() in {"done", "all"}:
                which = parts[2].strip().lower()
            n = store.clear(session_id, which=which)
            return (f"🧹 Cleared {n} task(s) ({which}).", {"ok": True, "cleared": n, "which": which})

        # Unknown subcommand
        return (self.help(), {"ok": False})
