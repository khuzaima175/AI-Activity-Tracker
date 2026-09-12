"""Focus Guardian & Gentle Rabbit Hole Nudges for Windows.

Monitors continuous distraction streaks on social media / video streaming
during configured focus hours (e.g. 09:00 - 18:00) and displays a friendly,
encouraging Windows Toast notification when you exceed the configured threshold (e.g. 45m).
"""

from datetime import datetime, time as dtime
import time
from typing import Optional

from core.config import FocusGuardianConfig


def is_time_in_range(start_str: str, end_str: str, current_time: Optional[dtime] = None) -> bool:
    """Check if the current local time falls within start_str and end_str (HH:MM format)."""
    if current_time is None:
        current_time = datetime.now().time()

    try:
        sh, sm = [int(p) for p in start_str.split(":", 1)]
        eh, em = [int(p) for p in end_str.split(":", 1)]
        start = dtime(sh, sm)
        end = dtime(eh, em)

        if start <= end:
            return start <= current_time <= end
        else:
            # Over midnight (e.g., 22:00 to 04:00)
            return current_time >= start or current_time <= end
    except Exception:
        return True


class FocusGuardian:
    """Monitors distraction duration during focus hours and sends subtle toast nudges."""

    PLATFORM_NAMES = {
        "youtube": "YouTube",
        "netflix": "Netflix",
        "instagram": "Instagram",
        "facebook": "Facebook",
        "twitter": "X / Twitter",
        "x.com": "X / Twitter",
        "tiktok": "TikTok",
        "reddit": "Reddit",
        "twitch": "Twitch",
    }

    def __init__(self, config: FocusGuardianConfig):
        self.config = config
        self.consecutive_distraction_seconds: int = 0
        self.consecutive_work_seconds: int = 0
        self.last_nudge_timestamp: float = 0.0
        self.current_platform: str = "Entertainment"

    def is_educational_content(self, title: str) -> bool:
        """Check if window title matches educational learning keywords or whitelisted tech creators."""
        title_lower = title.lower()
        edu_keywords = getattr(self.config, "educational_keywords", [])
        if any(kw.lower() in title_lower for kw in edu_keywords):
            return True

        whitelisted = getattr(self.config, "whitelisted_channels", [])
        return any(creator.lower() in title_lower for creator in whitelisted)

    def identify_distraction_platform(self, proc_name: str, title: str) -> Optional[str]:
        """Check if current active window matches any distraction keyword and return friendly name."""
        # Suppress false positives if watching educational tutorials or study content
        if self.is_educational_content(title):
            return None

        target_str = f"{proc_name} {title}".lower()

        import re
        for kw in self.config.distraction_keywords:
            kw_l = kw.lower()
            if kw_l == "x.com":
                # Ensure x.com is not matched as a substring of dropbox.com, box.com, tax.com, etc.
                if re.search(r"(?:^|[\s/@:.?#&=-])x\.com(?=$|[\s/@:.?#&=-])", target_str):
                    return self.PLATFORM_NAMES.get(kw_l, "X / Twitter")
            else:
                if kw_l in target_str:
                    return self.PLATFORM_NAMES.get(kw_l, kw.capitalize())
        return None

    def send_toast_nudge(self, message: str) -> bool:
        """Send native Windows Toast notification."""
        try:
            from winotify import Notification, audio

            toast = Notification(
                app_id="Silent AI Daily Auditor",
                title="🧘 Gentle Focus Nudge",
                msg=message,
                duration="short",
            )
            toast.set_audio(audio.Default, loop=False)
            toast.show()
            return True
        except Exception as e:
            # Fallback or console logging if toast fails
            print(f"[FocusGuardian] Toast notification notice: {message} ({e})")
            return False

    def check_and_nudge(
        self,
        proc_name: str,
        title: str,
        elapsed_sec: int,
        is_afk: bool,
        current_time: Optional[dtime] = None,
        current_timestamp: Optional[float] = None,
    ) -> Optional[str]:
        """Evaluate current focus state and trigger nudge if threshold is crossed."""
        if not self.config.enabled:
            return None

        if current_timestamp is None:
            current_timestamp = time.time()

        # Check if we are within configured focus hours (e.g. 09:00 - 18:00)
        in_focus_window = is_time_in_range(
            self.config.focus_hours_start,
            self.config.focus_hours_end,
            current_time=current_time,
        )

        if not in_focus_window:
            # Outside focus hours (free personal time): reset streak
            self.consecutive_distraction_seconds = 0
            self.consecutive_work_seconds = 0
            return None

        # Check if AFK (rest break away from keyboard)
        if is_afk:
            self.consecutive_work_seconds += elapsed_sec
            if self.consecutive_work_seconds >= 180:  # 3 minutes away from desk resets streak
                self.consecutive_distraction_seconds = 0
            return None

        # Check if current window is a distraction
        platform = self.identify_distraction_platform(proc_name, title)

        if platform:
            self.current_platform = platform
            self.consecutive_distraction_seconds += elapsed_sec
            self.consecutive_work_seconds = 0

            threshold_seconds = self.config.nudge_threshold_minutes * 60
            cooldown_seconds = self.config.cooldown_minutes * 60

            if self.consecutive_distraction_seconds >= threshold_seconds:
                # Check cooldown to prevent frequent annoyance
                if (current_timestamp - self.last_nudge_timestamp) >= cooldown_seconds:
                    mins = max(self.config.nudge_threshold_minutes, self.consecutive_distraction_seconds // 60)
                    message = (
                        f"Hey {self.config.user_name}, you've been on {platform} for {mins}m. "
                        f"Ready for a quick stretch or back to coding?"
                    )
                    self.send_toast_nudge(message)
                    self.last_nudge_timestamp = current_timestamp
                    print(f"\n[FocusGuardian] Nudge delivered: {message}")
                    return message

            return None
        else:
            # Active work / productive application
            self.consecutive_work_seconds += elapsed_sec
            if self.consecutive_work_seconds >= 120:  # 2 minutes of sustained focus resets streak
                self.consecutive_distraction_seconds = 0
            return None
