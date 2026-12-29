import csv
import io
import os
import threading
from datetime import datetime, timedelta
from typing import Any, Dict, List

from flask import Flask, Response, jsonify, render_template, request

from src.assistant import reply_to_user
from src.autostart import is_autostart_enabled, set_autostart
from src.backup import (
    create_backup,
    get_backup_storage_stats,
    restore_backup,
    restore_latest_batch,
    verify_backup_integrity,
)
from src.database import (
    DEFAULT_WATCH_DIR,
    clear_events,
    get_all_settings,
    get_backups,
    get_events,
    init_db,
    log_event,
    save_setting,
)
from src.incident_response import get_incident_guidance
from src.monitor import get_global_monitor
from src.simulate import run_simulation

try:
    from src.assistant import generate_assistant_reply as _legacy_assistant_reply
except ImportError:
    _legacy_assistant_reply = None

TEMPLATE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "templates"))
STATIC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "static"))

app = Flask(__name__, template_folder=TEMPLATE_DIR, static_folder=STATIC_DIR)
init_db()


def on_behavior_alert(severity: str, details: str, affected_files: List[str]) -> None:
    settings = get_all_settings()
    if settings.get("auto_backup_enabled", True):
        threading.Thread(
            target=create_backup,
            kwargs={
                "source_dir": settings.get("watched_folder") or DEFAULT_WATCH_DIR,
                "specific_files": affected_files,
                "reason": f"auto_{severity.lower()}",
            },
            daemon=True,
        ).start()


def _build_chart_data(events: List[Dict[str, Any]]) -> Dict[str, Any]:
    now = datetime.now()
    hours: List[str] = []
    buckets: Dict[str, int] = {}
    for offset in range(23, -1, -1):
        dt = now - timedelta(hours=offset)
        label = dt.strftime("%H:00")
        key = dt.strftime("%Y-%m-%d %H")
        hours.append(label)
        buckets[key] = 0

    ext_counts: Dict[str, int] = {}
    for ev in events:
        ts_raw = (ev.get("timestamp") or "")[:13]
        if ts_raw in buckets and (ev.get("severity") or "").upper() in ("CRITICAL", "WARNING"):
            buckets[ts_raw] += 1
        fp = (ev.get("file_path") or "").strip()
        _, ext = os.path.splitext(fp)
        ext_key = ext.lower() if ext else "other"
        ext_counts[ext_key] = ext_counts.get(ext_key, 0) + 1

    if not ext_counts:
        ext_counts = {".txt": 0, ".docx": 0, ".xlsx": 0, ".pdf": 0}

    return {
        "timeline_labels": hours,
        "timeline_counts": [buckets[k] for k in sorted(buckets.keys())],
        "ext_labels": list(ext_counts.keys()),
        "ext_counts": list(ext_counts.values()),
    }


def _dashboard_context() -> Dict[str, Any]:
    settings = get_all_settings()
    events = get_events()
    backups = get_backups()
    bkp_stats = get_backup_storage_stats()
    mon = get_global_monitor(on_alert=on_behavior_alert)

    total_alerts = len([e for e in events if (e.get("severity") or "").upper() in ("CRITICAL", "WARNING")])
    critical_count = len([e for e in events if (e.get("severity") or "").upper() == "CRITICAL"])
    warning_count = len([e for e in events if (e.get("severity") or "").upper() == "WARNING"])
    protected_files = len(set(b["file_path"] for b in backups)) if backups else 0

    last_alert = events[0]["timestamp"] if events else "None"
    active = mon.is_running and bool(settings.get("monitoring_enabled", True))

    return {
        "settings": settings,
        "events": events,
        "recent_events": events[:10],
        "backups": backups,
        "bkp_stats": bkp_stats,
        "stats": {
            "total_alerts": total_alerts,
            "critical_count": critical_count,
            "warning_count": warning_count,
            "protected_files": protected_files,
        },
        "monitoring": {
            "active": active,
            "badge": "MONITORING ACTIVE" if active else "MONITORING PAUSED",
            "short": "ACTIVE" if active else "PAUSED",
            "watched_folder": settings.get("watched_folder") or DEFAULT_WATCH_DIR,
            "last_alert": last_alert,
            "last_backup": bkp_stats["last_backup"],
            "total_backups": bkp_stats["total_backups"],
            "disk_used": bkp_stats["human_size"],
            "autostart_enabled": is_autostart_enabled(),
        },
        "charts": _build_chart_data(events),
        "guidance": get_incident_guidance(),
    }


@app.route("/")
def index() -> str:
    ctx = _dashboard_context()
    return render_template("index.html", **ctx)


@app.route("/alerts")
def alerts_page() -> str:
    sev = request.args.get("severity", "ALL")
    filtered_events = get_events(severity=sev)
    ctx = _dashboard_context()
    ctx["events"] = filtered_events
    return render_template("alerts.html", active_filter=(sev or "ALL").upper(), **ctx)


@app.route("/recovery")
def recovery_page() -> str:
    ctx = _dashboard_context()
    return render_template("recovery.html", **ctx)


@app.route("/assistant")
def assistant_page() -> str:
    ctx = _dashboard_context()
    return render_template("assistant.html", **ctx)


@app.route("/guide")
def guide_page() -> str:
    ctx = _dashboard_context()
    return render_template("guide.html", **ctx)


@app.route("/settings")
def settings_page() -> str:
    ctx = _dashboard_context()
    return render_template("settings.html", **ctx)


@app.route("/api/overview")
def api_overview():
    ctx = _dashboard_context()
    return jsonify(
        {
            "ok": True,
            "stats": ctx["stats"],
            "monitoring": ctx["monitoring"],
            "recent_events": ctx["recent_events"],
            "charts": ctx["charts"],
        }
    )


@app.route("/api/events")
def api_events():
    sev = request.args.get("severity", "ALL")
    events = get_events(severity=sev)
    return jsonify({"ok": True, "events": events})


@app.route("/api/events/clear", methods=["POST"])
def api_clear_events():
    deleted = clear_events()
    return jsonify({"ok": True, "deleted": deleted})


@app.route("/api/events/export")
def api_export_events():
    sev = request.args.get("severity", "ALL")
    events = get_events(severity=sev)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Timestamp", "File Path", "Action", "Severity", "Details"])
    for ev in events:
        writer.writerow([
            ev.get("id"),
            ev.get("timestamp"),
            ev.get("file_path"),
            ev.get("action"),
            ev.get("severity"),
            ev.get("details"),
        ])
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=fr72_events.csv"},
    )


@app.route("/api/simulate", methods=["POST"])
def api_simulate():
    payload = request.get_json(silent=True) or {}
    folder = payload.get("folder") or get_all_settings().get("watched_folder") or DEFAULT_WATCH_DIR
    file_count = int(payload.get("file_count", 20))
    delay = float(payload.get("delay_seconds", 0.3))
    result = run_simulation(target_dir=folder, file_count=file_count, delay_seconds=delay)
    return jsonify(result)


@app.route("/api/backup", methods=["POST"])
def api_backup():
    payload = request.get_json(silent=True) or {}
    folder = payload.get("folder") or get_all_settings().get("watched_folder") or DEFAULT_WATCH_DIR
    created = create_backup(source_dir=folder, reason="manual")
    return jsonify({"ok": True, "created_count": len(created), "backups": created})


@app.route("/api/restore/<int:backup_id>", methods=["POST"])
def api_restore_one(backup_id: int):
    res = restore_backup(backup_id)
    return jsonify(res)


@app.route("/api/restore/latest", methods=["POST"])
def api_restore_latest():
    res = restore_latest_batch()
    return jsonify(res)


@app.route("/api/backups/verify", methods=["POST"])
def api_verify_backups():
    results = verify_backup_integrity()
    return jsonify({"ok": True, "results": results})


@app.route("/api/autostart", methods=["GET", "POST"])
def api_autostart():
    if request.method == "POST":
        payload = request.get_json(silent=True) or request.form.to_dict() or {}
        enabled = str(payload.get("enabled", False)).lower() in ("1", "true", "yes", "on")
        ok, msg = set_autostart(enabled)
        return jsonify({"ok": ok, "enabled": is_autostart_enabled(), "message": msg}), (200 if ok else 500)
    return jsonify({"ok": True, "enabled": is_autostart_enabled()})


@app.route("/api/settings", methods=["GET", "POST"])
def api_settings():
    if request.method == "GET":
        return jsonify({"ok": True, "settings": get_all_settings()})

    payload = request.get_json(silent=True) or request.form.to_dict() or {}
    if "watched_folder" in payload and str(payload["watched_folder"]).strip():
        save_setting("watched_folder", str(payload["watched_folder"]).strip())
    if "monitoring_enabled" in payload:
        enabled = str(payload["monitoring_enabled"]).lower() in ("1", "true", "yes", "on")
        save_setting("monitoring_enabled", "1" if enabled else "0")
        mon = get_global_monitor(on_alert=on_behavior_alert)
        if enabled:
            mon.start(get_all_settings().get("watched_folder") or DEFAULT_WATCH_DIR)
        else:
            mon.stop()
    if "auto_backup_enabled" in payload:
        auto_b = str(payload["auto_backup_enabled"]).lower() in ("1", "true", "yes", "on")
        save_setting("auto_backup_enabled", "1" if auto_b else "0")
    if "alert_threshold" in payload:
        save_setting("alert_threshold", int(payload["alert_threshold"]))
    if "window_seconds" in payload:
        save_setting("window_seconds", int(payload["window_seconds"]))

    updated = get_all_settings()
    log_event(
        updated.get("watched_folder") or DEFAULT_WATCH_DIR,
        "settings_update",
        "INFO",
        f"Updated settings: threshold={updated['alert_threshold']}, window={updated['window_seconds']}s",
    )
    return jsonify({"ok": True, "settings": updated})


@app.route("/api/settings/test", methods=["GET", "POST"])
def api_settings_test():
    settings = get_all_settings()
    mon = get_global_monitor(on_alert=on_behavior_alert)
    active = mon.is_running and bool(settings.get("monitoring_enabled", True))
    return jsonify(
        {
            "ok": True,
            "connected": True,
            "monitoring_active": active,
            "watched_folder": settings.get("watched_folder") or DEFAULT_WATCH_DIR,
            "message": "Monitoring is active." if active else "Monitoring is currently paused.",
        }
    )


@app.route("/assistant", methods=["POST"])
@app.route("/api/assistant", methods=["POST"])
def api_assistant():
    payload = request.get_json(silent=True) or request.form.to_dict() or {}
    msg = str(payload.get("message") or payload.get("question") or "")
    lang = str(payload.get("lang") or payload.get("language") or "english")
    reply = reply_to_user(msg, lang)
    if not reply and callable(_legacy_assistant_reply):
        mon = get_global_monitor(on_alert=on_behavior_alert)
        active = mon.is_running and bool(get_all_settings().get("monitoring_enabled", True))
        reply = _legacy_assistant_reply(msg, monitoring_active=active)
    return jsonify({"ok": True, "lang": lang, "reply": reply, "response": reply})