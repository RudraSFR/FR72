from pathlib import Path
from datetime import datetime
from collections import deque
from threading import Lock
import sqlite3
import time

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

try:
    from src.incident_response import get_incident_guidance
    from src.backup import get_backup_status
    from src.desktop_alert import notify_high_risk_alert
except ImportError:
    from incident_response import get_incident_guidance
    from backup import get_backup_status
    from desktop_alert import notify_high_risk_alert

PROJECT_DIR = Path(__file__).resolve().parent.parent
TEST_DIR = PROJECT_DIR / "test_files"
DB_PATH = PROJECT_DIR / "data" / "fr72.db"

WINDOW_SECONDS = 10
MEDIUM_THRESHOLD = 4
HIGH_THRESHOLD = 8
MIN_FILES_FOR_BURST = 3

COUNTED_ACTIONS = {"CREATED", "MODIFIED", "RENAMED/MOVED", "DELETED"}
SUSPICIOUS_EXTENSIONS = {
    ".locked",
    ".enc",
    ".encrypted",
    ".crypt",
    ".crypto",
    ".ransom",
    ".wnry",
    ".locky",
}

recent_events = deque()
event_lock = Lock()


def initialize_database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                action TEXT NOT NULL,
                file_path TEXT NOT NULL,
                risk_score INTEGER NOT NULL,
                reason TEXT NOT NULL
            )
        """)


def save_event(timestamp, action, file_path, risk_score, reason):
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """INSERT INTO events
               (timestamp, action, file_path, risk_score, reason)
               VALUES (?, ?, ?, ?, ?)""",
            (timestamp, action, file_path, risk_score, reason),
        )


def clear_history():
    with event_lock:
        recent_events.clear()


def is_suspicious_extension(file_path):
    for ext in Path(file_path).suffixes:
        if ext.lower() in SUSPICIOUS_EXTENSIONS:
            return True
    return False


def assess_risk(action, file_path, timestamp_seconds, old_path=None):
    if action not in COUNTED_ACTIONS:
        return 0, "Low risk: ordinary file event"

    path_str = str(file_path)

    with event_lock:
        recent_events.append((timestamp_seconds, action, path_str))

        while (
            recent_events
            and timestamp_seconds - recent_events[0][0] > WINDOW_SECONDS
        ):
            recent_events.popleft()

        window = list(recent_events)

    total_events = len(window)
    unique_files = {item[2] for item in window}
    file_count = len(unique_files)
    change_count = sum(
        1 for item in window
        if item[1] in {"MODIFIED", "RENAMED/MOVED", "DELETED"}
    )

    score = 0
    reasons = []

    suspicious_ext = is_suspicious_extension(path_str)
    renamed_to_suspicious = False

    if action == "RENAMED/MOVED" and old_path:
        old_ext = Path(old_path).suffix.lower()
        new_ext = Path(path_str).suffix.lower()
        if old_ext != new_ext and suspicious_ext:
            renamed_to_suspicious = True

    if renamed_to_suspicious:
        score += 55
        reasons.append(
            f"file renamed to suspicious extension ({Path(old_path).suffix} -> {Path(path_str).suffix})"
        )
    elif suspicious_ext:
        score += 45
        reasons.append(f"suspicious extension detected ({Path(path_str).suffix})")

    if total_events >= HIGH_THRESHOLD and file_count >= MIN_FILES_FOR_BURST:
        score += 75
        reasons.append(
            f"{total_events} events across {file_count} files in {WINDOW_SECONDS}s"
        )
    elif change_count >= MEDIUM_THRESHOLD and file_count >= 2:
        score += 35
        reasons.append(
            f"{change_count} file changes across {file_count} files in {WINDOW_SECONDS}s"
        )
    elif total_events >= HIGH_THRESHOLD and file_count == 1:
        score += 30
        reasons.append(f"{total_events} repeated edits on a single file in {WINDOW_SECONDS}s")

    deleted_files = {item[2] for item in window if item[1] == "DELETED"}
    if len(deleted_files) >= MIN_FILES_FOR_BURST:
        score += 25
        reasons.append(f"{len(deleted_files)} files deleted within {WINDOW_SECONDS}s")

    if score > 100:
        score = 100

    if score >= 70:
        level = "High risk"
    elif score >= 30:
        level = "Medium risk"
    else:
        level = "Low risk"
        if not reasons:
            reasons.append(f"{total_events} event(s) on {file_count} file(s) in {WINDOW_SECONDS}s")

    return score, f"{level}: {', '.join(reasons)}"


class FileActivityMonitor(FileSystemEventHandler):
    def report(self, action, file_path, old_path=None):
        now = datetime.now()
        timestamp = now.strftime("%Y-%m-%d %H:%M:%S")
        score, reason = assess_risk(action, file_path, time.time(), old_path=old_path)

        save_event(timestamp, action, str(file_path), score, reason)

        print(f"[{timestamp}] {action}: {file_path}")
        print(f"  Risk score: {score}/100")
        print(f"  Reason: {reason}")

        if score >= 30:
            backup_status = get_backup_status()
            guidance = get_incident_guidance(score, backup_status)
            print(
                "  Backup status: "
                f"{'VERIFIED' if backup_status['verified'] else 'NOT VERIFIED'} "
                f"({backup_status['reason']})"
            )
            if score >= 70:
                print("  ALERT: Unusual file activity detected.")
                notify_high_risk_alert(score, reason, backup_status)
            print(f"  Guidance ({guidance['status']}):")
            for step in guidance["actions"]:
                print(f"    - {step}")

    def on_created(self, event):
        if not event.is_directory:
            self.report("CREATED", event.src_path)

    def on_modified(self, event):
        if not event.is_directory:
            self.report("MODIFIED", event.src_path)

    def on_deleted(self, event):
        if not event.is_directory:
            self.report("DELETED", event.src_path)

    def on_moved(self, event):
        if not event.is_directory:
            self.report("RENAMED/MOVED", event.dest_path, old_path=event.src_path)


def main():
    TEST_DIR.mkdir(parents=True, exist_ok=True)
    initialize_database()

    observer = Observer()
    observer.schedule(FileActivityMonitor(), str(TEST_DIR), recursive=True)
    observer.start()

    print(f"FR72 monitoring started: {TEST_DIR}")
    print(f"Event database: {DB_PATH}")
    print("Educational prototype; only the test_files folder is monitored.")
    print("Press Ctrl+C to stop.")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping monitor...")
        observer.stop()
    finally:
        observer.join()
        print("Monitor stopped.")


if __name__ == "__main__":
    main()

