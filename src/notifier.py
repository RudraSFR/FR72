import os
import subprocess
import sys
import threading
import tkinter as tk
import webbrowser
from typing import Callable, Optional

DASHBOARD_URL = "http://127.0.0.1:5000"
_ALERT_LOCK = threading.Lock()
_LAST_ALERT_STATE = {"visible": False, "severity": "", "title": "", "message": ""}


def get_latest_alert_popup() -> dict:
    with _ALERT_LOCK:
        return dict(_LAST_ALERT_STATE)


def clear_alert_popup() -> None:
    with _ALERT_LOCK:
        _LAST_ALERT_STATE["visible"] = False


def open_dashboard(url: str = DASHBOARD_URL) -> None:
    try:
        webbrowser.open(url)
    except Exception:
        pass


def _show_center_white_popup(title: str, message: str, severity: str) -> None:
    """Shows a crisp white alert box in the center of the screen."""

    def _run_popup() -> None:
        try:
            win = tk.Tk()
            win.title(title)
            win.configure(bg="#ffffff")
            win.attributes("-topmost", True)
            win.resizable(False, False)

            w, h = 440, 195
            sw = win.winfo_screenwidth()
            sh = win.winfo_screenheight()
            x = max(0, (sw - w) // 2)
            y = max(0, (sh - h) // 2)
            win.geometry(f"{w}x{h}+{x}+{y}")

            accent = "#dc2626" if severity.upper() == "CRITICAL" else "#d97706"
            top_bar = tk.Frame(win, bg=accent, height=8)
            top_bar.pack(fill="x", side="top")

            body = tk.Frame(win, bg="#ffffff", padx=18, pady=14)
            body.pack(fill="both", expand=True)

            tk.Label(
                body,
                text=title,
                bg="#ffffff",
                fg=accent,
                font=("Segoe UI", 12, "bold"),
                anchor="w",
            ).pack(fill="x")

            tk.Label(
                body,
                text=str(message)[:280],
                bg="#ffffff",
                fg="#111827",
                font=("Segoe UI", 9),
                wraplength=400,
                justify="left",
                anchor="w",
            ).pack(fill="x", pady=(8, 12))

            btn_bar = tk.Frame(body, bg="#ffffff")
            btn_bar.pack(fill="x", side="bottom")

            def _open_and_close() -> None:
                open_dashboard(f"{DASHBOARD_URL}/alerts")
                win.destroy()

            tk.Button(
                btn_bar,
                text="Open Alerts",
                command=_open_and_close,
                bg="#111827",
                fg="#ffffff",
                bd=0,
                font=("Segoe UI", 9, "bold"),
                padx=12,
                pady=5,
            ).pack(side="left")

            tk.Button(
                btn_bar,
                text="Dismiss",
                command=win.destroy,
                bg="#e5e7eb",
                fg="#111827",
                bd=0,
                font=("Segoe UI", 9, "bold"),
                padx=12,
                pady=5,
            ).pack(side="right")

            win.after(12000, lambda: win.destroy() if win.winfo_exists() else None)
            win.mainloop()
        except Exception:
            pass

    threading.Thread(target=_run_popup, daemon=True).start()


def _send_right_dark_toast(title: str, message: str) -> bool:
    """Triggers a dark-styled Windows toast notification on the right edge."""
    try:
        from plyer import notification

        ico_base = getattr(sys, "_MEIPASS", os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
        icon_path = os.path.join(ico_base, "fr72.ico")
        kwargs = {
            "title": title,
            "message": str(message)[:240],
            "app_name": "FR72 Anti-Ransomware",
            "timeout": 10,
        }
        if os.path.exists(icon_path):
            kwargs["app_icon"] = icon_path
        notification.notify(**kwargs)
        return True
    except Exception:
        pass

    if os.name == "nt":
        safe_title = title.replace("'", "''")
        safe_msg = str(message)[:240].replace("'", "''")
        ps_cmd = (
            "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null; "
            "$template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02); "
            "$textNodes = $template.GetElementsByTagName('text'); "
            f"$textNodes.Item(0).AppendChild($template.CreateTextNode('{safe_title}')) > $null; "
            f"$textNodes.Item(1).AppendChild($template.CreateTextNode('{safe_msg}')) > $null; "
            "$toast = [Windows.UI.Notifications.ToastNotification]::new($template); "
            "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('FR72 Anti-Ransomware').Show($toast)"
        )
        try:
            subprocess.Popen(
                ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_cmd],
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return True
        except Exception:
            return False
    return False


def send_notification(
    severity: str,
    message: str,
    title: Optional[str] = None,
    timeout: int = 10,
    on_click: Optional[Callable[[], None]] = None,
) -> bool:
    sev = (severity or "INFO").upper()
    notif_title = title or ("FR72 CRITICAL ALERT" if sev == "CRITICAL" else ("FR72 Warning" if sev == "WARNING" else "FR72 Alert"))

    with _ALERT_LOCK:
        _LAST_ALERT_STATE.update(
            {
                "visible": sev in ("CRITICAL", "WARNING"),
                "severity": sev,
                "title": notif_title,
                "message": str(message),
            }
        )

    toast_ok = _send_right_dark_toast(notif_title, str(message))

    if sev in ("CRITICAL", "WARNING"):
        _show_center_white_popup(notif_title, str(message), sev)

    if sev == "CRITICAL" and on_click is not None:
        try:
            on_click()
        except Exception:
            pass

    return toast_ok or (sev in ("CRITICAL", "WARNING"))
