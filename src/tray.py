import threading
import webbrowser
from typing import Callable, Optional

from PIL import Image, ImageDraw, ImageFont
import pystray

from src.backup import create_backup
from src.database import DEFAULT_WATCH_DIR, get_all_settings, log_event, save_setting
from src.monitor import get_global_monitor
from src.simulate import trigger_simulation_async


def _build_tray_image(size: int = 64) -> Image.Image:
    img = Image.new("RGBA", (size, size), (15, 25, 35, 255))
    draw = ImageDraw.Draw(img)

    # Red shield polygon
    shield = [
        (size * 0.50, size * 0.10),
        (size * 0.84, size * 0.24),
        (size * 0.78, size * 0.62),
        (size * 0.50, size * 0.90),
        (size * 0.22, size * 0.62),
        (size * 0.16, size * 0.24),
    ]
    draw.polygon(shield, fill=(230, 57, 70, 255), outline=(255, 255, 255, 255))

    label = "F72"
    font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), label, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text(((size - tw) / 2, (size - th) / 2), label, fill=(255, 255, 255, 255), font=font)
    return img


class FR72TrayController:
    def __init__(self, on_exit: Optional[Callable[[], None]] = None) -> None:
        self.on_exit = on_exit
        self.icon: Optional[pystray.Icon] = None
        self._thread: Optional[threading.Thread] = None

    def open_dashboard(self, icon=None, item=None) -> None:
        try:
            webbrowser.open("http://127.0.0.1:5000")
        except Exception:
            pass

    def simulate_attack(self, icon=None, item=None) -> None:
        settings = get_all_settings()
        folder = settings.get("watched_folder") or DEFAULT_WATCH_DIR
        trigger_simulation_async(target_dir=folder)
        self.notify("FR72 Warning", "Simulated harmless ransomware test started.")

    def pause_monitoring(self, icon=None, item=None) -> None:
        save_setting("monitoring_enabled", "0")
        mon = get_global_monitor()
        mon.stop()
        log_event(DEFAULT_WATCH_DIR, "pause", "INFO", "Monitoring paused from tray")

    def resume_monitoring(self, icon=None, item=None) -> None:
        save_setting("monitoring_enabled", "1")
        settings = get_all_settings()
        mon = get_global_monitor()
        mon.start(settings.get("watched_folder") or DEFAULT_WATCH_DIR)
        log_event(settings.get("watched_folder") or DEFAULT_WATCH_DIR, "resume", "INFO", "Monitoring resumed from tray")

    def backup_now(self, icon=None, item=None) -> None:
        settings = get_all_settings()
        folder = settings.get("watched_folder") or DEFAULT_WATCH_DIR
        created = create_backup(source_dir=folder, reason="tray_manual")
        self.notify("FR72", f"Backup completed: {len(created)} file(s) saved.")

    def exit_app(self, icon=None, item=None) -> None:
        mon = get_global_monitor()
        mon.stop()
        if self.icon is not None:
            try:
                self.icon.stop()
            except Exception:
                pass
        if self.on_exit is not None:
            try:
                self.on_exit()
            except Exception:
                pass

    def notify(self, title: str, message: str) -> None:
        if self.icon is not None:
            try:
                self.icon.notify(message, title)
            except Exception:
                pass

    def build_menu(self) -> pystray.Menu:
        return pystray.Menu(
            pystray.MenuItem("Open Dashboard", self.open_dashboard, default=True),
            pystray.MenuItem("Simulate Attack", self.simulate_attack),
            pystray.MenuItem("Pause Monitoring", self.pause_monitoring),
            pystray.MenuItem("Resume Monitoring", self.resume_monitoring),
            pystray.MenuItem("Backup Now", self.backup_now),
            pystray.MenuItem("Exit", self.exit_app),
        )

    def start(self, blocking: bool = False) -> Optional[threading.Thread]:
        image = _build_tray_image(64)
        self.icon = pystray.Icon(
            "FR72",
            image,
            "FR72 Anti-Ransomware - Monitoring Active",
            self.build_menu(),
        )
        if blocking:
            self.icon.run()
            return None
        t = threading.Thread(target=self.icon.run, daemon=True)
        t.start()
        self._thread = t
        return t

    def stop(self) -> None:
        if self.icon is not None:
            try:
                self.icon.stop()
            except Exception:
                pass
