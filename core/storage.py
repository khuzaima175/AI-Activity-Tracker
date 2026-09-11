"""Crash-safe local storage for The Silent AI Daily Auditor.

Implements atomic writes on Windows (using temporary file + os.replace)
and the 'Next-Boot Recovery' pattern to audit missed days after sudden shutdowns.
"""

from datetime import datetime, date
import json
import os
from pathlib import Path
import shutil
from typing import Any, Dict, List, Optional
from core.config import StorageConfig


class ActivityStorage:
    """Manages crash-safe local persistence for daily tracked activity."""

    def __init__(self, config: StorageConfig):
        self.config = config
        self.temp_file = config.temp_file_path
        self.reports_folder = config.reports_folder
        self.archive_folder = config.archive_folder

        # Ensure directories exist
        self.temp_file.parent.mkdir(parents=True, exist_ok=True)
        self.reports_folder.mkdir(parents=True, exist_ok=True)
        self.archive_folder.mkdir(parents=True, exist_ok=True)

        self.current_data: Dict[str, Any] = self._load_or_initialize()
        self._dirty: bool = False
        self._last_flush_time: float = 0.0

    def _get_today_str(self) -> str:
        return date.today().isoformat()

    def _default_schema(self, for_date: Optional[str] = None) -> Dict[str, Any]:
        d_str = for_date or self._get_today_str()
        now_iso = datetime.now().isoformat()
        return {
            "date": d_str,
            "created_at": now_iso,
            "last_updated": now_iso,
            "total_tracked_seconds": 0,
            "afk_seconds": 0,
            "activities": {},  # { process_name: { window_title: seconds } }
            "timeline_blocks": [],  # [ { start, end, process, title, duration_seconds } ]
            "audited": False,
        }

    def _load_or_initialize(self) -> Dict[str, Any]:
        """Load temp file if exists and matches today; otherwise initialize."""
        if self.temp_file.exists():
            try:
                with open(self.temp_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict) and "date" in data:
                        # If it's today's data, resume tracking
                        if data["date"] == self._get_today_str():
                            return data
            except Exception as e:
                print(f"[Storage] Warning: Failed to read existing temp file ({e}). Starting fresh.")

        return self._default_schema()

    def check_for_unaudited_previous_day(self) -> Optional[Dict[str, Any]]:
        """Check if temp_today.json contains un-audited data from a previous day (e.g. yesterday)."""
        if not self.temp_file.exists():
            return None

        try:
            with open(self.temp_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if not isinstance(data, dict):
                    return None

                file_date = data.get("date")
                today_str = self._get_today_str()
                is_audited = data.get("audited", False)
                total_time = data.get("total_tracked_seconds", 0)

                # Previous day and not audited and has meaningful activity (>60s)
                if file_date and file_date != today_str and not is_audited and total_time > 60:
                    return data
        except Exception as e:
            print(f"[Storage] Warning reading temp file for previous day audit: {e}")

        return None

    def record_activity(
        self,
        process_name: str,
        window_title: str,
        duration_seconds: int,
        is_afk: bool = False,
        force_flush: bool = False,
    ) -> None:
        """Record an interval of active window focus or AFK time."""
        now = datetime.now()
        today_str = self._get_today_str()

        # Day transition check while running continuously overnight
        if self.current_data["date"] != today_str:
            # We crossed midnight!
            self.flush()
            # Return or caller will handle rollover
            return

        self.current_data["last_updated"] = now.isoformat()
        self.current_data["total_tracked_seconds"] += duration_seconds

        if is_afk:
            self.current_data["afk_seconds"] += duration_seconds
            p_name = "AFK"
            w_title = "Away From Keyboard / Idle"
        else:
            p_name = process_name or "Unknown"
            w_title = window_title or "Untitled Window"

        # Update per-app tally
        activities = self.current_data.setdefault("activities", {})
        app_dict = activities.setdefault(p_name, {})
        app_dict[w_title] = app_dict.get(w_title, 0) + duration_seconds

        # Update timeline blocks
        blocks = self.current_data.setdefault("timeline_blocks", [])
        time_str = now.strftime("%H:%M")

        if blocks and blocks[-1]["process"] == p_name and blocks[-1]["title"] == w_title:
            # Extend existing block
            blocks[-1]["end"] = time_str
            blocks[-1]["duration_seconds"] += duration_seconds
        else:
            # Start new block
            blocks.append(
                {
                    "start": time_str,
                    "end": time_str,
                    "process": p_name,
                    "title": w_title,
                    "duration_seconds": duration_seconds,
                }
            )

        self._dirty = True

        if force_flush or (now.timestamp() - self._last_flush_time >= 5):
            self.flush()

    def flush(self) -> None:
        """Atomically persist current data to temp_today.json using temp file + os.replace."""
        if not self._dirty and self.temp_file.exists():
            return

        temp_swap = self.temp_file.with_name(f"{self.temp_file.name}.tmp")
        try:
            with open(temp_swap, "w", encoding="utf-8") as f:
                json.dump(self.current_data, f, indent=2, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())

            # Atomic swap on Windows
            os.replace(temp_swap, self.temp_file)
            self._dirty = False
            self._last_flush_time = datetime.now().timestamp()
        except Exception as e:
            print(f"[Storage] Error during atomic flush to {self.temp_file}: {e}")
            if temp_swap.exists():
                try:
                    temp_swap.unlink()
                except Exception:
                    pass

    def archive_day(self, data: Optional[Dict[str, Any]] = None) -> Path:
        """Archive audited data to archive folder and reset current state."""
        target_data = data or self.current_data
        day_date = target_data.get("date", self._get_today_str())
        archive_path = self.archive_folder / f"activity_{day_date}.json"

        # Mark audited and save archive
        target_data["audited"] = True
        try:
            with open(archive_path, "w", encoding="utf-8") as f:
                json.dump(target_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[Storage] Error writing archive file {archive_path}: {e}")

        # If we archived the active temp file, reset it for today
        if data is None or data.get("date") == self.current_data.get("date"):
            self.current_data = self._default_schema()
            self._dirty = True
            self.flush()
        else:
            # If we audited a previous day file that was sitting on disk
            if self.temp_file.exists():
                try:
                    # Clear out the old file and re-init for today
                    self.current_data = self._default_schema()
                    self._dirty = True
                    self.flush()
                except Exception as e:
                    print(f"[Storage] Error resetting temp file after previous day archive: {e}")

        return archive_path

    def get_current_data(self) -> Dict[str, Any]:
        """Return a copy of the current tracked metrics."""
        return dict(self.current_data)
