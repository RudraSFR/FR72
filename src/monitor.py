import hashlib
import os
import threading
import time
from collections import deque
from pathlib import Path
from typing import Any, Callable, Deque, Dict, List, Optional, Tuple

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from src.database import (
    DEFAULT_WATCH_DIR,
    get_all_settings,
    get_setting,
    log_event,
)
from src.notifier import send_notification

TEST_DIR = Path(DEFAULT_WATCH_DIR)
WINDOW_SECONDS = 10
EVENT_THRESHOLD = 5
SUSPICIOUS_EXTENSIONS = {".locked", ".enc", ".encrypted", ".crypt", ".crypto", ".ransom", ".wnry"}


def compute_sha256(file_path: str) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


calculate_hash = compute_sha256


class RansomwareBehaviorHandler(FileSystemEventHandler):
    def __init__(
        self,
        monitor: "RansomwareMonitor",
        on_alert: Optional[Callable[[str, str, List[str]], None]] = None,
    ) -> None:
        super().__init__()
        self.monitor = monitor
        self.on_alert = on_alert

    def _record(self, event: FileSystemEvent, action: str) -> None:
        if getattr(event, "is_directory", False):
            return
        src_path = getattr(event, "src_path", "") or ""
        dest_path = getattr(event, "dest_path", "") or ""
        target = dest_path if dest_path else src_path
        if not target:
            return
        self.monitor.process_file_event(target, action)

    def on_created(self, event: FileSystemEvent) -> None:
        self._record(event, "create")

    def on_modified(self, event: FileSystemEvent) -> None:
        self._record(event, "modify")

    def on_moved(self, event: FileSystemEvent) -> None:
        self._record(event, "rename")

    def on_deleted(self, event: FileSystemEvent) -> None:
        self._record(event, "delete")


class RansomwareMonitor:
    def __init__(
        self,
        watch_dir: Optional[str] = None,
        window_seconds: Optional[int] = None,
        alert_threshold: Optional[int] = None,
        warning_threshold: Optional[int] = None,
        on_alert: Optional[Callable[[str, str, List[str]], None]] = None,
    ) -> None:
        settings = get_all_settings()
        self.watch_dir = os.path.abspath(str(watch_dir or settings.get("watched_folder") or DEFAULT_WATCH_DIR))
        self.window_seconds = int(window_seconds if window_seconds is not None else settings.get("window_seconds", WINDOW_SECONDS))
        self.alert_threshold = int(
            alert_threshold if alert_threshold is not None else settings.get("alert_threshold", EVENT_THRESHOLD)
        )
        self.warning_threshold = int(
            warning_threshold if warning_threshold is not None else settings.get("warning_threshold", 3)
        )
        self.on_alert = on_alert
        self._lock = threading.Lock()
        self._events: Deque[Tuple[float, str, str]] = deque()
        self._observer: Optional[Observer] = None
        self._running = False
        self._last_alert_time = 0.0

    def clear_history(self) -> None:
        with self._lock:
            self._events.clear()
            self._last_alert_time = 0.0

    @property
    def is_running(self) -> bool:
        with self._lock:
            return bool(self._running and self._observer is not None and self._observer.is_alive())

    def _classify_severity(self, count: int, file_path: str = "", action: str = "") -> str:
        ext = os.path.splitext(file_path)[1].lower()
        act_lower = (action or "").lower()
        if ("rename" in act_lower or "move" in act_lower) and ext in SUSPICIOUS_EXTENSIONS and count >= 2:
            return "CRITICAL"
        if count > self.alert_threshold:
            return "CRITICAL"
        if count >= max(3, self.warning_threshold):
            return "WARNING"
        return "INFO"

    def evaluate_event(
        self,
        event_type: str,
        file_path: str,
        timestamp: Optional[float] = None,
        old_path: Optional[str] = None,
    ) -> Tuple[int, str, str]:
        fp_str = str(file_path)
        act = str(event_type or "modify").lower()
        now = float(timestamp) if timestamp is not None else time.monotonic()
        with self._lock:
            self._events.append((now, fp_str, act))
            cutoff = now - max(1, self.window_seconds)
            while self._events and self._events[0][0] < cutoff:
                self._events.popleft()
            count = len(self._events)
            severity = self._classify_severity(count, fp_str, act)

        if severity == "CRITICAL":
            score = 85
            risk_label = "High risk"
        elif severity == "WARNING":
            score = 55
            risk_label = "Medium risk"
        else:
            score = 20
            risk_label = "Low risk"
        reason = f"{risk_label}: {count} event(s) in {self.window_seconds}s ({act})"
        return score, reason, severity

    def process_file_event(self, file_path: str, action: str) -> str:
        fp_str = str(file_path)
        now = time.monotonic()
        with self._lock:
            self._events.append((now, fp_str, action))
            cutoff = now - max(1, self.window_seconds)
            while self._events and self._events[0][0] < cutoff:
                self._events.popleft()
            recent = list(self._events)
            count = len(recent)
            severity = self._classify_severity(count, fp_str, action)
            affected_files = list(dict.fromkeys(item[1] for item in recent))
            should_trigger = severity in ("CRITICAL", "WARNING") and (now - self._last_alert_time >= 1.5)
            if should_trigger:
                self._last_alert_time = now

        details = f"{count} file event(s) in {self.window_seconds}s window (action={action})"
        log_event(
            file_path=fp_str,
            action=action,
            severity=severity,
            details=details,
        )

        if should_trigger:
            send_notification(
                severity=severity,
                message=f"{fp_str} [{action}] - {details}",
            )
            if self.on_alert is not None:
                try:
                    self.on_alert(severity, details, affected_files)
                except Exception:
                    pass

        return severity

    def start(self, watch_dir: Optional[str] = None) -> bool:
        settings = get_all_settings()
        target_dir = os.path.abspath(str(watch_dir or settings.get("watched_folder") or self.watch_dir))
        self.watch_dir = target_dir
        self.window_seconds = int(settings.get("window_seconds", self.window_seconds))
        self.alert_threshold = int(settings.get("alert_threshold", self.alert_threshold))
        self.warning_threshold = int(settings.get("warning_threshold", self.warning_threshold))

        os.makedirs(self.watch_dir, exist_ok=True)
        with self._lock:
            if self._running and self._observer is not None and self._observer.is_alive():
                return True
            observer = Observer()
            handler = RansomwareBehaviorHandler(self, on_alert=self.on_alert)
            observer.schedule(handler, self.watch_dir, recursive=True)
            observer.start()
            self._observer = observer
            self._running = True
        return True

    def stop(self) -> bool:
        with self._lock:
            observer = self._observer
            self._observer = None
            self._running = False
        if observer is not None:
            try:
                observer.stop()
                observer.join(timeout=5.0)
            except Exception:
                pass
        return True

    def status_summary(self) -> Dict[str, Any]:
        enabled = str(get_setting("monitoring_enabled", "1")).lower() in ("1", "true", "yes", "on")
        active = self.is_running and enabled
        return {
            "active": active,
            "state_label": "MONITORING ACTIVE" if active else "MONITORING PAUSED",
            "short_status": "ACTIVE" if active else "PAUSED",
            "watch_dir": self.watch_dir,
            "window_seconds": self.window_seconds,
            "alert_threshold": self.alert_threshold,
        }


_GLOBAL_MONITOR: Optional[RansomwareMonitor] = None
_MONITOR_LOCK = threading.Lock()


def get_global_monitor(
    on_alert: Optional[Callable[[str, str, List[str]], None]] = None,
) -> RansomwareMonitor:
    global _GLOBAL_MONITOR
    with _MONITOR_LOCK:
        if _GLOBAL_MONITOR is None:
            _GLOBAL_MONITOR = RansomwareMonitor(on_alert=on_alert)
        elif on_alert is not None and _GLOBAL_MONITOR.on_alert is None:
            _GLOBAL_MONITOR.on_alert = on_alert
        return _GLOBAL_MONITOR


def clear_history() -> None:
    get_global_monitor().clear_history()


def assess_risk(
    event_type: str,
    file_path: str,
    timestamp: Optional[float] = None,
    old_path: Optional[str] = None,
) -> Tuple[int, str]:
    score, reason, _ = get_global_monitor().evaluate_event(
        event_type,
        file_path,
        timestamp=timestamp,
        old_path=old_path,
    )
    return score, reason
