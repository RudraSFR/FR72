import os
import sys
import threading
import tkinter as tk
import webbrowser
from typing import Callable, Optional

from PIL import Image, ImageDraw
import pystray

from src.database import get_all_settings, log_event, save_setting
from src.monitor import get_global_monitor

DASHBOARD_URL = "http://127.0.0.1:5000"


def _resolve_icon_path() -> Optional[str]:
    base = getattr(sys, "_MEIPASS", os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
    ico = os.path.join(base, "fr72.ico")
    return ico if os.path.exists(ico) else None


def _build_tray_image() -> Image.Image:
    ico_path = _resolve_icon_path()
    if ico_path:
        try:
            return Image.open(ico_path).resize((64, 64))
        except Exception:
            pass
    img = Image.new("RGBA", (64, 64), (15, 23, 42, 255))
    draw = ImageDraw.Draw(img)
    draw.ellipse((8, 8, 56, 56), fill=(16, 185, 129, 255))
    draw.rectangle((22, 20, 42, 46), fill=(255, 255, 255, 255))
    return img


class MonitorControlWidget:
    """Small floating, draggable, minimizable, closable control box on screen."""

    def __init__(self, on_open_dashboard: Callable[[], None], on_quit_app: Callable[[], None]) -> None:
        self.on_open_dashboard = on_open_dashboard
        self.on_quit_app = on_quit_app
        self._root: Optional[tk.Tk] = None
        self._thread: Optional[threading.Thread] = None
        self._drag_x = 0
        self._drag_y = 0
        self._minimized = False
        self._status_var: Optional[tk.StringVar] = None
        self._pause_btn: Optional[tk.Button] = None
        self._body_frame: Optional[tk.Frame] = None

    def _is_monitoring_active(self) -> bool:
        mon = get_global_monitor()
        if getattr(mon, "_running", False) and not getattr(mon, "_paused", False):
            return True
        return bool(get_all_settings().get("monitoring_enabled", True))

    def _refresh_ui_state(self) -> None:
        if not self._root or not self._status_var or not self._pause_btn:
            return
        active = self._is_monitoring_active()
        self._status_var.set("● ACTIVE" if active else "❚❚ PAUSED")
        self._pause_btn.config(
            text="Resume" if not active else "Pause",
            bg="#059669" if not active else "#d97706",
        )

    def _toggle_pause(self) -> None:
        mon = get_global_monitor()
        settings = get_all_settings()
        watch_dir = settings.get("watched_folder") or r"C:\FR72_Test"
        currently_active = self._is_monitoring_active()

        if currently_active:
            if hasattr(mon, "pause"):
                mon.pause()
            elif hasattr(mon, "stop"):
                mon.stop()
            save_setting("monitoring_enabled", False)
            log_event(watch_dir, "monitor_pause", "WARNING", "Monitoring paused via control box")
        else:
            save_setting("monitoring_enabled", True)
            if hasattr(mon, "resume") and getattr(mon, "_paused", False):
                mon.resume()
            elif hasattr(mon, "start"):
                mon.start(watch_dir)
            log_event(watch_dir, "monitor_resume", "INFO", "Monitoring resumed via control box")

        self._refresh_ui_state()

    def _toggle_minimize(self) -> None:
        if not self._root or not self._body_frame:
            return
        if not self._minimized:
            self._body_frame.pack_forget()
            self._root.geometry("250x34")
            self._minimized = True
        else:
            self._body_frame.pack(fill="both", expand=True, padx=8, pady=6)
            self._root.geometry("250x96")
            self._minimized = False

    def _hide_box(self) -> None:
        if self._root:
            self._root.withdraw()

    def _start_drag(self, event: tk.Event) -> None:
        self._drag_x = event.x
        self._drag_y = event.y

    def _do_drag(self, event: tk.Event) -> None:
        if not self._root:
            return
        x = self._root.winfo_x() + (event.x - self._drag_x)
        y = self._root.winfo_y() + (event.y - self._drag_y)
        self._root.geometry(f"+{x}+{y}")

    def _run_tk(self) -> None:
        root = tk.Tk()
        self._root = root
        root.title("FR72 Monitor")
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.configure(bg="#111827")

        screen_w = root.winfo_screenwidth()
        screen_h = root.winfo_screenheight()
        start_x = max(20, screen_w - 275)
        start_y = max(20, screen_h - 155)
        root.geometry(f"250x96+{start_x}+{start_y}")

        # Title / Drag Bar
        title_bar = tk.Frame(root, bg="#1f2937", height=28)
        title_bar.pack(fill="x", side="top")
        title_bar.bind("<ButtonPress-1>", self._start_drag)
        title_bar.bind("<B1-Motion>", self._do_drag)

        lbl_title = tk.Label(
            title_bar,
            text="FR72 Monitor",
            bg="#1f2937",
            fg="#f9fafb",
            font=("Segoe UI", 9, "bold"),
        )
        lbl_title.pack(side="left", padx=8, pady=4)
        lbl_title.bind("<ButtonPress-1>", self._start_drag)
        lbl_title.bind("<B1-Motion>", self._do_drag)

        btn_close = tk.Button(
            title_bar,
            text="✕",
            command=self._hide_box,
            bg="#1f2937",
            fg="#f87171",
            activebackground="#7f1d1d",
            activeforeground="#ffffff",
            bd=0,
            font=("Segoe UI", 9, "bold"),
            width=2,
        )
        btn_close.pack(side="right", padx=2)

        btn_min = tk.Button(
            title_bar,
            text="—",
            command=self._toggle_minimize,
            bg="#1f2937",
            fg="#e5e7eb",
            activebackground="#374151",
            activeforeground="#ffffff",
            bd=0,
            font=("Segoe UI", 9, "bold"),
            width=2,
        )
        btn_min.pack(side="right", padx=2)

        # Body Frame
        body = tk.Frame(root, bg="#111827")
        body.pack(fill="both", expand=True, padx=8, pady=6)
        self._body_frame = body

        self._status_var = tk.StringVar(value="● ACTIVE")
        lbl_status = tk.Label(
            body,
            textvariable=self._status_var,
            bg="#111827",
            fg="#34d399",
            font=("Segoe UI", 9, "bold"),
        )
        lbl_status.pack(anchor="w")

        btn_row = tk.Frame(body, bg="#111827")
        btn_row.pack(fill="x", pady=(6, 0))

        btn_open = tk.Button(
            btn_row,
            text="Open UI",
            command=self.on_open_dashboard,
            bg="#2563eb",
            fg="#ffffff",
            activebackground="#1d4ed8",
            activeforeground="#ffffff",
            bd=0,
            font=("Segoe UI", 8, "bold"),
            padx=8,
            pady=3,
        )
        btn_open.pack(side="left", padx=(0, 6))

        self._pause_btn = tk.Button(
            btn_row,
            text="Pause",
            command=self._toggle_pause,
            bg="#d97706",
            fg="#ffffff",
            activebackground="#b45309",
            activeforeground="#ffffff",
            bd=0,
            font=("Segoe UI", 8, "bold"),
            padx=8,
            pady=3,
        )
        self._pause_btn.pack(side="left")

        def poll_state() -> None:
            if not self._root:
                return
            try:
                self._refresh_ui_state()
                self._root.after(1500, poll_state)
            except tk.TclError:
                pass

        self._refresh_ui_state()
        self._root.after(1500, poll_state)
        root.mainloop()

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run_tk, daemon=True)
        self._thread.start()

    def show(self) -> None:
        self.start()
        if self._root:
            try:
                self._root.after(0, self._root.deiconify)
                self._root.after(10, lambda: self._root.attributes("-topmost", True))
            except Exception:
                pass

    def stop(self) -> None:
        if self._root:
            try:
                self._root.after(0, self._root.destroy)
            except Exception:
                pass


class FR72TrayController:
    def __init__(self, on_exit: Optional[Callable[[], None]] = None) -> None:
        self.on_exit = on_exit
        self._icon: Optional[pystray.Icon] = None
        self._widget: Optional[MonitorControlWidget] = None

    def _open_ui(self, icon=None, item=None) -> None:
        try:
            webbrowser.open(DASHBOARD_URL)
        except Exception:
            pass

    def _show_widget(self, icon=None, item=None) -> None:
        if self._widget:
            self._widget.show()

    def _toggle_monitor(self, icon=None, item=None) -> None:
        mon = get_global_monitor()
        settings = get_all_settings()
        watch_dir = settings.get("watched_folder") or r"C:\FR72_Test"
        active = bool(getattr(mon, "_running", False) and not getattr(mon, "_paused", False))
        if active:
            if hasattr(mon, "pause"):
                mon.pause()
            elif hasattr(mon, "stop"):
                mon.stop()
            save_setting("monitoring_enabled", False)
        else:
            save_setting("monitoring_enabled", True)
            if hasattr(mon, "resume") and getattr(mon, "_paused", False):
                mon.resume()
            elif hasattr(mon, "start"):
                mon.start(watch_dir)

    def _quit_app(self, icon=None, item=None) -> None:
        if self._widget:
            self._widget.stop()
        if self._icon:
            try:
                self._icon.stop()
            except Exception:
                pass
        if self.on_exit:
            self.on_exit()

    def start(self, blocking: bool = False) -> None:
        self._widget = MonitorControlWidget(
            on_open_dashboard=self._open_ui,
            on_quit_app=self._quit_app,
        )
        self._widget.start()

        menu = pystray.Menu(
            pystray.MenuItem("Open Dashboard", self._open_ui, default=True),
            pystray.MenuItem("Show Monitor Box", self._show_widget),
            pystray.MenuItem("Pause / Resume Monitor", self._toggle_monitor),
            pystray.MenuItem("Quit FR72", self._quit_app),
        )
        self._icon = pystray.Icon("FR72", _build_tray_image(), "FR72 Anti-Ransomware", menu)

        if blocking:
            self._icon.run()
        else:
            threading.Thread(target=self._icon.run, daemon=True).start()

    def stop(self) -> None:
        if self._widget:
            self._widget.stop()
        if self._icon:
            try:
                self._icon.stop()
            except Exception:
                pass
