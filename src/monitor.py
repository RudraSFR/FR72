
from pathlib import Path
from datetime import datetime
from collections import deque
from threading import Lock
import sqlite3
import time

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

PROJECT_DIR = Path(__file__).resolve().parent.parent
TEST_DIR = PROJECT_DIR / "test_files"
DB_PATH = PROJECT_DIR / "data" / "fr72.db"

# Prototype threshold: a starting point to evaluate, not a
# validated ransomware-detection threshold.
WINDOW_SECONDS = 10
EVENT_THRESHOLD = 8
COUNTED_ACTIONS = {"MODIFIED", "RENAMED/MOVED", "DELETED"}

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


def assess_risk(action, timestamp_seconds):
    if action not in COUNTED_ACTIONS:
        return 0, "Ordinary file event; no risk indicator triggered"

    with event_lock:
        recent_events.append(timestamp_seconds)

        while (
            recent_events
            and timestamp_seconds - recent_events[0] > WINDOW_SECONDS
        ):
            recent_events.popleft()

        count = len(recent_events)

    if count >= EVENT_THRESHOLD:
        return (
            70,
            f"{count} modification/rename/deletion events "
            f"within {WINDOW_SECONDS} seconds",
        )

    if count >= 4:
        return (
            30,
            f"{count} file-change events within {WINDOW_SECONDS} seconds; "
            "monitor for unusual activity",
        )

    return 0, "No high-frequency activity indicator triggered"


class FileActivityMonitor(FileSystemEventHandler):
    def report(self, action, file_path):
        now = datetime.now()
        timestamp = now.strftime("%Y-%m-%d %H:%M:%S")
        score, reason = assess_risk(action, time.time())

        save_event(timestamp, action, file_path, score, reason)

        print(f"[{timestamp}] {action}: {file_path}")
        print(f"  Risk score: {score}/100")
        print(f"  Reason: {reason}")

        if score >= 70:
            print("  ALERT: Unusual file activity detected.")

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
            self.report("RENAMED/MOVED", event.dest_path)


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
    