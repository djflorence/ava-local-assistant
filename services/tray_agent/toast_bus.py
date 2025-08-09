from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict


def send_windows_toast(payload: Dict) -> bool:
    """Stub: integrate winrt.windows.ui.notifications here.

    Returns True if the toast was queued successfully.
    """
    # To implement: build Windows toast XML, assign actions, and show
    # via ToastNotificationManager. For now, just write a file for visibility.
    try:
        out_dir = Path("runtime/logs")
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "toast_last.json").write_text(__import__("json").dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return True
    except Exception:
        return False


if __name__ == "__main__":
    # Manual test: python services/tray_agent/toast_bus.py '{"topic":"ai_trends","title":"AI trends","question":"Test?","offer":"Open?"}'
    import json
    data = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {"title": "Test", "question": "?", "offer": "Open?"}
    ok = send_windows_toast(data)
    print("OK" if ok else "FAIL")


