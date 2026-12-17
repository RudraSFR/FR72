import os
import sys
import threading
import time
import traceback
import webbrowser

BASE_DIR = getattr(sys, "_MEIPASS", os.path.abspath(os.path.dirname(__file__)))
WORK_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.abspath(os.path.dirname(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
if os.path.abspath(os.path.dirname(__file__)) not in sys.path:
    sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from src.app import app, on_behavior_alert
from src.database import DEFAULT_WATCH_DIR, get_all_settings, init_db
from src.monitor import get_global_monitor
from src.tray import FR72TrayController


def _write_crash_log(exc_text: str) -> None:
    try:
        log_file = os.path.join(WORK_DIR, "fr72_crash.log")
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(exc_text + "\n" + ("-" * 60) + "\n")
    except Exception:
        pass


def run_flask_server(host: str = "127.0.0.1", port: int = 5000) -> None:
    app.run(host=host, port=port, debug=False, use_reloader=False, threaded=True)


def main() -> None:
    try:
        init_db()
        settings = get_all_settings()
        watch_dir = settings.get("watched_folder") or DEFAULT_WATCH_DIR
        os.makedirs(watch_dir, exist_ok=True)

        stop_event = threading.Event()
        monitor = get_global_monitor(on_alert=on_behavior_alert)
        if settings.get("monitoring_enabled", True):
            monitor.start(watch_dir)

        flask_thread = threading.Thread(target=run_flask_server, args=("127.0.0.1", 5000), daemon=True)
        flask_thread.start()

        def handle_exit() -> None:
            stop_event.set()

        tray = FR72TrayController(on_exit=handle_exit)
        tray.start(blocking=False)

        try:
            webbrowser.open("http://127.0.0.1:5000")
        except Exception:
            pass

        while not stop_event.is_set():
            time.sleep(0.5)

        monitor.stop()
        tray.stop()
    except Exception:
        _write_crash_log(traceback.format_exc())
        raise


if __name__ == "__main__":
    main()
