from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Optional


RUNTIME_DIR = Path("runtime")
STATE_DIR = RUNTIME_DIR / "state"
LOGS_DIR = RUNTIME_DIR / "logs"
STATE_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)


def _load_state() -> dict:
    p = STATE_DIR / "curiosity_state.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_state(d: dict) -> None:
    p = STATE_DIR / "curiosity_state.json"
    try:
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def _now() -> float:
    return time.time()


def _winsdk_available() -> bool:
    try:
        import winsdk.windows.ui.notifications  # type: ignore
        import winsdk.windows.data.xml.dom  # type: ignore
        return True
    except Exception:
        return False


def _toast_with_winsdk(title: str, body_lines: list[str]) -> bool:
    try:
        from winsdk.windows.ui.notifications import ToastNotificationManager, ToastNotification  # type: ignore
        from winsdk.windows.data.xml.dom import XmlDocument  # type: ignore

        # Minimal template with title + body lines
        # Using XML payload for compatibility; actions require a COM activator/AUMID which we omit for now
        lines_xml = "".join([f"<text>{title}</text>"] + [f"<text>{l}</text>" for l in body_lines])
        xml = f"""
        <toast activationType='foreground'>
          <visual>
            <binding template='ToastGeneric'>
              {lines_xml}
            </binding>
          </visual>
        </toast>
        """
        xdoc = XmlDocument()
        xdoc.load_xml(xml)
        notifier = ToastNotificationManager.create_toast_notifier("AVA.Core")
        notifier.show(ToastNotification(xdoc))
        return True
    except Exception:
        return False


def _toast_fallback_file(payload: dict) -> bool:
    try:
        out = LOGS_DIR / "toast_last.json"
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return True
    except Exception:
        return False


def _log_overlay(payload: dict) -> None:
    try:
        (LOGS_DIR / "overlay_last.json").write_text(
            json.dumps({"ts": time.time(), "payload": payload}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def _ensure_project_on_sys_path() -> None:
    try:
        root = Path(__file__).resolve().parents[2]
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
    except Exception:
        pass


def _show_overlay(payload: dict) -> bool:
    """Best-effort tray overlay with buttons when toasts are suppressed or actions unavailable."""
    try:
        import tkinter as tk
        import webbrowser

        _ensure_project_on_sys_path()
        try:
            from ava_core.mind.curiosity import set_topic_muted  # type: ignore
        except Exception:
            set_topic_muted = None  # type: ignore

        root = tk.Tk()
        root.title("AVA • Curiosity")
        root.attributes("-topmost", True)
        root.geometry("380x160+20+20")

        title = str(payload.get("title", "AVA"))
        q = str(payload.get("question", ""))
        offer = str(payload.get("offer", ""))
        topic = str(payload.get("topic", ""))

        tk.Label(root, text=title, font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=10, pady=(10, 2))
        tk.Label(root, text=q, wraplength=360, justify="left").pack(anchor="w", padx=10)
        tk.Label(root, text=offer, fg="#666", wraplength=360, justify="left").pack(anchor="w", padx=10, pady=(0, 8))

        btns = tk.Frame(root)
        btns.pack(fill="x", padx=10, pady=6)

        def do_open_chat():
            try:
                webbrowser.open("http://localhost:8517")
            except Exception:
                pass
            root.destroy()

        def do_snooze():
            st = _load_state()
            st["snooze_until"] = _now() + 3600.0
            _save_state(st)
            root.destroy()

        def do_mute():
            try:
                if set_topic_muted and topic:
                    set_topic_muted(topic, True)
            except Exception:
                pass
            root.destroy()

        tk.Button(btns, text="Open Chat", command=do_open_chat).pack(side="left", padx=4)
        tk.Button(btns, text="Snooze 1h", command=do_snooze).pack(side="left", padx=4)
        tk.Button(btns, text="Mute topic", command=do_mute).pack(side="left", padx=4)

        # Auto-close after 12s
        root.after(12000, lambda: root.destroy())
        _log_overlay(payload)
        root.mainloop()
        return True
    except Exception:
        _log_overlay({"error": "overlay_failed", "payload": payload})
        return False


def post_toast(payload: dict, ignore_focus_assist: bool = True) -> bool:
    title = str(payload.get("title", "AVA"))
    q = str(payload.get("question", ""))
    offer = str(payload.get("offer", ""))
    body_lines = [l for l in [q, offer] if l]
    if _winsdk_available():
        ok = _toast_with_winsdk(title, body_lines)
        # Always write a copy for logs regardless of API path
        _toast_fallback_file(payload)
        if ok:
            return True
    # Fallback to overlay; if overlay fails, at least write the file
    shown = _show_overlay(payload)
    if not shown:
        return _toast_fallback_file(payload)
    return True


def _format_body_for_console(payload: dict) -> str:
    return f"{payload.get('title')}: {payload.get('question')} — {payload.get('offer')}"


def run_once(ignore_focus_assist: bool = True, force: bool = False) -> Optional[dict]:
    # Ensure project root in sys.path for module imports
    try:
        root = Path(__file__).resolve().parents[2]
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
    except Exception:
        pass
    # Lazy-import engine to keep agent import light
    from ava_core.mind.curiosity import CuriosityEngine, CuriosityConfig
    eng = CuriosityEngine(CuriosityConfig())

    # Snooze gate
    st = _load_state()
    snooze_until = float(st.get("snooze_until", 0) or 0)
    if _now() < snooze_until:
        return None

    payload = eng.maybe_ping(PAD=(0.0, 0.0, 1.0), context="idle")
    if not payload and force:
        # Test path: bypass budgets/gaps; pick any eligible topic or default
        try:
            elig = eng._eligible_topics()  # type: ignore[attr-defined]
            topic = elig[0] if elig else "ai_trends"
        except Exception:
            topic = "ai_trends"
        payload = eng.build_payload(topic)
        # Write synthetic ledger row for visibility
        try:
            from ava_core.mind.curiosity import _append_jsonl, LEDGER_PATH, _midnight_epoch  # type: ignore
            _append_jsonl(LEDGER_PATH, {
                "ts": time.time(),
                "midnight": _midnight_epoch(),
                "topic": topic,
                "delivered": False,
                "clicked": False,
                "muted": False,
                "context": "forced",
                "mood_P": 0.0,
                "mood_A": 0.0,
            })
        except Exception:
            pass
    if not payload:
        return None

    delivered = post_toast(payload, ignore_focus_assist=ignore_focus_assist)
    try:
        # Record delivery outcome
        topic = str(payload.get("topic") or "")
        if topic:
            eng.record_delivery(topic, delivered)
    except Exception:
        pass
    # Also mirror to console
    try:
        print(_format_body_for_console(payload))
    except Exception:
        pass
    return payload


def main() -> int:
    ap = argparse.ArgumentParser(description="AVA curiosity tray agent")
    ap.add_argument("--once", action="store_true", help="Run one iteration and exit")
    ap.add_argument("--interval-seconds", type=int, default=300, help="Loop interval (default 300s)")
    ap.add_argument("--ignore-focus-assist", action="store_true", default=True, help="Attempt to post even if Focus Assist active")
    ap.add_argument("--snooze-1h", action="store_true", help="Set snooze for 1 hour and exit")
    ap.add_argument("--force", action="store_true", help="Bypass budgets/gaps for testing")
    args = ap.parse_args()

    if args.snooze_1h:
        st = _load_state()
        st["snooze_until"] = _now() + 3600.0
        _save_state(st)
        print("Snoozed for 1 hour")
        return 0

    if args.once:
        run_once(ignore_focus_assist=args.ignore_focus_assist, force=args.force)
        return 0

    # Loop
    while True:
        try:
            run_once(ignore_focus_assist=args.ignore_focus_assist)
        except Exception:
            pass
        time.sleep(max(30, int(args.interval_seconds)))


if __name__ == "__main__":
    sys.exit(main())


