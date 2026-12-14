"""Tier 1: Local Sensory Engine for Windows.

Captures active window metadata and tracks idle/AFK time with ~0% CPU usage.
Includes ctypes-based GetLastInputInfo, system sleep/hibernation gap detection,
active focus enforcement, and privacy scrubbing.
"""

import ctypes
from datetime import datetime, date
import os
import re
import threading
import time
from typing import Callable, Optional, Tuple

import psutil
import win32gui
import win32process

from core.config import AppConfig
from core.guardian import FocusGuardian
from core.privacy import sanitize_title
from core.storage import ActivityStorage

_RE_WIN_PATH = re.compile(
    r"(?i)\b[a-zA-Z]:\\(?:[^\\/:*?\"<>|\r\n]+\\)*([^\\/:*?\"<>|\r\n]+\\[^\\/:*?\"<>|\r\n]+)"
)
_RE_WIN_SINGLE_PATH = re.compile(r"(?i)\b[a-zA-Z]:\\([^\\/:*?\"<>|\r\n]+)")
_RE_UNIX_PATH = re.compile(r"/(?:[^/\s]+/)+([^/\s]+/[^/\s]+)")
_RE_TITLE_PREFIX = re.compile(r"^\s*[\(\[]\d+[\)\]]\s*")
_BROWSER_PROCS = frozenset(("chrome.exe", "msedge.exe", "brave.exe", "firefox.exe", "opera.exe"))
_MEETING_CALL_MARKERS = ("meeting", "google meet:", "huddle", "in call", "call in progress", "screen sharing", "meet.google.com")
_USERNAME_RE_CACHE: dict[str, re.Pattern[str]] = {}


def _scrub_file_paths(title: str) -> str:
    """Strip absolute Windows/Unix paths, user directories, and usernames from window titles."""
    if not title:
        return title

    scrubbed = title.replace("ΓÇö", "—") if "ΓÇö" in title else title

    # 1. Scrub Windows user home directory: C:\Users\<Username>\ -> ~\
    user_profile = os.environ.get("USERPROFILE", "")
    if user_profile and user_profile in scrubbed:
        scrubbed = scrubbed.replace(user_profile, "~")

    username = os.environ.get("USERNAME", "")

    # 2. General Windows drive absolute path: C:\...\folder\file.ext -> folder\file.ext
    if ":\\" in scrubbed:
        scrubbed = _RE_WIN_PATH.sub(r"\1", scrubbed)
        scrubbed = _RE_WIN_SINGLE_PATH.sub(r"\1", scrubbed)

    # 3. Unix-style paths: /home/username/... -> ...
    if "/" in scrubbed:
        scrubbed = _RE_UNIX_PATH.sub(r"\1", scrubbed)

    # 4. Scrub any remaining explicit occurrences of username if length > 2
    if username and len(username) > 2:
        user_re = _USERNAME_RE_CACHE.get(username)
        if user_re is None:
            user_re = re.compile(rf"(?i)\b{re.escape(username)}\b")
            _USERNAME_RE_CACHE[username] = user_re
        scrubbed = user_re.sub("[User]", scrubbed)

    return scrubbed


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]


def get_idle_time_seconds() -> float:
    """Calculate exact seconds since the last mouse or keyboard input on Windows."""
    lii = LASTINPUTINFO()
    lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
    if ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii)):
        tick_count = ctypes.windll.kernel32.GetTickCount()
        # Handle 32-bit integer wrap-around gracefully
        elapsed_millis = (tick_count - lii.dwTime) & 0xFFFFFFFF
        return elapsed_millis / 1000.0
    return 0.0


def check_active_audio_playback() -> Tuple[bool, Optional[str]]:
    """Check if any application is actively rendering audio through Windows CoreAudio.

    Uses pycaw to inspect AudioSessionState (1 = Active).
    Ensures COM is initialized on the calling thread (crucial for background worker threads).
    Returns (True, process_name) if audio is actively playing, else (False, None).
    """
    need_co_uninit = False
    try:
        hr = ctypes.windll.ole32.CoInitialize(None)
        if hr == 0:  # S_OK: newly initialized for this thread
            need_co_uninit = True
    except Exception:
        pass

    try:
        try:
            from pycaw.utils import AudioUtilities  # type: ignore # Canonical modern pycaw module
        except ImportError:
            from pycaw.pycaw import AudioUtilities  # type: ignore

        sessions = AudioUtilities.GetAllSessions()
        for session in sessions:
            if session.State == 1 and session.Process:
                return True, session.Process.name()
    except Exception:
        pass
    finally:
        if need_co_uninit:
            try:
                ctypes.windll.ole32.CoUninitialize()
            except Exception:
                pass
    return False, None


class SensoryEngine:
    """Windows active window & AFK sensory tracker."""

    def __init__(
        self,
        config: AppConfig,
        storage: ActivityStorage,
        on_day_change: Optional[Callable[[str], None]] = None,
    ):
        self.config = config
        self.storage = storage
        self.on_day_change = on_day_change
        self.guardian = FocusGuardian(self.config.guardian)

        self._running = False
        self._paused = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

        self.last_tick_monotonic = time.monotonic()
        self.last_tick_time = self.last_tick_monotonic
        self._last_browser_title = ""
        self.current_window_process = ""
        self.current_window_title = ""
        self._was_afk = False
        self._suspended = False
        self._pid_name_cache: dict[int, str] = {}
        self._last_window_key = None
        self._last_window_result: Optional[Tuple[str, str]] = None
        self._broadcast_hub_getter = None
        self._meeting_keywords = tuple(
            k.lower() for k in getattr(self.config.tracker, "meeting_keywords", [])
        )
        self._meeting_processes = frozenset(
            p.lower() for p in getattr(self.config.tracker, "meeting_processes", [])
        )
        from core.power_events import PowerEventMonitor
        self._power_monitor = PowerEventMonitor(self._on_power_event)

    def _on_power_event(self, kind):
        self._suspended = True
        try:
            self.storage.record_power_event(kind)
        finally:
            if kind == 'resume':
                # Resume capture even if persisting the notification failed.
                self.last_tick_monotonic=time.monotonic()
                self.last_tick_time=self.last_tick_monotonic
                self._was_afk=False
                self._suspended=False

    TITLE_CONFIRMED_PROCESSES = {"slack.exe", "slack"}

    def is_meeting_active(self, proc_name: str, title: str) -> bool:
        """Detect if foreground window is an active video conference or meeting."""
        proc = (proc_name or "").lower()
        title_lower = (title or "").lower()
        kw_hit = any(kw in title_lower for kw in self._meeting_keywords)

        # Chat applications (e.g. Slack) only count as meetings when an active Huddle/Call is verified in title
        if proc in self.TITLE_CONFIRMED_PROCESSES or any(p in proc for p in self.TITLE_CONFIRMED_PROCESSES):
            return kw_hit

        # A foreground chat client is not proof of an active call. Require a
        # call-specific title as well; silent screen shares can still qualify.
        known_process = proc in self._meeting_processes
        return (known_process or kw_hit) and any(k in title_lower for k in _MEETING_CALL_MARKERS)

    def get_active_window_info(self) -> Tuple[str, str]:
        """Fetch foreground window process name and sanitized window title."""
        try:
            hwnd = win32gui.GetForegroundWindow()
            if not hwnd:
                return "System", "Idle Desktop"

            raw_window_text = win32gui.GetWindowText(hwnd).strip()
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            if pid <= 0:
                cleaned_raw = _RE_TITLE_PREFIX.sub("", _scrub_file_paths(raw_window_text)).strip()
                return "System", cleaned_raw or "Desktop"

            policy = self.config.privacy
            privacy_sig = (
                len(policy.ignored_apps),
                len(policy.ignored_titles),
                len(policy.mask_titles),
                len(policy.custom_title_masks),
            )
            win_key = (hwnd, pid, raw_window_text, privacy_sig)
            if win_key == self._last_window_key and self._last_window_result is not None:
                return self._last_window_result

            proc_name = self._pid_name_cache.get(pid)
            if proc_name is None:
                try:
                    proc = psutil.Process(pid)
                    proc_name = proc.name()
                    if len(self._pid_name_cache) >= 64:
                        self._pid_name_cache.clear()
                    self._pid_name_cache[pid] = proc_name
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess, psutil.Error):
                    proc_name = "Unknown"

            raw_title = _RE_TITLE_PREFIX.sub("", _scrub_file_paths(raw_window_text)).strip()

            # Browser Title Debounce (50ms settle time to catch tab switches)
            if proc_name.lower() in _BROWSER_PROCS:
                if raw_title != self._last_browser_title:
                    time.sleep(0.05)
                    try:
                        raw_title = _RE_TITLE_PREFIX.sub(
                            "", _scrub_file_paths(win32gui.GetWindowText(hwnd).strip())
                        ).strip()
                    except Exception:
                        pass
                    self._last_browser_title = raw_title

            masked_title = sanitize_title(proc_name, raw_title, policy)
            result = (proc_name, masked_title if masked_title is not None else "[Ignored Application]")
            self._last_window_key = win_key
            self._last_window_result = result
            return result

        except Exception as e:
            return "System", f"Unknown ({e})"

    def tick(self) -> None:
        """Single sampling step."""
        now_mono = time.monotonic()
        # Defensive delta calculation supporting monotonic clock & test mock overrides of last_tick_time
        used_monotonic = False
        if hasattr(self, "last_tick_time") and self.last_tick_time != getattr(self, "last_tick_monotonic", now_mono):
            elapsed = time.time() - self.last_tick_time
            self.last_tick_time = time.time()
            self.last_tick_monotonic = now_mono
        else:
            elapsed = now_mono - self.last_tick_monotonic
            used_monotonic = True

        # Guard against zero or fractional deltas
        elapsed_sec = int(round(elapsed))
        if elapsed_sec <= 0:
            return

        # 1. System Sleep / Hibernation Gap Detection
        # If wall clock jumped significantly more than the tick interval, the machine was asleep
        sleep_gap_threshold = max(self.config.tracker.tick_interval_seconds * 3, 60)
        if used_monotonic:
            if elapsed_sec > sleep_gap_threshold:
                self.last_tick_monotonic = now_mono
            else:
                self.last_tick_monotonic += elapsed_sec
            self.last_tick_time = self.last_tick_monotonic
        if elapsed_sec > sleep_gap_threshold:
            self._was_afk = True
            sleep_label = "System Sleep / Hibernation"
            if elapsed_sec >= 7200:
                sleep_label = "System Sleep / Inactive Gap"
                print(f"[SensoryEngine] Long system sleep/gap detected: {elapsed_sec // 3600}h. Attributing to Inactive.")
            else:
                print(f"[SensoryEngine] System sleep/gap detected: {elapsed_sec}s. Attributing to AFK.")

            self.storage.record_activity("System", "Unobserved / Offline Gap", elapsed_sec, is_afk=False, force_flush=True)
            self.guardian.check_and_nudge("AFK", "System Sleep", elapsed_sec, is_afk=True)
            return

        # 2. Check Input Idle Time (AFK) with Smart Media & Audio Awareness
        idle_seconds = get_idle_time_seconds()
        proc_name, title = self.get_active_window_info()

        is_meeting = self.is_meeting_active(proc_name, title)

        is_media = any(
            marker in title.lower() or marker in proc_name.lower()
            for marker in ("youtube", "netflix", "vlc", "spotify", "twitch", "prime video", "potplayer", "mpv", "netmirror")
        )

        audio_playing = False
        audio_proc = None
        # Check active audio rendering only when keyboard/mouse reaches standard idle threshold (0% CPU idle check)
        if idle_seconds >= self.config.tracker.idle_threshold_seconds:
            audio_playing, audio_proc = check_active_audio_playback()

        # Differentiate Foreground Audio (active engagement with window) vs Background Audio (e.g. Spotify while away)
        is_foreground_audio = False
        if audio_playing and audio_proc:
            a_proc = audio_proc.lower()
            p_proc = proc_name.lower()
            if a_proc == p_proc or (a_proc.endswith(".exe") and a_proc[:-4] == p_proc):
                is_foreground_audio = True

        if is_meeting:
            effective_idle_threshold = getattr(
                self.config.tracker, "meeting_idle_threshold_seconds", 1800
            )
        elif is_foreground_audio:
            effective_idle_threshold = max(
                self.config.tracker.idle_threshold_seconds,
                getattr(self.config.tracker, "audio_idle_threshold_seconds", 1800),
            )
        else:
            effective_idle_threshold = self.config.tracker.idle_threshold_seconds

        is_afk = idle_seconds >= effective_idle_threshold

        if is_afk:
            if not self._was_afk:
                # Transitioned from active to AFK: retroactively reassign the initial idle interval
                reassigned = self.storage.retroactive_reassign_last_window_to_afk(int(idle_seconds))
                if reassigned > 0:
                    print(f"[SensoryEngine] Retroactively reassigned {reassigned}s from active window to AFK.")
                self._was_afk = True

            # Differentiate background audio from generic AFK
            if audio_playing and audio_proc and not is_foreground_audio:
                clean_audio_proc = audio_proc[:-4] if audio_proc.lower().endswith(".exe") else audio_proc
                afk_label = f"🎧 Background Audio ({clean_audio_proc})"
            else:
                afk_label = "Away From Keyboard / Idle"

            self.storage.record_activity("AFK", afk_label, elapsed_sec, is_afk=True)
            self.current_window_process = "AFK"
            self.current_window_title = afk_label
            self.guardian.check_and_nudge("AFK", afk_label, elapsed_sec, is_afk=True)
            self._broadcast_tick("AFK", afk_label, elapsed_sec, is_afk=True)
            return

        # Active focus resumed
        self._was_afk = False

        # 3. Active Foreground Window Sampling
        # If app is in ignored list, do not log specific details
        if title == "[Ignored Application]":
            self.storage.record_excluded(elapsed_sec)
            self.current_window_process = "Excluded"
            self.current_window_title = "Excluded activity"
            self._broadcast_tick("Excluded", "Excluded activity", elapsed_sec, is_afk=False)
            return

        self.storage.record_activity(proc_name, title, elapsed_sec, is_afk=False)
        self.current_window_process = proc_name
        self.current_window_title = title
        self.guardian.check_and_nudge(proc_name, title, elapsed_sec, is_afk=False)
        self._broadcast_tick(proc_name, title, elapsed_sec, is_afk=False)

    def _broadcast_tick(self, proc: str, title: str, elapsed_sec: int, is_afk: bool) -> None:
        """Forward tick to web SSE broadcast hub without blocking."""
        try:
            if self._broadcast_hub_getter is None:
                from web.services.broadcast_hub import get_broadcast_hub
                self._broadcast_hub_getter = get_broadcast_hub
            hub = self._broadcast_hub_getter()
            if hub.client_count() > 0:
                hub.broadcast_from_thread({
                    "type": "tick",
                    "process": proc,
                    "title": title,
                    "elapsed_seconds": elapsed_sec,
                    "is_afk": is_afk,
                })
        except Exception:
            pass

    def _loop(self) -> None:
        """Background sampling loop."""
        self.last_tick_monotonic = time.monotonic()
        self.last_tick_time = self.last_tick_monotonic
        last_date_checked = self.storage._get_today_str()
        last_health_log = time.monotonic()

        while self._running:
            time.sleep(self.config.tracker.tick_interval_seconds)
            try:
                # Check for biological day rollover while running continuously
                today_iso = self.storage._get_today_str()
                if today_iso != last_date_checked:
                    yesterday_iso = last_date_checked
                    last_date_checked = today_iso
                    self.last_tick_monotonic = time.monotonic()  # Reset tick anchor so sleep isn't dumped into new day
                    self.last_tick_time = self.last_tick_monotonic
                    print(f"[SensoryEngine] Biological day boundary crossed: {yesterday_iso} -> {today_iso}")
                    if self.on_day_change:
                        try:
                            # Run day change audit in background thread so 30-60s AI/Resend calls do not freeze sampling
                            cb_thread = threading.Thread(
                                target=self.on_day_change,
                                args=(yesterday_iso,),
                                name="DayChangeAuditThread",
                                daemon=True,
                            )
                            cb_thread.start()
                        except Exception as ex:
                            print(f"[SensoryEngine] Day change callback dispatch error: {ex}")

                if not self._paused and not self._suspended:
                    self.tick()
                if time.monotonic() - last_health_log >= 60:
                    print(f'[Tracker health] paused={self._paused} suspended={self._suspended} '
                          f'last_capture={self.storage.current_data.get("last_updated_utc")}')
                    last_health_log = time.monotonic()

            except Exception as e:
                print(f"[SensoryEngine] Error during tick: {e}")

    def start(self, background: bool = True) -> None:
        """Start the sensory tracker engine."""
        with self._lock:
            if self._running:
                return
            self._running = True
            self._power_monitor.start()
            self._paused = False
            self.last_tick_monotonic = time.monotonic()
            self.last_tick_time = self.last_tick_monotonic

            if background:
                self._thread = threading.Thread(target=self._loop, name="SensoryEngineThread", daemon=True)
                self._thread.start()
            else:
                self._loop()

    def pause(self) -> None:
        """Temporarily pause tracking."""
        with self._lock:
            self._paused = True
            self.storage.flush()

    def resume(self) -> None:
        """Resume tracking."""
        with self._lock:
            self._paused = False
            self.last_tick_monotonic = time.monotonic()
            self.last_tick_time = self.last_tick_monotonic

    def is_paused(self) -> bool:
        return self._paused

    def is_running(self) -> bool:
        return self._running

    def stop(self) -> None:
        """Stop tracking and flush pending data to disk."""
        with self._lock:
            self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)
        self._power_monitor.stop()
        self.storage.close()
