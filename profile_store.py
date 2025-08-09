from pathlib import Path
import json
import threading

class ProfileStore:
    """Simple, local key→value store for stable facts (e.g., user.name).
       Safe to include in prompts; not for secrets."""
    def __init__(self, path: str = "ava_profile.json"):
        self.path = Path(path)
        self._lock = threading.Lock()
        self._data = {}
        self._load()

    def _load(self):
        if self.path.exists():
            try:
                self._data = json.loads(self.path.read_text(encoding="utf-8"))
            except Exception:
                self._data = {}
        else:
            self._save()

    def _save(self):
        txt = json.dumps(self._data, indent=2, ensure_ascii=False)
        self.path.write_text(txt, encoding="utf-8")

    def set(self, key: str, value):
        with self._lock:
            self._data[key] = value
            self._save()

    def get(self, key: str, default=None):
        return self._data.get(key, default)

    def delete(self, key: str):
        with self._lock:
            if key in self._data:
                del self._data[key]
                self._save()

    def all(self):
        return dict(self._data)

    def export_for_prompt(self) -> str:
        """Format as bullet list for system prompt injection."""
        if not self._data:
            return ""
        lines = [f"- {k}: {v}" for k, v in self._data.items()]
        return "\n".join(lines)
