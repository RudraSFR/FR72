import json
import os
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "fr72.db")
DEFAULT_WATCH_DIR = r"C:\FR72_Test"
DEFAULT_BACKUP_DIR = r"C:\FR72_Backups"

DEFAULT_SETTINGS = {
    "watched_folder": DEFAULT_WATCH_DIR,
    "backup_folder": DEFAULT_BACKUP_DIR,
    "monitoring_enabled": "1",
    "auto_backup_enabled": "1",
    "alert_threshold": "5",
    "warning_threshold": "3",
    "window_seconds": "10",
}


def now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    path = db_path or DEFAULT_DB_PATH
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False, timeout=30.0)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Optional[str] = None) -> str:
    path = db_path or DEFAULT_DB_PATH
    conn = get_connection(path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                file_path TEXT NOT NULL,
                action TEXT NOT NULL,
                severity TEXT NOT NULL,
                details TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS backups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                file_path TEXT NOT NULL,
                backup_path TEXT NOT NULL,
                sha256 TEXT NOT NULL,
                status TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )
        for k, v in DEFAULT_SETTINGS.items():
            conn.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                (k, v),
            )
        conn.commit()
    finally:
        conn.close()
    return path


def save_setting(key: str, value: Any, db_path: Optional[str] = None) -> None:
    init_db(db_path)
    val_str = str(value)
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            INSERT INTO settings (key, value) VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (key, val_str),
        )
        conn.commit()
    finally:
        conn.close()


def get_setting(key: str, default: Any = None, db_path: Optional[str] = None) -> Any:
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    finally:
        conn.close()
    if row is None:
        return default if default is not None else DEFAULT_SETTINGS.get(key)
    return row["value"]


def get_all_settings(db_path: Optional[str] = None) -> Dict[str, Any]:
    init_db(db_path)
    data = dict(DEFAULT_SETTINGS)
    conn = get_connection(db_path)
    try:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
    finally:
        conn.close()
    for r in rows:
        data[r["key"]] = r["value"]
    data["monitoring_enabled"] = str(data.get("monitoring_enabled", "1")).lower() in ("1", "true", "yes", "on")
    data["auto_backup_enabled"] = str(data.get("auto_backup_enabled", "1")).lower() in ("1", "true", "yes", "on")
    try:
        data["alert_threshold"] = int(data.get("alert_threshold", 5))
    except ValueError:
        data["alert_threshold"] = 5
    try:
        data["warning_threshold"] = int(data.get("warning_threshold", 3))
    except ValueError:
        data["warning_threshold"] = 3
    try:
        data["window_seconds"] = int(data.get("window_seconds", 10))
    except ValueError:
        data["window_seconds"] = 10
    return data


def log_event(
    file_path: str,
    action: str,
    severity: str = "INFO",
    details: str = "",
    timestamp: Optional[str] = None,
    db_path: Optional[str] = None,
) -> int:
    init_db(db_path)
    ts = timestamp or now_iso()
    sev = (severity or "INFO").upper()
    det_str = json.dumps(details) if isinstance(details, (dict, list)) else str(details)
    conn = get_connection(db_path)
    try:
        cur = conn.execute(
            """
            INSERT INTO events (timestamp, file_path, action, severity, details)
            VALUES (?, ?, ?, ?, ?)
            """,
            (ts, str(file_path), str(action), sev, det_str),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def get_events(
    severity: Optional[str] = None,
    limit: Optional[int] = None,
    db_path: Optional[str] = None,
) -> List[Dict[str, Any]]:
    init_db(db_path)
    query = "SELECT id, timestamp, file_path, action, severity, details FROM events"
    params: List[Any] = []
    if severity and severity.upper() != "ALL":
        query += " WHERE UPPER(severity) = ?"
        params.append(severity.upper())
    query += " ORDER BY id DESC"
    if limit is not None and int(limit) > 0:
        query += " LIMIT ?"
        params.append(int(limit))
    conn = get_connection(db_path)
    try:
        rows = conn.execute(query, params).fetchall()
    finally:
        conn.close()
    return [dict(r) for r in rows]


def clear_events(db_path: Optional[str] = None) -> int:
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        cur = conn.execute("DELETE FROM events")
        conn.commit()
        return int(cur.rowcount)
    finally:
        conn.close()


def save_backup(
    file_path: str,
    backup_path: str,
    sha256: str,
    status: str = "Backed Up",
    timestamp: Optional[str] = None,
    db_path: Optional[str] = None,
) -> int:
    init_db(db_path)
    ts = timestamp or now_iso()
    conn = get_connection(db_path)
    try:
        cur = conn.execute(
            """
            INSERT INTO backups (timestamp, file_path, backup_path, sha256, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (ts, str(file_path), str(backup_path), str(sha256), str(status)),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def update_backup_status(backup_id: int, status: str, db_path: Optional[str] = None) -> None:
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        conn.execute(
            "UPDATE backups SET status = ? WHERE id = ?",
            (str(status), int(backup_id)),
        )
        conn.commit()
    finally:
        conn.close()


def get_backups(limit: Optional[int] = None, db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    init_db(db_path)
    query = "SELECT id, timestamp, file_path, backup_path, sha256, status FROM backups ORDER BY id DESC"
    params: List[Any] = []
    if limit is not None and int(limit) > 0:
        query += " LIMIT ?"
        params.append(int(limit))
    conn = get_connection(db_path)
    try:
        rows = conn.execute(query, params).fetchall()
    finally:
        conn.close()
    return [dict(r) for r in rows]


def get_backup_by_id(backup_id: int, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT id, timestamp, file_path, backup_path, sha256, status FROM backups WHERE id = ?",
            (int(backup_id),),
        ).fetchone()
    finally:
        conn.close()
    return dict(row) if row else None
