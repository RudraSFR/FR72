from typing import Optional

from src.backup import get_backup_storage_stats
from src.database import DEFAULT_WATCH_DIR, get_all_settings, get_events
from src.monitor import get_global_monitor


def generate_assistant_reply(message: str, monitoring_active: Optional[bool] = None) -> str:
    text = (message or "").strip().lower()
    settings = get_all_settings()
    events = get_events()
    bkp_stats = get_backup_storage_stats()
    mon = get_global_monitor()

    if monitoring_active is None:
        is_active = mon.is_running and bool(settings.get("monitoring_enabled", True))
    else:
        is_active = bool(monitoring_active)

    status_label = "ACTIVE" if is_active else "PAUSED"
    alert_count = len([e for e in events if (e.get("severity") or "").upper() in ("CRITICAL", "WARNING")])
    last_alert_time = events[0]["timestamp"] if events else "None"
    verified_backups = bkp_stats["total_backups"]
    watched_folder = settings.get("watched_folder") or DEFAULT_WATCH_DIR

    if any(k in text for k in ("backup",)):
        return (
            "FR72 mein: Dashboard -> 'Backup Now' button click karo. Ya Recovery page -> 'Backup Now'. "
            "Files C:\\FR72_Backups mein SHA-256 verified copy banegi. Auto-backup bhi hota hai jab alert fire hota hai."
        )

    if any(k in text for k in ("attack", "ransom", "encrypt")):
        return (
            "⚠️ ATTACK DETECTED PROTOCOL: 1) FR72 abhi auto-backup kar raha hai. "
            "2) Network disconnect karo (WiFi off / Ethernet unplug). 3) Machine restart MAT karo. "
            "4) Ransom pay MAT karo. 5) Dashboard pe alert dekho - affected files wahan dikhengi. "
            "6) Attack rukne ke baad: Recovery page -> Restore."
        )

    if any(k in text for k in ("restore", "recover")):
        return (
            "FR72 mein: Recovery page -> affected file select karo -> 'Restore' click karo. "
            "SHA-256 verify hoga. Ya 'Restore All (Latest)' se sab ek saath. "
            "Status ✅ aayega toh files wapas aa gayi."
        )

    if any(k in text for k in ("status", "monitor")):
        return (
            f"FR72 Status: Monitoring {status_label} | Total Alerts: {alert_count} | "
            f"Last Alert: {last_alert_time} | Backups: {verified_backups} verified | Watched: {watched_folder}"
        )

    if any(k in text for k in ("before", "prevent", "safe")):
        return (
            "BEFORE (Prevention) - FR72 Tips: 1) FR72 monitoring ON rakho (tray icon green). "
            "2) Controlled Folder Access enable karo (Windows Security -> Ransomware Protection). "
            "3) 3-2-1 backup rule: 3 copies, 2 media, 1 offline. 4) FR72 auto-backup ON rakho. "
            "5) Unknown attachments open MAT karo."
        )

    if any(k in text for k in ("after", "clean")):
        return (
            "AFTER (Recovery) - FR72 Steps: 1) Recovery page -> Restore. "
            "2) SHA-256 verify ✅ confirm karo. 3) Passwords change karo (CLEAN device se). "
            "4) Windows Update + full AV scan. 5) cybercrime.gov.in pe report karo. "
            "6) FR72 alerts clear karo (Clear Logs). 7) Monitoring ON rakho - double attack possible hai."
        )

    if any(k in text for k in ("scope", "folder", "watch")):
        return (
            "FR72 mein: Settings page -> 'Watched Folder' change karo. "
            "'All Files' (default C:\\FR72_Test) ya specific folder select karo. "
            "'Monitoring: ON/OFF' bhi wahi se. Tray icon se bhi Pause/Resume."
        )

    if any(k in text for k in ("help", "what can you do")):
        return (
            "Main FR72 assistant hun. Main yeh bata sakta hun: 'backup', 'attack', 'restore', "
            "'status', 'before', 'after', 'scope'. Koi bhi type karo."
        )

    return (
        "Main FR72-specific assistant hun. Try: 'backup', 'attack', 'restore', "
        "'status', 'before', 'after', 'scope', 'help'"
    )
