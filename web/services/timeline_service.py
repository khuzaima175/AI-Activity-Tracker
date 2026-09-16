"""Timeline and Activity Service with Lock Contention Resilience.

Provides structured, cached data access for real-time status dashboards,
chronological timeline streams, historical archives, and audit reports.
Handles Windows atomic os.replace file contention safely with in-memory fallbacks.
"""

from datetime import datetime, date, timedelta
import json
from pathlib import Path
import re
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


def _clean_title(title: str, proc_name: str) -> str:
    """Scrub badges, browser suffixes, and file paths from window titles."""
    if not title:
        return "Untitled"

    cleaned = _scrub_file_paths(title.strip())
    cleaned = re.sub(r"^\s*[\(\[]\d+[\)\]]\s*", "", cleaned)

    suffixes = [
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
    ]
    for s in suffixes:
        if cleaned.endswith(s):
            cleaned = cleaned[: -len(s)].strip()
            break

    if " - YouTube" in cleaned:
        cleaned = cleaned.replace(" - YouTube", " | YouTube")

    return cleaned or title


def _categorize_activity(proc_name: str, title: str) -> str:
    """Classify app/window into high-level categories for executive split."""
    p_lower = proc_name.lower()
    t_lower = title.lower()

    if p_lower in ("afk", "system") or "sleep" in t_lower or "away from keyboard" in t_lower:
        return "Offline / Rest"
    if any(k in p_lower for k in ("code", "antigravity", "cursor", "windsurf", "zed", "pycharm", "idea", "devenv", "terminal", "pwsh", "cmd", "bash", "sublime", "warp")):
        return "Code & Engineering"
    if any(k in p_lower for k in ("factorio", "steam", "epicgames", "minecraft", "cyberpunk", "valorant", "riot", "league")) or re.search(r"\b(?:game|factorio|mortal kombat|dodi repack|fitgirl repack|game repack|gameplay|speedrun)\b", t_lower):
        return "Gaming"
    if any(k in t_lower for k in ("youtube", "netflix", "prime video", "vlc", "spotify", "twitch", "disney", "movie", "series", "netmirror")):
        return "Media & Streaming"
    if any(k in p_lower for k in ("fdm", "utorrent", "torrent", "taskmgr", "settings", "applicationframehost", "explorer")):
        return "Utilities & Downloads"
    if any(k in p_lower for k in ("chrome", "firefox", "edge", "brave", "opera", "safari")):
        return "Browsing & Research"

    return "Other / Apps"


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

        self._cached_today_data: Optional[Dict[str, Any]] = None
        self._last_mtime: int = 0

    def read_temp_today_resilient(self) -> Dict[str, Any]:
        """Read data/temp_today.json with Windows file locking resilience.
        
        If an atomic os.replace is in progress, catches PermissionError/JSONDecodeError
        and safely returns the last in-memory snapshot without crashing or stalling.
        """
        if not self.temp_file.exists():
            if self._cached_today_data:
                return self._cached_today_data
            return self.storage.get_current_data()

        try:
            stat_res = self.temp_file.stat()
            mtime = stat_res.st_mtime_ns
            if mtime == self._last_mtime and self._cached_today_data is not None:
                return self._cached_today_data

            with open(self.temp_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            if isinstance(data, dict):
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

        # Check archive
        archive_path = self.archive_folder / f"activity_{target_date}.json"
        if archive_path.exists():
            try:
                with open(archive_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        return data
            except Exception:
                pass

        # Check raw backup if main archive missing
        raw_path = self.archive_folder / f"activity_{target_date}_raw.json"
        if raw_path.exists():
            try:
                with open(raw_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        return data
            except Exception:
                pass

        return None

    def get_status_payload(
        self,
        active_window_info: Optional[Dict[str, Any]] = None,
        is_paused: bool = False,
        target_date: Optional[str] = None,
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
                for raw_t, dur in titles.items():
                    ct = _clean_title(raw_t, app)
                    clean_groups[ct] = clean_groups.get(ct, 0) + dur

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
            "level": "Deep Flow State 🌊",
            "badge": "🌊 Deep Flow",
            "switches_per_10m": 0.0,
            "total_switches": 0,
            "app_switches": 0,
            "tab_switches": 0,
            "vibe_switches": 0,
            "flow_state_pct": 100.0,
            "balanced_pct": 0.0,
            "thrashing_pct": 0.0,
            "longest_flow_session": {"formatted": "0m", "process": "None", "title": "None", "duration_seconds": 0},
            "longest_dev_session": {"formatted": "0m", "start": "", "end": "", "duration_seconds": 0},
            "description": "Steady focus.",
        }

        l_sess = frag_data.get("longest_flow_session", {})
        l_dur = l_sess.get("formatted", "0m")
        l_proc = l_sess.get("process", "None")
        l_title = _clean_title(l_sess.get("title", ""), l_proc)
        if len(l_title) > 42:
            l_title = l_title[:39] + "..."
        l_detail = f"{l_dur} in {l_proc}" + (f" ({l_title})" if l_title and l_title != "None" else "")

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
        )

    def get_timeline_payload(self, target_date: Optional[str] = None) -> TimelineResponseSchema:
        """Construct the phase-partitioned TimelineResponseSchema."""
        cutoff = getattr(self.config.schedule, "day_boundary_cutoff_hour", 4)
        current_today = get_logical_date(cutoff_hour=cutoff)
        d_str = target_date or current_today

        data = self.get_data_for_date(d_str)
        if not data:
            return TimelineResponseSchema(date=d_str, phases=[], total_items=0)

        raw_blocks = data.get("timeline_blocks", [])

        # Process and merge contiguous blocks
        merged: List[Dict[str, Any]] = []
        cur = None

        for b in raw_blocks:
            dur = b.get("duration_seconds", 0)
            proc = b.get("process", "Unknown")
            raw_title = b.get("title", "")
            clean_t = _clean_title(raw_title, proc)
            start_t = b.get("start", "")
            end_t = b.get("end", "")

            if dur < 15 and proc != "AFK":
                continue

            if cur and cur["process"] == proc and (cur["title"] == clean_t or proc == "AFK"):
                cur["end"] = end_t
                cur["duration_seconds"] += dur
            else:
                if cur and cur["duration_seconds"] >= 20:
                    merged.append(cur)
                cat = _categorize_activity(proc, clean_t)
                is_game = (cat == "Gaming" or is_game_activity(proc, raw_title))
                is_gap = (cat == "Offline / Rest" and ("sleep" in clean_t.lower() or "gap" in clean_t.lower()))
                cur = {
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

        if cur and cur["duration_seconds"] >= 20:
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
            date=d_str,
            phases=phases_list,
            total_items=len(merged),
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


def get_timeline_service() -> TimelineService:
    global _global_service
    if _global_service is None:
        _global_service = TimelineService()
    return _global_service
