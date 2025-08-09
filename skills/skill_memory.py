# -*- coding: utf-8 -*-
from typing import Any, Dict, Tuple, List

class Skill:
    name = "memory"
    version = "1.1"
    description = "Search/add to conversational memory (Chroma)."
    commands = ["/mem"]
    enabled = True

    def can_handle(self, command: str) -> bool:
        return command.lower().startswith("/mem")

    def help(self) -> str:
        return (
            "Usage:\n"
            "- /mem search <query> [k=5]\n"
            "- /mem add <text>\n"
            "Examples:\n"
            "  /mem search favorite color k=3\n"
            "  /mem add Met with Sarah on Tuesday about onboarding"
        )

    def run(self, text: str, context: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
        memory = context.get("memory")
        if memory is None:
            return ("Memory is disabled or unavailable.", {"ok": False})

        parts = text.split(maxsplit=2)
        if len(parts) == 1 or parts[1].lower() == "help":
            return (self.help(), {"ok": True})

        sub = parts[1].lower()

        if sub == "search":
            if len(parts) < 3:
                return ("Format: /mem search <query> [k=5]", {"ok": False})
            tail = parts[2]
            k = 5
            if " k=" in tail:
                try:
                    ks = tail.split(" k=", 1)[1].strip().split()[0]
                    k = max(1, min(10, int(ks)))
                except Exception:
                    pass
                query = tail.split(" k=", 1)[0].strip()
            else:
                query = tail.strip()
            results = memory.retrieve(query, k=k) or []
            if not results:
                return ("No matches.", {"ok": True, "matches": 0})
            bullet = "\n".join(f"- {r}" for r in results)
            return (f"**Memory matches (top {k}):**\n{bullet}", {"ok": True, "matches": len(results)})

        if sub == "add":
            if len(parts) < 3:
                return ("Format: /mem add <text>", {"ok": False})
            payload = parts[2].strip().strip('"')
            memory.add("user", payload)
            return (f"Added to memory: “{payload}”", {"ok": True})

        return (self.help(), {"ok": False})
