"""Crash-safe local storage for The Silent AI Daily Auditor.

Implements atomic writes on Windows (using temporary file + os.replace),
thread-safe access via RLock, retroactive AFK time reassignment,
and non-destructive checkpointing for evening audits.
"""

import copy
from datetime import datetime, date, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
import threading
import time
import uuid
from typing import Any, Dict, List, Optional
from core.config import StorageConfig
from core.snapshots import snapshot_order


def get_logical_date(now: Optional[datetime] = None, cutoff_hour: int = 4) -> str:
    """Calculate the logical/biological day string (YYYY-MM-DD).

    Anchored to cutoff_hour (default 04:00 AM) so late-night sprints (e.g. 23:00 - 03:00)
    remain part of the preceding day's audit and narrative chronicle.
    """
    if now is None:
        now = datetime.now()
    logical_dt = now - timedelta(hours=cutoff_hour)
    return logical_dt.date().isoformat()


class ActivityStorage:
    """Manages crash-safe, thread-safe local persistence for daily tracked activity."""

    AUTO_FLUSH_INTERVAL_SECONDS = 15
    AUTO_MIRROR_INTERVAL_SECONDS = 60

    def __init__(self, config: StorageConfig):
        self.config = config
        self.temp_file = config.temp_file_path
        self.reports_folder = config.reports_folder
        self.archive_folder = config.archive_folder

        # Ensure directories exist
        self.temp_file.parent.mkdir(parents=True, exist_ok=True)
        self.reports_folder.mkdir(parents=True, exist_ok=True)
        self.archive_folder.mkdir(parents=True, exist_ok=True)

        self._lock = threading.RLock()
        self._io_lock = threading.RLock()
        from core.history import HistoryStore
        self.history = HistoryStore(self.temp_file.parent / "history.sqlite3")
        self.current_data: Dict[str, Any] = self._load_or_initialize()
        self._dirty: bool = False
        self._mutation_seq: int = 0
        self._last_flush_time: float = float("-inf")
        self._last_mirror_time: float = float("-inf")
        self._force_new_block = False
        events=self.current_data.get('power_events',[])
        if events:
            try:
                self._force_new_block=datetime.fromisoformat(events[-1]['timestamp_utc']) >= datetime.fromisoformat(self.current_data['last_updated_utc'])
            except (KeyError,TypeError,ValueError):
                pass

    def _get_today_str(self) -> str:
        cutoff = getattr(self.config, "day_boundary_cutoff_hour", 4)
        return get_logical_date(cutoff_hour=cutoff)

    def _default_schema(self, for_date: Optional[str] = None) -> Dict[str, Any]:
        d_str = for_date or self._get_today_str()
        now_local = datetime.now()
        now_utc = datetime.now(timezone.utc)
        return {
            "date": d_str,
            "created_at": now_local.isoformat(),
            "last_updated": now_local.isoformat(),
            "last_updated_utc": now_utc.isoformat(),
            "total_tracked_seconds": 0,
            "afk_seconds": 0,
            "activities": {},  # { process_name: { window_title: seconds } }
            "timeline_blocks": [],  # [ { start, end, process, title, duration_seconds } ]
            "power_events": [],
            "audited": False,
        }

    def _load_or_initialize(self) -> Dict[str, Any]:
        """Load temp file if exists and matches today; otherwise initialize."""
        if self.temp_file.exists():
            try:
                with open(self.temp_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict) and "date" in data:
                        # Keep the last capture, including an already-audited day.
                        # Only the capture writer rolls it over after archiving it.
                        return data
            except Exception as e:
                print(f"[Storage] Warning: Failed to read existing temp file ({e}). Starting fresh.")

        return self._default_schema()

    def _write_archive(self, data):
        """Write a non-regressing checkpoint without modifying live capture."""
        target = copy.deepcopy(data)
        archive_path = self.archive_folder / f"activity_{target['date']}.json"
        # The transactional mirror arbitrates checkpoints from other processes.
        self.history.save_day(target)
        mirrored = self.history.read_day(target['date'])
        if mirrored and snapshot_order(mirrored) > snapshot_order(target):
            target = mirrored
        if archive_path.exists():
            with archive_path.open(encoding='utf-8') as handle:
                previous = json.load(handle)
            if snapshot_order(previous) > snapshot_order(target):
                target = previous
        swap = archive_path.with_name(f'{archive_path.name}.{uuid.uuid4().hex}.tmp')
        try:
            with swap.open('w', encoding='utf-8') as handle:
                json.dump(target, handle, indent=2, ensure_ascii=False)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(swap, archive_path)
        finally:
            swap.unlink(missing_ok=True)
        self.history.save_day(target)
        return archive_path

    def _rollover_if_needed(self):
        today = self._get_today_str()
        if self.current_data['date'] == today:
            return
        # Fail without resetting if persistence fails. A previous audit is only
        # a checkpoint; it does not mean subsequent capture can be discarded.
        self._write_archive(self.current_data)
        self.current_data = self._default_schema(today)
        self._force_new_block = True
        self._dirty = True
        self._mutation_seq += 1

    def reload(self) -> Dict[str, Any]:
        """Reload the latest data from the temp file on disk into memory."""
        with self._lock:
            self.current_data = self._load_or_initialize()
            return self.current_data

    def _load_or_init(self) -> Dict[str, Any]:
        """Alias for reload()."""
        return self.reload()

    def check_for_unaudited_previous_day(self) -> Optional[Dict[str, Any]]:
        """Check if temp_today.json contains un-audited data from a previous day.

        If found, immediately creates a pre-archive safety snapshot so that
        unexpected crashes or failed network requests cannot obliterate the data.
        """
        with self._lock:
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
                    if data.get('audited_tracked_seconds') is not None:
                        is_audited = is_audited and data.get('total_tracked_seconds', 0) <= data['audited_tracked_seconds']
                    total_time = data.get("total_tracked_seconds", 0)

                    if file_date and file_date != today_str and not is_audited and total_time > 60:
                        # Safety Pre-Archive Backup: Guarantee raw data persistence
                        backup_path = self.archive_folder / f"activity_{file_date}_raw.json"
                        if not backup_path.exists():
                            try:
                                with open(backup_path, "w", encoding="utf-8") as bf:
                                    json.dump(data, bf, indent=2, ensure_ascii=False)
                                print(f"[Storage] Safety pre-archive backup created: {backup_path.name}")
                            except Exception as bex:
                                print(f"[Storage] Warning: Failed to create safety backup: {bex}")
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
        """Record an interval of active window focus or AFK time in a thread-safe manner."""
        with self._lock:
            now_local = datetime.now()
            now_utc = datetime.now(timezone.utc)
            today_str = self._get_today_str()

            self._rollover_if_needed()

            # Check for unmonitored wall-clock gap (e.g. system sleep or tracker restart)
            last_up_utc = self.current_data.get("last_updated_utc")
            last_up_local = self.current_data.get("last_updated")
            is_gap = False
            gap_seconds = 0.0

            gap_utc = None
            if last_up_utc:
                try:
                    prev_dt_utc = datetime.fromisoformat(last_up_utc)
                    if prev_dt_utc.tzinfo is None:
                        prev_dt_utc = prev_dt_utc.replace(tzinfo=timezone.utc)
                    gap_utc = (now_utc - prev_dt_utc).total_seconds()
                except Exception:
                    gap_utc = None

            gap_local = None
            if last_up_local:
                try:
                    prev_dt_local = datetime.fromisoformat(last_up_local)
                    gap_local = (now_local - prev_dt_local).total_seconds()
                except Exception:
                    gap_local = None

            if gap_utc is not None and gap_local is not None:
                # If last_updated was set directly without updating last_updated_utc (e.g. in tests),
                # and the divergence is not a DST shift (approx 3600s), respect the explicit update.
                diff = abs(gap_local - gap_utc)
                if diff > 10 and not (3500 <= diff <= 3700):
                    gap_seconds = gap_local
                else:
                    gap_seconds = gap_utc
            elif gap_utc is not None:
                gap_seconds = gap_utc
            elif gap_local is not None:
                gap_seconds = gap_local

            # Clock fall-back protection against negative intervals
            if gap_seconds < 0:
                gap_seconds = 0.0

            if gap_seconds - duration_seconds >= 300 and process_name != "System":
                is_gap = True
                blocks = self.current_data.setdefault("timeline_blocks", [])
                gap_start = blocks[-1]["end"] if blocks else (now_local - timedelta(seconds=gap_seconds)).strftime("%H:%M")
                gap_end = (now_local-timedelta(seconds=duration_seconds)).strftime("%H:%M")
                if gap_start != gap_end or not blocks:
                    blocks.append(
                        {
                            "start": gap_start,
                            "end": gap_end,
                            "process": "System",
                            "title": "System Sleep / Offline Gap",
                            "duration_seconds": int(gap_seconds-duration_seconds),
                            "id": uuid.uuid4().hex,
                            "start_utc": (now_utc - timedelta(seconds=gap_seconds)).isoformat(),
                            "end_utc": (now_utc-timedelta(seconds=duration_seconds)).isoformat(),
                            "state": "offline",
                        }
                    )

            self.current_data["last_updated"] = now_local.isoformat()
            self.current_data["last_updated_utc"] = now_utc.isoformat()
            if process_name != "System":
                self.current_data["total_tracked_seconds"] += duration_seconds

            if is_afk:
                self.current_data["afk_seconds"] += duration_seconds
                p_name = process_name or "AFK"
                w_title = window_title or "Away From Keyboard / Idle"
            else:
                p_name = process_name or "Unknown"
                w_title = window_title or "Untitled Window"

            # Update per-app tally
            activities = self.current_data.setdefault("activities", {})
            if p_name != "System":
                app_dict = activities.setdefault(p_name, {})
                app_dict[w_title] = app_dict.get(w_title, 0) + duration_seconds

            # Update timeline blocks
            blocks = self.current_data.setdefault("timeline_blocks", [])
            time_str = now_local.strftime("%H:%M")

            if (
                not is_gap
                and not self._force_new_block
                and blocks
                and blocks[-1]["process"] == p_name
                and blocks[-1]["title"] == w_title
            ):
                blocks[-1]["end"] = time_str
                blocks[-1]["duration_seconds"] += duration_seconds
                blocks[-1]["end_utc"] = now_utc.isoformat()
                if not blocks[-1].get('start_utc'):
                    blocks[-1]['start_utc']=(now_utc-timedelta(seconds=blocks[-1]['duration_seconds'])).isoformat()
                    blocks[-1]['approximate']=True
                blocks[-1]['end_is_precise']=True
            else:
                blocks.append(
                    {
                        "start": time_str,
                        "end": time_str,
                        "process": p_name,
                        "title": w_title,
                        "duration_seconds": duration_seconds,
                        "id": uuid.uuid4().hex,
                        "start_utc": (now_utc - timedelta(seconds=duration_seconds)).isoformat(),
                        "end_utc": now_utc.isoformat(),
                        "state": "offline" if p_name == "System" else ("afk" if is_afk else "active"),
                    }
                )

            self._dirty = True
            self._mutation_seq += 1
            self._force_new_block = False
            now_mono = time.monotonic()
            should_flush = force_flush or (now_mono - self._last_flush_time >= self.AUTO_FLUSH_INTERVAL_SECONDS)
            should_mirror = force_flush or (now_mono - self._last_mirror_time >= self.AUTO_MIRROR_INTERVAL_SECONDS)

        if should_flush:
            self.flush(mirror=should_mirror)

    def record_excluded(self, duration_seconds: int, force_flush: bool = False) -> None:
        """Persist anonymous continuity without retaining excluded app/title data.

        The interval breaks app merging and prevents exclusions being called sleep.
        It never contributes to tracked, active, or application totals.
        """
        with self._lock:
            self._rollover_if_needed()
            now = datetime.now(timezone.utc)
            blocks = self.current_data.setdefault("timeline_blocks", [])
            if blocks and blocks[-1].get("state") == "excluded" and not self._force_new_block:
                blocks[-1]["end_utc"] = now.isoformat()
                blocks[-1]["end"] = datetime.now().strftime("%H:%M")
                blocks[-1]["duration_seconds"] += duration_seconds
            else:
                blocks.append({
                    "id": uuid.uuid4().hex, "process": "Excluded", "title": "Excluded activity",
                    "start": datetime.now().strftime("%H:%M"), "end": datetime.now().strftime("%H:%M"),
                    "start_utc": (now - timedelta(seconds=duration_seconds)).isoformat(),
                    "end_utc": now.isoformat(), "duration_seconds": duration_seconds, "state": "excluded",
                })
            self.current_data["last_updated"] = datetime.now().isoformat()
            self.current_data["last_updated_utc"] = now.isoformat()
            self._dirty = True
            self._mutation_seq += 1
            self._force_new_block = False
            now_mono = time.monotonic()
            should_flush = force_flush or (now_mono - self._last_flush_time >= self.AUTO_FLUSH_INTERVAL_SECONDS)
            should_mirror = force_flush or (now_mono - self._last_mirror_time >= self.AUTO_MIRROR_INTERVAL_SECONDS)

        if should_flush:
            self.flush(mirror=should_mirror)

    def record_power_event(self, kind: str) -> None:
        if kind not in ('suspend','resume','shutdown','logoff'):
            raise ValueError('Unsupported power event')
        with self._lock:
            self._rollover_if_needed()
            event={'kind':kind,'timestamp_utc':datetime.now(timezone.utc).isoformat()}
            self.current_data.setdefault('power_events',[]).append(event)
            self._force_new_block=True
            self._dirty=True
            self._mutation_seq += 1
        # Capture/recovery JSON is flushed before the optional SQLite mirror.
        self.flush(mirror=False)
        # A small global boundary record survives the logical-day rollover.
        try:
            self.history.record_power_event(event)
            if kind in ('shutdown', 'logoff', 'suspend'):
                with self._lock:
                    self._dirty = True
                self.close()
        except Exception:
            pass  # JSON already contains the recovery record.

    def retroactive_reassign_last_window_to_afk(self, seconds: int) -> int:
        """Retroactively deduct seconds from the last active window and assign them to AFK.

        Eliminates the 'ghost work' bug where the initial idle threshold (e.g. 3m)
        is erroneously credited to the open application before AFK is confirmed.
        """
        with self._lock:
            if seconds <= 0:
                return 0
            if self._force_new_block:
                return 0

            blocks = self.current_data.get("timeline_blocks", [])
            if not blocks:
                return 0

            # Find the last non-AFK, non-system block to deduct from
            last_work_block = None
            for b in reversed(blocks):
                if b.get("process") in ("System", "Excluded"):
                    break
                if b.get("process") not in ("AFK", "System", "Excluded"):
                    last_work_block = b
                    break

            if not last_work_block:
                return 0

            proc = last_work_block.get("process", "Unknown")
            title = last_work_block.get("title", "")
            available_dur = last_work_block.get("duration_seconds", 0)
            to_reassign = min(seconds, available_dur)

            if to_reassign <= 0:
                return 0

            # 1. Deduct from application tally
            activities = self.current_data.setdefault("activities", {})
            if proc in activities and title in activities[proc]:
                activities[proc][title] = max(0, activities[proc][title] - to_reassign)
                if activities[proc][title] == 0:
                    del activities[proc][title]
                if not activities[proc]:
                    del activities[proc]

            # 2. Adjust work block duration
            original_end = last_work_block.get("end_utc")
            if original_end:
                afk_end = datetime.fromisoformat(original_end)
                afk_start = afk_end - timedelta(seconds=to_reassign)
                last_work_block["end_utc"] = afk_start.isoformat()
                last_work_block["end"] = afk_start.astimezone().strftime("%H:%M")
            last_work_block["duration_seconds"] -= to_reassign
            if last_work_block["duration_seconds"] <= 0:
                blocks.remove(last_work_block)

            # 3. Add to AFK tally
            self.current_data["afk_seconds"] += to_reassign
            afk_dict = activities.setdefault("AFK", {})
            afk_title = "Away From Keyboard / Idle"
            afk_dict[afk_title] = afk_dict.get(afk_title, 0) + to_reassign

            # 4. Append or extend AFK timeline block
            now_local = datetime.now()
            now_utc = datetime.now(timezone.utc)
            time_str = now_local.strftime("%H:%M")
            if blocks and blocks[-1]["process"] == "AFK":
                blocks[-1]["duration_seconds"] += to_reassign
                blocks[-1]["end"] = time_str
                blocks[-1]["end_utc"] = now_utc.isoformat()
            else:
                blocks.append(
                    {
                        "start": time_str,
                        "end": time_str,
                        "process": "AFK",
                        "title": afk_title,
                        "duration_seconds": to_reassign,
                        "id": uuid.uuid4().hex,
                        "state": "afk",
                        **({"start_utc": afk_start.isoformat(), "end_utc": afk_end.isoformat(),
                            "start": afk_start.astimezone().strftime("%H:%M"), "end": afk_end.astimezone().strftime("%H:%M")} if original_end else {}),
                    }
                )

            self.current_data["last_updated"] = now_local.isoformat()
            self.current_data["last_updated_utc"] = now_utc.isoformat()
            self._dirty = True
            self._mutation_seq += 1

        self.flush()
        return to_reassign

    def flush(self, *, mirror=True) -> None:
        """Atomically persist current data to temp_today.json using temp file + os.replace."""
        with self._lock:
            if not self._dirty and self.temp_file.exists():
                return
            self.history.identified(self.current_data, copy_data=False)
            seq = self._mutation_seq
            date_str = self.current_data["date"]
            order_tuple = snapshot_order(self.current_data)
            payload = json.dumps(self.current_data, ensure_ascii=False, separators=(",", ":"))
            interval_rows = (
                [
                    (b["id"], b.get("start_utc"), b.get("end_utc"), b.get("process"), b.get("duration_seconds", 0))
                    for b in self.current_data.get("timeline_blocks", [])
                ]
                if mirror
                else None
            )

        with self._io_lock:
            temp_swap = self.temp_file.with_name(f"{self.temp_file.name}.tmp")
            try:
                with open(temp_swap, "w", encoding="utf-8") as f:
                    f.write(payload)
                    f.flush()
                    os.fsync(f.fileno())

                # Atomic swap on Windows
                os.replace(temp_swap, self.temp_file)
                if mirror:
                    self.history.save_serialized_day(date_str, payload, order_tuple, interval_rows)
                with self._lock:
                    now_mono = time.monotonic()
                    self._last_flush_time = now_mono
                    if mirror:
                        self._last_mirror_time = now_mono
                    if self._mutation_seq == seq:
                        self._dirty = False
            except Exception as e:
                print(f"[Storage] Error during atomic flush to {self.temp_file}: {e}")
                if temp_swap.exists():
                    try:
                        temp_swap.unlink()
                    except Exception:
                        pass

    def close(self) -> None:
        """Flush pending state, run WAL checkpoint(TRUNCATE), and close DB connection."""
        self.flush(mirror=True)
        try:
            self.history.close()
        except Exception:
            pass

    def archive_day(self, data: Optional[Dict[str, Any]] = None, *, checkpoint_only=False) -> Path:
        """Archive audited data.

        If archiving an ongoing day (today), records the archive checkpoint and sets
        audited=True, but DOES NOT wipe today's metrics so evening activity continues.
        If archiving a concluded day (past date or midnight rollover), archives and resets.
        """
        with self._lock:
            target_data = copy.deepcopy(data if data is not None else self.current_data)
            day_date = target_data.get("date", self._get_today_str())
            today_str = self._get_today_str()
            archive_path = self.archive_folder / f"activity_{day_date}.json"

            target_data["audited"] = True
            target_data['audited_tracked_seconds'] = target_data.get('total_tracked_seconds', 0)
            archive_path = self._write_archive(target_data)

            if checkpoint_only:
                return archive_path
            need_flush = False
            # Only update self.current_data if the archived day is the active day in memory
            if self.current_data.get("date") == day_date:
                if day_date != today_str:
                    # Concluded day that was active in memory: reset local tracking state for today
                    self.current_data = self._default_schema()
                    self._dirty = True
                    self._mutation_seq += 1
                    need_flush = True
                else:
                    # In-progress day checkpoint (e.g. 21:00 auto-audit):
                    # Mark audited=True so we know an audit occurred, but PRESERVE tracking!
                    self.current_data["audited"] = True
                    self.current_data['audited_tracked_seconds'] = target_data['audited_tracked_seconds']
                    self._dirty = True
                    self._mutation_seq += 1
                    need_flush = True

        if need_flush:
            self.flush()

        return archive_path

    def get_current_data(self) -> Dict[str, Any]:
        """Return a thread-safe deep copy of the current tracked metrics."""
        with self._lock:
            return self.history.apply(self.current_data)

    def get_yesterday_data(self) -> Optional[Dict[str, Any]]:
        """Retrieve yesterday's archived data dictionary if it exists."""
        with self._lock:
            cutoff = getattr(self.config, "day_boundary_cutoff_hour", 4)
            current_logical_dt = datetime.now() - timedelta(hours=cutoff)
            yesterday_str = (current_logical_dt.date() - timedelta(days=1)).isoformat()
            archive_path = self.archive_folder / f"activity_{yesterday_str}.json"
            if not archive_path.exists():
                cal_yesterday_str = (date.today() - timedelta(days=1)).isoformat()
                cal_archive_path = self.archive_folder / f"activity_{cal_yesterday_str}.json"
                if cal_archive_path.exists():
                    archive_path = cal_archive_path
            if archive_path.exists():
                try:
                    with open(archive_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        if isinstance(data, dict):
                            return data
                except Exception as e:
                    print(f"[Storage] Warning loading yesterday's archive: {e}")
            return None

    def get_data_for_date(self, date_str: str) -> Optional[Dict[str, Any]]:
        """Safely retrieve data for today or any archived historical date."""
        with self._lock:
            today_str = self._get_today_str()
            if date_str in (today_str, "today"):
                return copy.deepcopy(self.current_data)

            archive_path = self.archive_folder / f"activity_{date_str}.json"
            if archive_path.exists():
                try:
                    with open(archive_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        if isinstance(data, dict):
                            return data
                except Exception as e:
                    print(f"[Storage] Warning loading archive for {date_str}: {e}")
                    return None
            return None
