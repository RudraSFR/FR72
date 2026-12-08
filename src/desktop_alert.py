import platform
import ctypes
import time
from threading import Lock, Thread

COOLDOWN_SECONDS = 60
_last_alert_time = None
_alert_lock = Lock()


def build_alert_message(score, reason, backup):
    if backup.get("verified"):
        backup_text = (
            f"Verified backup: {backup.get('backup_name', 'Available')} "
            f"({backup.get('file_count', 0)} files)"
        )
    elif backup.get("available"):
        backup_text = "Backup exists, but SHA-256 verification failed."
    else:
        backup_text = "No backup snapshot is currently available."

    return (
        "FR72 detected high-risk file activity.\n\n"
        f"Risk score: {score}/100\n"
        f"Detection reason: {reason}\n\n"
        f"{backup_text}\n\n"
        "Review the FR72 dashboard and verify the situation. "
        "Do not restore files until the backup and recovery target "
        "have been checked."
    )


def _show_windows_message(message):
    if platform.system() != "Windows":
        return False

    try:
        ctypes.windll.user32.MessageBoxW(
            None,
            message,
            "FR72 Security Alert",
            0x30 | 0x1000,
        )
        return True
    except Exception:
        return False


def notify_high_risk_alert(score, reason, backup):
    global _last_alert_time

    if score < 70 or platform.system() != "Windows":
        return False

    now = time.monotonic()

    with _alert_lock:
        if _last_alert_time is not None and now - _last_alert_time < COOLDOWN_SECONDS:
            return False

        message = build_alert_message(score, reason, backup)

        try:
            alert_thread = Thread(
                target=_show_windows_message,
                args=(message,),
                daemon=True,
            )
            alert_thread.start()
            _last_alert_time = now
            return True
        except Exception:
            return False

