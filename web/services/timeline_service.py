"""Timeline and Activity Service with Lock Contention Resilience.

Provides structured, cached data access for real-time status dashboards,
chronological timeline streams, historical archives, and audit reports.
Handles Windows atomic os.replace file contention safely with in-memory fallbacks.
"""

from datetime import datetime, date, timedelta
import functools
import json
from pathlib import Path
import re
import threading
from typing import Any, Dict, List, Optional

from core.config import AppConfig, load_config
from core.distillation import (
    compute_fragmentation_metrics,
    format_duration,
    format_time_12h,
    is_game_activity,
    parse_time_to_minutes,
)
from core.sensory_engine import _scrub_file_paths
from core.storage import ActivityStorage, get_logical_date
from core.sessions import compute_sessions, normalize_intervals
from core.classification import categorize_activity as _categorize_activity
from core.queries import scope_data
from core.snapshots import snapshot_order
from web.schemas.timeline import (
    ActiveWindowSchema,
    AuditResponseSchema,
    CategoryAllocationItem,
    CognitiveFlowSchema,
    SessionPhaseSchema,
    StatusResponseSchema,
    TimelineBlockSchema,
    TimelineResponseSchema,
    TopAppItem,
)


_RE_TITLE_PREFIX = re.compile(r"^\s*[\(\[]\d+[\)\]]\s*")
_TITLE_SUFFIXES = (
    " - Google Chrome",
    " - Chromium",
    " - Brave",
    " — Mozilla Firefox",
    " - Mozilla Firefox",
    " - Microsoft Edge",
    " — Visual Studio Code",
    " - Visual Studio Code",
    " - Antigravity IDE",
    " — Antigravity IDE",
    " - Notepad",
)


@functools.lru_cache(maxsize=2048)
def _clean_title(title: str, proc_name: str) -> str:
    """Scrub badges, browser suffixes, and file paths from window titles."""
    if not title:
        return "Untitled"

    cleaned = _scrub_file_paths(title.strip())
    cleaned = _RE_TITLE_PREFIX.sub("", cleaned)

    for s in _TITLE_SUFFIXES:
        if cleaned.endswith(s):
            cleaned = cleaned[: -len(s)].strip()
            break

    if " - YouTube" in cleaned:
        cleaned = cleaned.replace(" - YouTube", " | YouTube")

    return cleaned or title


def _get_badge(proc: str, title: str) -> str:
    if proc == "AFK":
        return "☕"
    cat = _categorize_activity(proc, title)
    if cat == "Offline / Rest" or proc == "System" or "sleep" in title.lower():
        return "⏸️"
    if cat == "Code & Engineering":
        return "💻"
    if cat == "Gaming":
        return "🎮"
    if cat == "Media & Streaming":
        return "📺"
    if cat == "Utilities & Downloads":
        return "⚙️"
    if "Protected" in title:
        return "🔒"
    return "🌐"


def _get_phase_info(time_str: str) -> str:
    m = parse_time_to_minutes(time_str)
    if m < 360:
        return "🌙 Night & Pre-Dawn Hours (12:00 AM - 06:00 AM)"
    elif m < 720:
        return "🌅 Morning Session (06:00 AM - 12:00 PM)"
    elif m < 1020:
        return "☀️ Midday & Afternoon Focus (12:00 PM - 05:00 PM)"
    elif m < 1260:
        return "🌆 Evening Wind-Down (05:00 PM - 09:00 PM)"
    else:
        return "🌙 Late-Night Sprint (09:00 PM - 12:00 AM)"


class TimelineService:
    """Service providing safe, cached access to daily tracked activity and reports."""

    def __init__(self, config: Optional[AppConfig] = None, storage: Optional[ActivityStorage] = None):
        self.config = config or load_config()
        self.storage = storage or ActivityStorage(self.config.storage)
        self.temp_file = self.config.storage.temp_file_path
        self.archive_folder = self.config.storage.archive_folder
        self.reports_folder = self.config.storage.reports_folder
        self.history = self.storage.history
        self.audit_previews = {}
        self._session_day_cache = {}
        self._all_sessions_cache = None
        self._session_lock = threading.RLock()
        existing_dates = set(self.history.dates())
        for archive in self.archive_folder.glob("activity_*.json"):
            if archive.name.endswith("_raw.json"):
                continue
            d_hint = archive.stem.removeprefix("activity_")
            if d_hint in existing_dates:
                continue
            try:
                with archive.open(encoding="utf-8") as handle:
                    snapshot = json.load(handle)
                if isinstance(snapshot, dict) and snapshot.get("date"):
                    self.history.save_day(snapshot)
            except (OSError, ValueError):
                pass

        self._cached_today_data: Optional[Dict[str, Any]] = None
        self._cached_mutation_seq: int = -1
        self._last_mtime: int = 0

    def read_temp_today_resilient(self) -> Dict[str, Any]:
        return self.history.apply(self._read_temp_today_resilient())

    def _read_temp_today_resilient(self) -> Dict[str, Any]:
        """Read data/temp_today.json with Windows file locking resilience.
        
        If an atomic os.replace is in progress, catches PermissionError/JSONDecodeError
        and safely returns the last in-memory snapshot without crashing or stalling.
        """
        import copy
        if getattr(self.storage, "_dirty", False):
            with self.storage._lock:
                seq = getattr(self.storage, "_mutation_seq", 0)
                if self._cached_today_data is not None and seq == self._cached_mutation_seq:
                    return self._cached_today_data
                live_snap = copy.deepcopy(self.storage.current_data)
                self._cached_today_data = live_snap
                self._cached_mutation_seq = seq
            return live_snap

        if not self.temp_file.exists():
            if self._cached_today_data:
                return self._cached_today_data
            return self.storage.get_current_data()

        try:
            stat_res = self.temp_file.stat()
            mtime = stat_res.st_mtime_ns
            if mtime == self._last_mtime and self._cached_today_data is not None:
                with self.storage._lock:
                    if snapshot_order(self.storage.current_data) > snapshot_order(self._cached_today_data):
                        self._cached_today_data = copy.deepcopy(self.storage.current_data)
                return self._cached_today_data

            with open(self.temp_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            if isinstance(data, dict):
                with self.storage._lock:
                    if snapshot_order(self.storage.current_data) > snapshot_order(data):
                        data = copy.deepcopy(self.storage.current_data)
                self._cached_today_data = data
                self._last_mtime = mtime
                return data
        except (PermissionError, FileNotFoundError, json.JSONDecodeError):
            # Temporary Windows file lock contention during atomic os.replace:
            # Safely return the last verified in-memory snapshot
            if self._cached_today_data is not None:
                return self._cached_today_data

        return self.storage.get_current_data()

    def get_data_for_date(self, target_date: str) -> Optional[Dict[str, Any]]:
        """Retrieve activity data for a specific date (today or historical archive)."""
        cutoff = getattr(self.config.schedule, "day_boundary_cutoff_hour", 4)
        current_today = get_logical_date(cutoff_hour=cutoff)

        if target_date in (current_today, "today"):
            return self.read_temp_today_resilient()

        # An audit archive can lag behind capture. Compare it with the guarded
        # SQLite mirror instead of replacing the newer history on web startup.
        candidates = []
        archive_path = self.archive_folder / f"activity_{target_date}.json"
        if archive_path.exists():
            try:
                with open(archive_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        candidates.append(data)
            except Exception:
                pass

        # Check raw backup if main archive missing
        raw_path = self.archive_folder / f"activity_{target_date}_raw.json"
        if raw_path.exists():
            try:
                with open(raw_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        candidates.append(data)
            except Exception:
                pass

        snapshot = self.history.read_day(target_date)
        if snapshot:
            candidates.append(snapshot)
        return self.history.apply(max(candidates, key=snapshot_order), copy_data=False) if candidates else None

    def get_status_payload(
        self,
        active_window_info: Optional[Dict[str, Any]] = None,
        is_paused: bool = False,
        target_date: Optional[str] = None,
        scope: Optional[Dict[str, Any]] = None,
    ) -> StatusResponseSchema:
        """Construct the high-level StatusResponseSchema from current active data or historical archive."""
        cutoff = getattr(self.config.schedule, "day_boundary_cutoff_hour", 4)
        current_today = get_logical_date(cutoff_hour=cutoff)

        if not target_date or target_date in (current_today, "today"):
            data = self.read_temp_today_resilient()
        else:
            data = self.get_data_for_date(target_date)
            active_window_info = None  # Historical days have no live active window

        if not data:
            data = {
                "date": target_date or current_today,
                "total_tracked_seconds": 0,
                "afk_seconds": 0,
                "activities": {},
                "timeline_blocks": [],
            }

        full_data = data
        data = scope_data(data, cutoff_hour=cutoff, **(scope or {}))
        total_sec = data.get("total_tracked_seconds", 0)
        afk_sec = data.get("afk_seconds", 0)
        work_sec = max(0, total_sec - afk_sec)
        work_pct = int(round((work_sec / total_sec) * 100)) if total_sec > 0 else 0
        afk_pct = int(round((afk_sec / total_sec) * 100)) if total_sec > 0 else 0

        activities = data.get("activities", {})
        timeline_blocks = data.get("timeline_blocks", [])

        # 1. Category Breakdown & Gaming Detection
        cat_totals: Dict[str, int] = {}
        gaming_sec = 0

        for app, titles in activities.items():
            if app.lower() in ("afk", "system"):
                continue
            for t, dur in titles.items():
                cat = _categorize_activity(app, t)
                cat_totals[cat] = cat_totals.get(cat, 0) + dur
                if cat == "Gaming" or is_game_activity(app, t):
                    gaming_sec += dur

        # Per-interval corrections/rules override title heuristics. Aggregated
        # title counters remain useful for top apps but cannot encode intent.
        if timeline_blocks and any("category" in b for b in timeline_blocks):
            cat_totals, gaming_sec = {}, 0
            for block in timeline_blocks:
                if block.get("process", "").lower() in ("afk", "system", "excluded"):
                    continue
                cat = block.get("category") or _categorize_activity(block.get("process", ""),block.get("title", ""))
                duration = block.get("duration_seconds", 0)
                cat_totals[cat] = cat_totals.get(cat, 0) + duration
                gaming_sec += duration if cat == "Gaming" else 0

        if afk_sec > 0:
            cat_totals["Offline / Rest"] = cat_totals.get("Offline / Rest", 0) + afk_sec

        category_items: List[CategoryAllocationItem] = []
        if total_sec > 0:
            sorted_cats = sorted(cat_totals.items(), key=lambda x: x[1], reverse=True)
            for cat, dur in sorted_cats:
                pct = round((dur / total_sec) * 100.0, 1)
                category_items.append(
                    CategoryAllocationItem(
                        category=cat,
                        duration_seconds=dur,
                        formatted=format_duration(dur),
                        percentage=pct,
                    )
                )

        # 2. Top Applications
        top_apps: List[TopAppItem] = []
        if activities:
            app_totals = {app: sum(titles.values()) for app, titles in activities.items() if app != "AFK"}
            sorted_apps = sorted(app_totals.items(), key=lambda x: x[1], reverse=True)

            for app, app_total in sorted_apps[:12]:
                if app_total < 15:
                    continue
                titles = activities[app]
                clean_groups: Dict[str, int] = {}
                transient_sec = 0
                is_browser_app = app.lower().removesuffix(".exe") in ("chrome", "msedge", "brave", "firefox", "opera")
                for raw_t, dur in titles.items():
                    ct = _clean_title(raw_t, app)
                    if is_browser_app and ct.lower() in ("untitled", "new tab", "about:blank") and dur <= 15:
                        transient_sec += dur
                    else:
                        clean_groups[ct] = clean_groups.get(ct, 0) + dur
                if transient_sec > 0:
                    if clean_groups:
                        top_t = max(clean_groups, key=lambda k: clean_groups[k])
                        clean_groups[top_t] += transient_sec
                    else:
                        clean_groups["New Tab"] = transient_sec

                sorted_titles = sorted(clean_groups.items(), key=lambda x: x[1], reverse=True)
                primary_items = [{"title": item[0], "duration_seconds": item[1], "formatted": format_duration(item[1])} for item in sorted_titles if item[1] >= 60]
                minor_items = [item for item in sorted_titles if item[1] < 60]

                if not primary_items and sorted_titles:
                    primary_items = [{"title": item[0], "duration_seconds": item[1], "formatted": format_duration(item[1])} for item in sorted_titles[:3]]
                    minor_items = sorted_titles[3:]

                if len(primary_items) > 6:
                    minor_items = [{"title": item["title"], "duration": item["duration_seconds"]} for item in primary_items[6:]] + minor_items
                    primary_items = primary_items[:6]

                minor_sec = sum(item[1] if isinstance(item, tuple) else item.get("duration", 0) for item in minor_items)
                app_disp = app[:-4] if app.lower().endswith(".exe") else app

                top_apps.append(
                    TopAppItem(
                        name=app_disp,
                        duration_seconds=app_total,
                        formatted=format_duration(app_total),
                        primary_titles=primary_items,
                        minor_count=len(minor_items),
                        minor_duration_seconds=minor_sec,
                        minor_duration_formatted=format_duration(minor_sec),
                    )
                )

        # 3. Cognitive Stability / Fragmentation
        frag_data = compute_fragmentation_metrics(timeline_blocks, work_sec) if (work_sec >= 30 and timeline_blocks) else {
            "level": "Insufficient data",
            "badge": "Insufficient data",
            "switches_per_10m": 0.0,
            "total_switches": 0,
            "app_switches": 0,
            "tab_switches": 0,
            "vibe_switches": 0,
            "flow_state_pct": 0.0,
            "balanced_pct": 0.0,
            "thrashing_pct": 0.0,
            "longest_flow_session": {"formatted": "0m", "process": "None", "title": "None", "duration_seconds": 0},
            "longest_dev_session": {"formatted": "0m", "start": "", "end": "", "duration_seconds": 0},
            "description": "Not enough recorded activity to assess switching.",
        }

        l_sess = frag_data.get("longest_flow_session", {})
        l_dur = l_sess.get("formatted", "0m")
        l_proc = l_sess.get("process", "None")
        l_title = _clean_title(l_sess.get("title", ""), l_proc)
        if len(l_title) > 42:
            l_title = l_title[:39] + "..."
        l_detail = f"{l_dur} in {l_proc}" + (f" ({l_title})" if l_title and l_title != "None" else "")
        if not l_sess.get("duration_seconds"):
            l_detail = "No focus recorded"
        work_runs = []
        run = None
        for block in timeline_blocks:
            if block.get("is_work", _categorize_activity(block.get("process", ""), block.get("title", "")) == "Code & Engineering"):
                contiguous = bool(run and run.get("end") == block.get("start"))
                if run and run.get('end_utc') and block.get('start_utc'):
                    contiguous = abs((datetime.fromisoformat(block['start_utc'])-datetime.fromisoformat(run['end_utc'])).total_seconds()) <= self.config.tracker.tick_interval_seconds
                if contiguous and run["process"] == block.get("process") and run["title"] == block.get("title"):
                    run["duration_seconds"] += block.get("duration_seconds", 0)
                    run['end'] = block.get('end')
                    run['end_utc'] = block.get('end_utc')
                else:
                    run = dict(block)
                    work_runs.append(run)
            else:
                run = None
        longest_work = max(work_runs, key=lambda b: b.get("duration_seconds", 0), default=None)
        work_detail = (f"{format_duration(longest_work['duration_seconds'])} in {longest_work['process']}" if longest_work else "No work focus recorded")

        d_sess = frag_data.get("longest_dev_session", {})
        dev_fmt = d_sess.get("formatted") if d_sess.get("duration_seconds", 0) >= 300 else None
        dev_start = format_time_12h(d_sess.get("start", ""))
        dev_end = format_time_12h(d_sess.get("end", ""))
        dev_span = f"[{dev_start} - {dev_end}]" if (dev_fmt and dev_start) else None

        cog_flow = CognitiveFlowSchema(
            level=frag_data.get("level", "Deep Flow State 🌊"),
            badge=frag_data.get("badge", "🌊 Deep Flow"),
            switches_per_10m=frag_data.get("switches_per_10m", 0.0),
            total_switches=frag_data.get("total_switches", 0),
            app_switches=frag_data.get("app_switches", 0),
            tab_switches=frag_data.get("tab_switches", 0),
            vibe_switches=frag_data.get("vibe_switches", 0),
            flow_state_pct=frag_data.get("flow_state_pct", 100.0),
            balanced_pct=frag_data.get("balanced_pct", 0.0),
            thrashing_pct=frag_data.get("thrashing_pct", 0.0),
            longest_flow_formatted=l_dur,
            longest_flow_detail=l_detail,
            unified_dev_formatted=dev_fmt,
            unified_dev_span=dev_span,
            description=frag_data.get("description", ""),
            longest_work_detail=work_detail,
            editor_seconds=cat_totals.get("Code & Engineering", 0),
            dev_arc_seconds=d_sess.get("duration_seconds", 0),
        )

        active_win = None
        if active_window_info:
            active_win = ActiveWindowSchema(
                process=active_window_info.get("process", "System"),
                title=_clean_title(active_window_info.get("title", ""), active_window_info.get("process", "")),
                is_afk=active_window_info.get("is_afk", False),
                timestamp=datetime.now().strftime("%I:%M:%S %p"),
            )

        return StatusResponseSchema(
            date=data.get("date", date.today().isoformat()),
            total_seconds=total_sec,
            total_formatted=format_duration(total_sec),
            active_work_seconds=work_sec,
            active_work_formatted=format_duration(work_sec),
            work_percentage=work_pct,
            afk_seconds=afk_sec,
            afk_formatted=format_duration(afk_sec),
            afk_percentage=afk_pct,
            gaming_seconds=gaming_sec,
            gaming_formatted=format_duration(gaming_sec),
            categories=category_items,
            top_apps=top_apps,
            cognitive_flow=cog_flow,
            is_tracking_paused=is_paused,
            active_window=active_win,
            last_updated=data.get("last_updated"),
            sessions=(session_payload := self.get_computer_sessions(data.get('date',current_today),live_data=full_data if full_data.get('date') == current_today else None))['sessions'],
            current_session=session_payload['current_session'],
            settings={"tick_seconds": self.config.tracker.tick_interval_seconds,
                      "idle_seconds": self.config.tracker.idle_threshold_seconds,
                      "audio_idle_seconds": self.config.tracker.audio_idle_threshold_seconds,
                      "meeting_idle_seconds": self.config.tracker.meeting_idle_threshold_seconds,
                      "cutoff_hour": cutoff, "session_gap_minutes": self.config.tracker.session_gap_minutes,
                      "cloud_sync": self.config.supabase.enabled, "provider": "Gemini",
                      "ai_model":self.config.ai.model,"audit_schedule":self.config.schedule.auto_report_time,
                      "delivery_mode":self.config.delivery.output_mode,"toast_enabled":self.config.delivery.enable_desktop_toast,
                      "lan_enabled": self.config.web.host not in ("127.0.0.1", "localhost", "::1")},
            goals=self.history.goal_progress(full_data),
            actual_work_seconds=sum(b.get("duration_seconds",0) for b in timeline_blocks if b.get("is_work")),
        )

    def invalidate_sessions(self):
        with self._session_lock:
            self._session_day_cache.clear()
            self._all_sessions_cache = None

    @staticmethod
    def _compact_session_blocks(intervals, logical_date):
        return [
            {
                'id': b['id'],
                'start_utc': b['start_dt'].isoformat(),
                'end_utc': b['end_dt'].isoformat(),
                'duration_seconds': b['duration_seconds'],
                'process': b.get('process', 'Unknown'),
                'state': b['state'],
                'is_game': bool(b.get('is_game', False)),
                'approximate': b['approximate'],
                'end_is_precise': b['end_is_precise'],
                'logical_date': logical_date,
            }
            for b in intervals
        ]

    def _extract_session_day(self, logical_date, raw, cutoff):
        sig = (len(raw), hash(raw))
        cached = self._session_day_cache.get(logical_date)
        if cached and cached[0] == sig:
            return cached[1], cached[2]
        snapshot = self.history.apply(json.loads(raw), copy_data=False)
        intervals = normalize_intervals(snapshot.get('timeline_blocks', []), logical_date, cutoff)
        converted = self._compact_session_blocks(intervals, logical_date)
        events = snapshot.get('power_events', [])
        if len(self._session_day_cache) >= 6 and logical_date not in self._session_day_cache:
            oldest_key = next(iter(self._session_day_cache))
            self._session_day_cache.pop(oldest_key, None)
        self._session_day_cache[logical_date] = (sig, converted, events)
        return converted, events

    def get_computer_sessions(self, target_date='today', *, all_dates=False, live_data=None):
        """Keep one session across logical-day files and expose full saved history."""
        import copy
        cutoff=self.config.schedule.day_boundary_cutoff_hour
        today=get_logical_date(cutoff_hour=cutoff)
        selected=today if target_date in (None,'today') else target_date
        day_start=datetime.fromisoformat(selected).replace(hour=cutoff).astimezone()
        day_end=(datetime.fromisoformat(selected).replace(hour=cutoff)+timedelta(days=1)).astimezone()
        now=datetime.now().astimezone()
        live_data=live_data if live_data is not None else self.read_temp_today_resilient()
        live_date=live_data.get('date',today)
        live_intervals=normalize_intervals(live_data.get('timeline_blocks',[]),live_date,cutoff)
        live_converted=self._compact_session_blocks(live_intervals,live_date)
        live_events=live_data.get('power_events',[])
        global_events=self.history.power_events()

        with self._session_lock:
            if not all_dates:
                needed_dates=set()
                for anchor_str in (selected,today,live_date):
                    if not anchor_str:
                        continue
                    try:
                        anchor_dt=date.fromisoformat(anchor_str)
                        needed_dates.update((
                            (anchor_dt-timedelta(days=1)).isoformat(),
                            anchor_str,
                            (anchor_dt+timedelta(days=1)).isoformat(),
                        ))
                    except ValueError:
                        needed_dates.add(anchor_str)
                snapshots=dict(self.history.day_snapshots(dates=sorted(needed_dates)))
                if selected not in snapshots and selected != live_date:
                    archived=self.get_data_for_date(selected)
                    if archived:
                        snapshots[selected]=json.dumps(archived)
                payloads=[]
                for logical_date in sorted(snapshots):
                    if logical_date == live_date:
                        continue
                    try:
                        converted,ev=self._extract_session_day(logical_date,snapshots[logical_date],cutoff)
                    except (ValueError,TypeError):
                        continue
                    payloads.append((converted,ev))
                payloads.append((live_converted,live_events))
                blocks=[b for iv,ev in payloads for b in iv]
                events=[event for iv,ev in payloads for event in ev]+global_events
                sessions=compute_sessions(blocks,self.config.tracker.session_gap_minutes,
                    logical_date=today,cutoff_hour=cutoff,as_of=now,is_live=True,power_events=events)
            else:
                state_key=(
                    self.history.state_token() if hasattr(self.history,'state_token') else None,
                    cutoff,
                    self.config.tracker.session_gap_minutes,
                    live_date,
                    selected,
                )
                if self._all_sessions_cache and state_key[0] is not None and self._all_sessions_cache[0] == state_key:
                    _,cached_finalized,carry_blocks,carry_events=self._all_sessions_cache
                    finalized_sessions=copy.deepcopy(cached_finalized)
                else:
                    all_hist_dates=sorted(d for d in self.history.dates() if d != live_date)
                    extra_archived={}
                    if selected not in all_hist_dates and selected != live_date:
                        archived=self.get_data_for_date(selected)
                        if archived:
                            extra_archived[selected]=json.dumps(archived)
                            all_hist_dates=sorted(set(all_hist_dates)|{selected})
                    finalized_sessions=[]
                    carry_blocks=[]
                    carry_events=[]
                    for i in range(0,len(all_hist_dates),4):
                        batch=all_hist_dates[i:i+4]
                        batch_snaps=dict(self.history.day_snapshots(dates=batch))
                        for k,v in extra_archived.items():
                            if k in batch and k not in batch_snaps:
                                batch_snaps[k]=v
                        for logical_date in batch:
                            raw=batch_snaps.get(logical_date)
                            if not raw or logical_date == live_date:
                                continue
                            try:
                                snap=self.history.apply(json.loads(raw),copy_data=False)
                                intervals=normalize_intervals(snap.get('timeline_blocks',[]),logical_date,cutoff)
                            except (ValueError,TypeError):
                                continue
                            if not intervals:
                                continue
                            day_blocks=self._compact_session_blocks(intervals,logical_date)
                            day_events=snap.get('power_events',[])
                            combined_blocks=carry_blocks+day_blocks
                            combined_events=carry_events+day_events
                            horizon_str=(datetime.fromisoformat(logical_date).replace(hour=cutoff).astimezone()-timedelta(days=2)).isoformat()
                            partial=compute_sessions(combined_blocks,self.config.tracker.session_gap_minutes,
                                logical_date=today,cutoff_hour=cutoff,as_of=now,is_live=True,power_events=combined_events+global_events)
                            if len(partial) > 1:
                                idx=0
                                while idx < len(partial)-1 and partial[idx]['end_utc'] < horizon_str:
                                    idx += 1
                                if idx > 0:
                                    finalized_sessions.extend(partial[:idx])
                                    keep_from=partial[idx]['start_utc']
                                    carry_blocks=[b for b in combined_blocks if b['end_utc'] >= keep_from]
                                    carry_events=[e for e in combined_events if e.get('timestamp_utc','') >= keep_from]
                                else:
                                    carry_blocks=combined_blocks
                                    carry_events=combined_events
                            else:
                                carry_blocks=combined_blocks
                                carry_events=combined_events
                    self._all_sessions_cache=(state_key,copy.deepcopy(finalized_sessions),carry_blocks,carry_events)
                tail=compute_sessions(carry_blocks+live_converted,self.config.tracker.session_gap_minutes,
                    logical_date=today,cutoff_hour=cutoff,as_of=now,is_live=True,
                    power_events=carry_events+live_events+global_events)
                sessions=finalized_sessions+tail
        selected_sessions=[]
        for session in sessions:
            left=max(datetime.fromisoformat(session['start_utc']),day_start)
            right=min(datetime.fromisoformat(session['end_utc']),day_end)
            session['day_span_seconds']=max(0,int((right-left).total_seconds()))
            if session['day_span_seconds'] > 0:
                selected_sessions.append(session)
        return {'date':selected,'cutoff_hour':cutoff,'sessions':sessions if all_dates else selected_sessions,
                'current_session':next((s for s in reversed(sessions) if s['is_open']),None),
                'snapshot_at':now.isoformat(),'all_dates':all_dates}

    def get_timeline_payload(self, target_date: Optional[str] = None, scope: Optional[Dict[str, Any]] = None) -> TimelineResponseSchema:
        """Construct the phase-partitioned TimelineResponseSchema."""
        cutoff = getattr(self.config.schedule, "day_boundary_cutoff_hour", 4)
        current_today = get_logical_date(cutoff_hour=cutoff)
        d_str = target_date or current_today

        data = self.get_data_for_date(d_str)
        if not data:
            return TimelineResponseSchema(date=d_str, phases=[], total_items=0)

        data = scope_data(data, cutoff_hour=cutoff, **(scope or {}))
        raw_blocks = data.get("timeline_blocks", [])

        # Process and merge contiguous blocks
        merged: List[Dict[str, Any]] = []
        cur = None
        power_ts: List[datetime] = []
        for pe in data.get("power_events", []):
            try:
                if pe.get("timestamp_utc"):
                    power_ts.append(datetime.fromisoformat(pe["timestamp_utc"]))
            except (ValueError, TypeError):
                pass

        def _is_contiguous(prev_blk: Dict[str, Any], next_start_t: str, next_start_utc: Optional[str]) -> bool:
            prev_end_utc = prev_blk.get("end_utc")
            if prev_end_utc and next_start_utc:
                try:
                    t1 = datetime.fromisoformat(prev_end_utc)
                    t2 = datetime.fromisoformat(next_start_utc)
                    gap = (t2 - t1).total_seconds()
                    if gap < -2 or gap > 15:
                        return False
                    if any(t1 <= pt <= t2 for pt in power_ts):
                        return False
                    return True
                except (ValueError, TypeError):
                    pass
            return prev_blk["end"] == next_start_t or abs(
                parse_time_to_minutes(next_start_t) - parse_time_to_minutes(prev_blk["end"])
            ) <= 1

        for b in raw_blocks:
            dur = b.get("duration_seconds", 0)
            proc = b.get("process", "Unknown")
            raw_title = b.get("title", "")
            clean_t = _clean_title(raw_title, proc)
            start_t = b.get("start", "")
            end_t = b.get("end", "")
            start_utc = b.get("start_utc")
            end_utc = b.get("end_utc")

            if dur <= 0:
                continue

            # Skip brief internal continuity markers (taskbar clicks / desktop transitions)
            if proc == "Excluded" and dur < 60:
                continue
            if proc == "System" and clean_t in ("Idle Desktop", "Desktop") and dur < 60:
                continue

            cat = b.get("category") or _categorize_activity(proc, clean_t)
            is_game = b.get("is_game", cat == "Gaming" or is_game_activity(proc, raw_title))
            is_gap = (cat == "Offline / Rest" and ("sleep" in clean_t.lower() or "gap" in clean_t.lower()))
            is_work = b.get("is_work", False)
            cls_source = b.get("classification_source", "built-in")
            is_browser = proc.lower().removesuffix(".exe") in ("chrome", "msedge", "brave", "firefox", "opera")

            # Fold transient browser tab-loading placeholders (e.g. "Untitled", "New Tab" <= 5s)
            # into the active browser block or the newly loaded tab block.
            if (
                cur
                and is_browser
                and cur["process"] == proc
                and cur["classification_source"] == "built-in"
                and cls_source == "built-in"
                and _is_contiguous(cur, start_t, start_utc)
            ):
                if clean_t.lower() in ("untitled", "new tab", "about:blank") and dur <= 5:
                    cur["end"] = end_t
                    if end_utc:
                        cur["end_utc"] = end_utc
                    cur["duration_seconds"] += dur
                    continue
                if cur["title"].lower() in ("untitled", "new tab", "about:blank") and cur["duration_seconds"] <= 5:
                    start_t = cur["start"]
                    start_utc = cur.get("start_utc") or start_utc
                    dur += cur["duration_seconds"]
                    cur = merged.pop() if merged else None

            if (
                cur
                and cur["process"] == proc
                and (cur["title"] == clean_t or proc == "AFK")
                and cur["category"] == cat
                and cur.get("is_work", False) == is_work
                and cur.get("classification_source", "built-in") == cls_source
                and _is_contiguous(cur, start_t, start_utc)
            ):
                cur["end"] = end_t
                if end_utc:
                    cur["end_utc"] = end_utc
                cur["duration_seconds"] += dur
            else:
                if cur:
                    merged.append(cur)
                cur = {
                    "id": b.get("id"), "start_utc": start_utc, "end_utc": end_utc,
                    "is_work": is_work, "classification_source": cls_source,
                    "start": start_t,
                    "end": end_t,
                    "process": proc,
                    "title": clean_t,
                    "duration_seconds": dur,
                    "category": cat,
                    "badge": _get_badge(proc, clean_t),
                    "is_game": is_game,
                    "is_gap": is_gap,
                }

        if cur:
            merged.append(cur)

        # Partition into session phases in strict chronological order
        phases_list: List[SessionPhaseSchema] = []
        current_phase_name: Optional[str] = None
        current_phase_items: List[TimelineBlockSchema] = []
        seen_phases = set()

        for item in merged:
            raw_phase = _get_phase_info(item["start"])
            # If we crossed midnight after late-night sprint, keep post-midnight blocks at the end
            if "Night & Pre-Dawn Hours" in raw_phase and any("Late-Night Sprint" in p for p in seen_phases):
                phase_name = "🌙 Post-Midnight & Pre-Dawn Sprint (12:00 AM - 06:00 AM)"
            else:
                phase_name = raw_phase

            seen_phases.add(phase_name)

            if phase_name != current_phase_name:
                if current_phase_items and current_phase_name:
                    phases_list.append(SessionPhaseSchema(phase_name=current_phase_name, items=current_phase_items))
                current_phase_name = phase_name
                current_phase_items = []

            block_schema = TimelineBlockSchema(
                id=item.get("id"), start_utc=item.get("start_utc"), end_utc=item.get("end_utc"),
                is_work=item.get("is_work",False), classification_source=item.get("classification_source","built-in"),
                start=item["start"],
                end=item["end"],
                process=item["process"][:-4] if item["process"].lower().endswith(".exe") else item["process"],
                title=item["title"],
                duration_seconds=item["duration_seconds"],
                formatted=format_duration(item["duration_seconds"]),
                category=item["category"],
                badge=item["badge"],
                is_game=item["is_game"],
                is_gap=item["is_gap"],
            )
            current_phase_items.append(block_schema)

        if current_phase_items and current_phase_name:
            phases_list.append(SessionPhaseSchema(phase_name=current_phase_name, items=current_phase_items))

        return TimelineResponseSchema(
            date=data.get("date", d_str),
            phases=phases_list,
            total_items=len(merged),
            cutoff_hour=cutoff,
            day_start_utc=datetime.fromisoformat(data["date"]).replace(hour=cutoff).astimezone().isoformat(),
            day_end_utc=(datetime.fromisoformat(data["date"]).replace(hour=cutoff)+timedelta(days=1)).astimezone().isoformat(),
        )

    def get_audit_report(self, target_date: Optional[str] = None) -> AuditResponseSchema:
        """Retrieve markdown audit report for a date."""
        cutoff = getattr(self.config.schedule, "day_boundary_cutoff_hour", 4)
        current_today = get_logical_date(cutoff_hour=cutoff)
        d_str = target_date or current_today

        report_file = self.reports_folder / f"report_{d_str}.md"
        if not report_file.exists():
            return AuditResponseSchema(date=d_str, focus_score="N/A", report_markdown="", exists=False)

        try:
            with open(report_file, "r", encoding="utf-8") as f:
                content = f.read()

            focus_score = "N/A"
            score_match = re.search(
                r"Focus(?:\s*&\s*Energy)?\s*Score:\s*[*_`]*([0-9]+(?:\.[0-9]+)?)[*_`]*\s*/\s*10",
                content,
                re.IGNORECASE,
            )
            if not score_match:
                score_match = re.search(r"Score:\s*[*_`]*([0-9]+(?:\.[0-9]+)?)[*_`]*\s*/\s*10", content, re.IGNORECASE)
            if score_match:
                focus_score = score_match.group(1)

            mtime = report_file.stat().st_mtime
            gen_at = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %I:%M %p")

            return AuditResponseSchema(
                date=d_str,
                focus_score=focus_score,
                report_markdown=content,
                exists=True,
                generated_at=gen_at,
            )
        except Exception:
            return AuditResponseSchema(date=d_str, focus_score="N/A", report_markdown="", exists=False)


# Singleton accessor
_global_service: Optional[TimelineService] = None


def init_timeline_service(config: Optional[AppConfig] = None, storage: Optional[ActivityStorage] = None) -> TimelineService:
    global _global_service
    _global_service = TimelineService(config=config, storage=storage)
    return _global_service


def get_timeline_service() -> TimelineService:
    global _global_service
    if _global_service is None:
        _global_service = TimelineService()
    return _global_service
