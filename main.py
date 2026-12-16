import os
import sys
import threading
import time
import webbrowser

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from src.app import app, on_behavior_alert
from src.database import DEFAULT_WATCH_DIR, get_all_settings, init_db
from src.monitor import get_global_monitor
from src.tray import FR72TrayController


def run_flask_server(host: str = "127.0.0.1", port: int = 5000) -> None:
    app.run(host=host, port=port, debug=False, use_reloader=False, threaded=True)


def main() -> None:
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

    print("FR72 Anti-Ransomware started. Dashboard: http://127.0.0.1:5000", flush=True)
    try:
        webbrowser.open("http://127.0.0.1:5000")
    except Exception:
        pass

    try:
        while not stop_event.is_set():
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        monitor.stop()
        tray.stop()


if __name__ == "__main__":
    main()
