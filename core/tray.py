"""Optional Windows System Tray icon integration using pystray and Pillow.

Runs on the main thread to handle Windows UI messages while the sensory engine
operates on a daemon background thread (Pro-Tip #3).
"""

import os
import subprocess
from typing import Callable, Optional
from PIL import Image, ImageDraw


def create_tray_icon_image(color: str = "#2ECC71") -> Image.Image:
    """Generate a clean 64x64 circle icon in memory."""
    img = Image.new("RGBA", (64, 64), color=(0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Outer circle
    draw.ellipse((4, 4, 60, 60), fill="#1E1E2E", outline=color, width=4)
    # Inner glowing dot
    draw.ellipse((20, 20, 44, 44), fill=color)
    return img


class SystemTrayApp:
    """Handles the Windows system tray icon and contextual menu actions."""

    def __init__(
        self,
        on_pause_toggle: Callable[[], bool],
        on_run_audit: Callable[[], None],
        on_open_logs: Callable[[], None],
        on_exit: Callable[[bool], None],
        on_view_status: Optional[Callable[[], None]] = None,
        on_open_web: Optional[Callable[[], None]] = None,
    ):
        self.on_pause_toggle = on_pause_toggle
        self.on_run_audit = on_run_audit
        self.on_open_logs = on_open_logs
        self.on_exit = on_exit
        self.on_view_status = on_view_status
        self.on_open_web = on_open_web

        self.icon = None
        self._is_paused = False

    def _toggle_pause(self, icon, item):
        self._is_paused = self.on_pause_toggle()
        new_color = "#E74C3C" if self._is_paused else "#2ECC71"
        self.icon.icon = create_tray_icon_image(new_color)
        self.icon.title = f"AI Daily Auditor ({'Paused' if self._is_paused else 'Tracking'})"

    def _trigger_audit(self, icon, item):
        print("[Tray] Manual audit requested from system tray.")
        self.on_run_audit()

    def _view_status_action(self, icon, item):
        if self.on_view_status:
            self.on_view_status()

    def _open_web_action(self, icon, item):
        if self.on_open_web:
            self.on_open_web()

    def _open_logs_folder(self, icon, item):
        self.on_open_logs()

    def _exit_clean(self, icon, item):
        self.icon.stop()
        self.on_exit(False)

    def _exit_and_audit(self, icon, item):
        self.icon.stop()
        self.on_exit(True)

    def run(self):
        """Run the pystray loop (blocking on main thread)."""
        import pystray
        from pystray import MenuItem as item, Menu

        menu_items = [
            item("AI Daily Auditor (Active)", lambda: None, enabled=False),
            Menu.SEPARATOR,
            item(lambda text: "Resume Tracking" if self._is_paused else "Pause Tracking", self._toggle_pause),
        ]
        if self.on_open_web:
            menu_items.append(item("Open Web Dashboard", self._open_web_action))
        if self.on_view_status:
            menu_items.append(item("View Today's Status", self._view_status_action))
        menu_items.extend([
            item("Run Audit Now", self._trigger_audit),
            item("Open Daily Logs Folder", self._open_logs_folder),
            Menu.SEPARATOR,
            item("Exit & Generate Report", self._exit_and_audit),
            item("Exit (Save State Only)", self._exit_clean),
        ])

        menu = Menu(*menu_items)

        self.icon = pystray.Icon(
            name="AI_Daily_Auditor",
            icon=create_tray_icon_image("#2ECC71"),
            title="Silent AI Daily Auditor (Tracking)",
            menu=menu,
        )
        self.icon.run()
