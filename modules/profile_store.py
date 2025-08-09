from pathlib import Path
import json, threading

class ProfileStore:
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
        self.path.write_text(json.dumps(self._data, indent=2, ensure_ascii=False), encoding="utf-8")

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
        if not self._data: return ""
        return "\n".join(f"- {k}: {v}" for k, v in self._data.items())
