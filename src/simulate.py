import os
import threading
import time
from typing import Any, Dict, Optional

from src.database import DEFAULT_WATCH_DIR, get_all_settings, log_event


def run_simulation(
    target_dir: Optional[str] = None,
    file_count: int = 20,
    delay_seconds: float = 0.3,
) -> Dict[str, Any]:
    settings = get_all_settings()
    folder = os.path.abspath(target_dir or settings.get("watched_folder") or DEFAULT_WATCH_DIR)
    os.makedirs(folder, exist_ok=True)

    log_event(
        file_path=folder,
        action="simulate_start",
        severity="INFO",
        details=f"Starting harmless ransomware simulation ({file_count} files, {delay_seconds}s delay)",
    )

    created_files = []
    locked_files = []

    for idx in range(file_count):
        base_file = os.path.join(folder, f"doc_{idx}.txt")
        with open(base_file, "w", encoding="utf-8") as f:
            f.write(f"FR72 harmless test document #{idx}\nSample integrity content.\n")
        created_files.append(base_file)
        time.sleep(min(delay_seconds, 0.05))

    for idx, src_file in enumerate(created_files):
        locked_file = f"{src_file}.locked"
        if os.path.exists(locked_file):
            os.remove(locked_file)
        os.rename(src_file, locked_file)
        locked_files.append(locked_file)
        time.sleep(delay_seconds)

    log_event(
        file_path=folder,
        action="simulate_complete",
        severity="INFO",
        details=f"Simulation complete: {len(locked_files)} file(s) renamed to .locked",
    )
    return {
        "ok": True,
        "folder": folder,
        "created_count": len(created_files),
        "locked_count": len(locked_files),
        "message": "Simulation Complete - Check Alerts",
    }


def trigger_simulation_async(
    target_dir: Optional[str] = None,
    file_count: int = 20,
    delay_seconds: float = 0.3,
) -> threading.Thread:
    t = threading.Thread(
        target=run_simulation,
        kwargs={
            "target_dir": target_dir,
            "file_count": file_count,
            "delay_seconds": delay_seconds,
        },
        daemon=True,
    )
    t.start()
    return t
