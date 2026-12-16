import os
import webbrowser
from typing import Callable, Optional

DASHBOARD_URL = "http://127.0.0.1:5000"


def open_dashboard(url: str = DASHBOARD_URL) -> None:
    try:
        webbrowser.open(url)
    except Exception:
        pass


def send_notification(
    severity: str,
    message: str,
    title: Optional[str] = None,
    timeout: int = 10,
    on_click: Optional[Callable[[], None]] = None,
) -> bool:
    sev = (severity or "INFO").upper()
    if sev == "CRITICAL":
        notif_title = title or "FR72 CRITICAL ALERT"
    elif sev == "WARNING":
        notif_title = title or "FR72 Warning"
    else:
        notif_title = title or "FR72"

    icon_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "fr72.ico"))
    app_icon = icon_path if os.path.exists(icon_path) else None

    notified = False
    try:
        from plyer import notification

        kwargs = {
            "title": notif_title,
            "message": str(message)[:250],
            "app_name": "FR72 Anti-Ransomware",
            "timeout": timeout,
        }
        if app_icon:
            kwargs["app_icon"] = app_icon
        notification.notify(**kwargs)
        notified = True
    except Exception:
        notified = False

    if sev == "CRITICAL" and on_click is not None:
        try:
            on_click()
        except Exception:
            pass

    return notified
