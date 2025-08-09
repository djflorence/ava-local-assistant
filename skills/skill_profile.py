# -*- coding: utf-8 -*-
from typing import Any, Dict, Tuple

class Skill:
    name = "profile"
    version = "1.1"
    description = "Get/set user profile facts. Keys are dotted (e.g., user.location)."
    commands = ["/profile"]
    enabled = True

    def can_handle(self, command: str) -> bool:
        return command.lower().startswith("/profile")

    def help(self) -> str:
        return (
            "Usage:\n"
            "- /profile show\n"
            "- /profile get <key>\n"
            "- /profile set <key>=<value>\n"
            "- /profile delete <key>\n"
            "Example: /profile set user.location=MA"
        )

    def run(self, text: str, context: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
        profile = context.get("profile")
        if profile is None:
            return ("Profile store not available.", {"ok": False})

        parts = text.split(maxsplit=2)
        if len(parts) == 1 or parts[1].lower() == "help":
            return (self.help(), {"ok": True})

        sub = parts[1].lower()

        if sub == "show":
            return ("**Profile facts:**\n```json\n" + profile.dumps() + "\n```", {"ok": True})

        if sub == "get" and len(parts) >= 3:
            key = parts[2].strip()
            val = profile.get(key)
            return (f"`{key}` = **{val}**", {"ok": True, "key": key, "value": val})

        if sub == "set" and len(parts) >= 3:
            kv = parts[2].strip()
            if "=" not in kv:
                return ("Format: /profile set key=value", {"ok": False})
            k, v = kv.split("=", 1)
            k, v = k.strip(), v.strip()
            profile.set(k, v)
            return (f"Saved `{k}` = **{v}**", {"ok": True, "key": k, "value": v})

        if sub == "delete" and len(parts) >= 3:
            key = parts[2].strip()
            profile.delete(key)
            return (f"Deleted `{key}`", {"ok": True, "key": key})

        return (self.help(), {"ok": False})
