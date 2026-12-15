"""The Silent AI Daily Auditor — Main Entrypoint.

Supports:
- Silent headless daemon tracking (default)
- Windows System Tray integration (--tray)
- Immediate audit trigger (--audit-now)
- Real-time today's status inspect (--status)
- Notification delivery test (--test-delivery)
- Next-Boot Recovery pattern for interrupted sessions / power cuts
- Windows shutdown fast-flush handler (<10ms)
"""

import argparse
from datetime import datetime, date, timedelta
import os
from pathlib import Path
import re
import signal
import socket
import sys
import threading
import time
from typing import Optional
import webbrowser

if __name__ == '__main__':
    # Install before optional/core imports for daemon/web/audit runs: pythonw
    # otherwise drops import and sampling failures into os.devnull with no evidence
    # of why capture stopped. Skip for read-only CLI inspection (--status/--watch)
    # to avoid spamming runtime.log and Windows file-lock contention.
    _cli_inspect_flags = {'--status', '--yesterday', '--watch', '-w', '--help', '-h'}
    if not any(arg in _cli_inspect_flags for arg in sys.argv[1:]):
        from core.runtime import configure_runtime_logging
        configure_runtime_logging(Path(__file__).resolve().parent)
        print(f'[Startup] pid={os.getpid()} interpreter={sys.executable}')

# Ensure Windows console / pythonw handles standard streams gracefully
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
elif hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")
elif hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from core.config import load_config, AppConfig
from core.storage import ActivityStorage
from core.sensory_engine import SensoryEngine, _scrub_file_paths
from core.auditor import DailyAuditor
from core.delivery import DeliveryDispatcher


def handle_previous_day_recovery(config: AppConfig, storage: ActivityStorage, auditor: DailyAuditor, dispatcher: DeliveryDispatcher, previous_data=None):
    """Next-Boot Recovery Pattern: Audit yesterday's data if interrupted by power cut or shutdown."""
    if not config.schedule.auto_audit_yesterday_on_startup:
        return

    prev_data = previous_data if previous_data is not None else storage.check_for_unaudited_previous_day()
    if prev_data:
        p_date = prev_data.get("date", "yesterday")
        print(f"[Recovery] Found un-audited activity from {p_date} (e.g. from previous shutdown).")
        print(f"[Recovery] Generating audit now...")
        try:
            result = auditor.audit_day_data(prev_data, checkpoint_only=True)
            dispatcher.dispatch(result)
            print(f"[Recovery] Successfully audited and archived {p_date}!")
        except Exception as e:
            print(f"[Recovery] Error auditing previous day data: {e}. Raw activity remains safely preserved in data/archive/.")


def start_previous_day_recovery(config, storage, auditor, dispatcher):
    """Snapshot locally, then keep network/retry work off the capture startup path."""
    if not config.schedule.auto_audit_yesterday_on_startup:
        return None
    previous = storage.check_for_unaudited_previous_day()
    if not previous:
        return None
    worker = threading.Thread(target=handle_previous_day_recovery,
        args=(config, storage, auditor, dispatcher, previous),
        name='StartupRecoveryAudit', daemon=True)
    worker.start()
    return worker


def next_report_time(now, time_string):
    """Next clock occurrence, never an immediate catch-up audit on every boot."""
    hour, minute = map(int, time_string.split(':'))
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return target if target > now else target + timedelta(days=1)


def _clean_window_title(title: str, proc_name: str) -> str:
    """Scrub notification badges, repetitive browser suffixes, file paths, and visual noise from window titles."""
    if not title:
        return "Untitled"

    cleaned = _scrub_file_paths(title.strip())
    # Strip notification counters: (20), (13), [3], etc.
    cleaned = re.sub(r"^\s*[\(\[]\d+[\)\]]\s*", "", cleaned)

    # Strip common browser and editor suffixes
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

    # Clean up YouTube titles: "Video Title - YouTube" -> "Video Title | YouTube"
    if " - YouTube" in cleaned:
        cleaned = cleaned.replace(" - YouTube", " | YouTube")

    return cleaned or title


def _categorize_activity(proc_name: str, title: str) -> str:
    """Classify app/window into high-level categories for executive split."""
    p_lower = proc_name.lower()
    t_lower = title.lower()

    if p_lower in ("afk", "system") or "sleep" in t_lower or "away from keyboard" in t_lower:
        return "Offline / Rest"
    if any(k in p_lower for k in ("code", "antigravity", "pycharm", "idea", "devenv", "terminal", "pwsh", "cmd", "bash", "sublime")):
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


def _render_ascii_bar(pct: float, width: int = 16) -> str:
    """Generate a clean ASCII progress bar."""
    filled = int(round((pct / 100.0) * width))
    filled = max(0, min(width, filled))
    return "█" * filled + "░" * (width - filled)


def print_status(storage: ActivityStorage, view_yesterday: bool = False, hours_limit: Optional[int] = None, timeline_limit: Optional[int] = None, session_gap_minutes: int = 15):
    """Print an executive, highly readable real-time focus dashboard and timeline.

    Includes Late-Night Session Continuity Bridge: when inspecting early in the morning
    (00:00 - 05:00), automatically displays the ongoing continuous session from yesterday
    evening across midnight!
    """
    from core.distillation import (
        format_duration,
        format_time_12h,
        parse_time_to_minutes,
        compute_fragmentation_metrics,
    )

    now_dt = datetime.now()

    if view_yesterday:
        data = storage.get_yesterday_data()
        if not data:
            print("\n[Status] No archived activity found for yesterday.\n")
            return
        today_str = data.get("date", "Yesterday")
    else:
        data = storage.get_current_data()
        today_str = data.get("date", date.today().isoformat())

    total_sec = data.get("total_tracked_seconds", 0)
    afk_sec = data.get("afk_seconds", 0)
    work_sec = max(0, total_sec - afk_sec)
    work_pct = int(round((work_sec / total_sec) * 100)) if total_sec > 0 else 0
    afk_pct = int(round((afk_sec / total_sec) * 100)) if total_sec > 0 else 0
    activities = data.get("activities", {})

    print("\n" + "=" * 68)
    title_label = "YESTERDAY'S FOCUS AUDIT" if view_yesterday else "REAL-TIME FOCUS STATUS"
    print(f"📊 SILENT AUDITOR — {title_label} ({today_str})")
    print("=" * 68)
    print(f"🕒 Total Span: {format_duration(total_sec)}   │  💻 Active: {format_duration(work_sec)} ({work_pct}%)   │  ☕ AFK: {format_duration(afk_sec)} ({afk_pct}%)")
    from core.sessions import compute_sessions
    sessions = compute_sessions(data.get("timeline_blocks", []), session_gap_minutes,
        logical_date=today_str, cutoff_hour=storage.config.day_boundary_cutoff_hour,
        as_of=datetime.now().astimezone(), is_live=not view_yesterday,power_events=data.get('power_events',[]))
    current_session = next((s for s in reversed(sessions) if s["is_open"]), None)
    if current_session:
        since = datetime.fromisoformat(current_session["start_utc"]).astimezone().strftime("%I:%M %p")
        print(f"💻 Current session: {format_duration(current_session['span_seconds'])} since {since} · {current_session['active_percentage']}% active (observed)")
    else:
        print(f"💻 Computer sessions: {len(sessions)} observed; no current session confirmed")

    # Late-Night Session Continuity Bridge (00:00 - 05:00 AM)
    yesterday_night_blocks = []
    if not view_yesterday and (now_dt.hour < 5 or (hours_limit and hours_limit >= 3)):
        yesterday_data = storage.get_yesterday_data()
        if yesterday_data:
            y_blocks = yesterday_data.get("timeline_blocks", [])
            # From 21:00 onwards or last 3 hours
            cutoff_m = max(0, 1440 - (hours_limit * 60 if hours_limit else 180))
            for b in y_blocks:
                s_m = parse_time_to_minutes(b.get("start", "00:00"))
                if s_m >= cutoff_m or b.get("end") == "23:59":
                    yesterday_night_blocks.append(b)

            if yesterday_night_blocks:
                first_start = yesterday_night_blocks[0].get("start")
                first_start_12 = format_time_12h(first_start)
                y_active_sec = sum(b.get("duration_seconds", 0) for b in yesterday_night_blocks if b.get("process") != "AFK")
                comb_active = y_active_sec + work_sec
                now_str_12 = now_dt.strftime('%I:%M %p')
                print(f"🌙 Continuous Night Sprint: [{first_start_12} - {now_str_12}] │ Active Work Across Midnight: {format_duration(comb_active)}")

    # Attention Flow & Cognitive Stability (Fragmentation Index)
    timeline_blocks = data.get("timeline_blocks", [])
    if work_sec >= 60 and timeline_blocks:
        frag = compute_fragmentation_metrics(timeline_blocks, work_sec)
        l_sess = frag.get("longest_flow_session", {})
        l_dur = l_sess.get("formatted", "0m")
        l_proc = l_sess.get("process", "None")
        l_title = l_sess.get("title", "")
        clean_l_title = _clean_window_title(l_title, l_proc)
        if len(clean_l_title) > 42:
            clean_l_title = clean_l_title[:39] + "..."
        l_disp = f"{l_dur} in {l_proc}" + (f" ({clean_l_title})" if clean_l_title else "")

        print("\n" + "-" * 68)
        print("⚡ ATTENTION FLOW & COGNITIVE STABILITY:")
        print("-" * 68)
        print(f"  • Cognitive State:     {frag['level']} ({frag['switches_per_10m']} switches / 10m active)")
        print(f"  • Context Transitions: {frag['total_switches']} total switches ({frag['app_switches']} app switches, {frag['tab_switches']} tab glances)")
        print(f"  • Flow Distribution:   {frag['flow_state_pct']}% Deep Flow 🌊 │ {frag['balanced_pct']}% Balanced ⚖️ │ {frag['thrashing_pct']}% Thrashing ⚡")
        if l_sess.get("duration_seconds", 0) >= 60:
            print(f"  • Longest Flow Block:  {l_disp}")
        dev_sess = frag.get("longest_dev_session", {})
        if dev_sess.get("duration_seconds", 0) >= 600:
            d_dur = dev_sess.get("formatted", "0m")
            d_start_12 = format_time_12h(dev_sess.get("start"))
            d_end_12 = format_time_12h(dev_sess.get("end"))
            d_span = f"[{d_start_12} - {d_end_12}]" if dev_sess.get("start") else ""
            print(f"  • Unified AI Dev Arc:  {d_dur} continuous AI & Engineering sprint {d_span}")

    # 1. Real-Time Category Allocation Breakdown
    category_totals = {}
    for app, titles in activities.items():
        for t, dur in titles.items():
            cat = _categorize_activity(app, t)
            category_totals[cat] = category_totals.get(cat, 0) + dur

    if afk_sec > 0:
        category_totals["Offline / Rest"] = afk_sec

    if total_sec > 0 and category_totals:
        print("\n" + "-" * 68)
        print("📈 REAL-TIME TIME ALLOCATION:")
        print("-" * 68)
        sorted_cats = sorted(category_totals.items(), key=lambda x: x[1], reverse=True)
        for cat, dur in sorted_cats:
            if dur < 30:
                continue
            cat_pct = (dur / total_sec) * 100.0
            bar = _render_ascii_bar(cat_pct, width=16)
            print(f"  [{bar}] {cat_pct:4.1f}%  {cat:<23} ({format_duration(dur)})")

    # 2. Top Applications & Notable Activities (Collapsed Noise)
    print("\n" + "-" * 68)
    print("📱 TOP APPLICATIONS & NOTABLE SESSIONS:")
    print("-" * 68)

    if not activities:
        print("  (No activity logged yet today)")
    else:
        app_totals = {app: sum(titles.values()) for app, titles in activities.items() if app != "AFK"}
        sorted_apps = sorted(app_totals.items(), key=lambda x: x[1], reverse=True)

        for app, app_total in sorted_apps:
            if app_total < 15:
                continue
            titles = activities[app]

            # Group titles by clean name
            clean_groups = {}
            for raw_t, dur in titles.items():
                ct = _clean_window_title(raw_t, app)
                clean_groups[ct] = clean_groups.get(ct, 0) + dur

            sorted_titles = sorted(clean_groups.items(), key=lambda x: x[1], reverse=True)

            # Separate primary items (>= 60s) from minor quick-glance tabs
            primary_items = [item for item in sorted_titles if item[1] >= 60]
            minor_items = [item for item in sorted_titles if item[1] < 60]

            if not primary_items and sorted_titles:
                primary_items = sorted_titles[:3]
                minor_items = sorted_titles[3:]

            if len(primary_items) > 7:
                minor_items = primary_items[7:] + minor_items
                primary_items = primary_items[:7]

            app_display_name = app[:-4] if app.lower().endswith(".exe") else app
            print(f"\n  • {app_display_name} ({format_duration(app_total)} total)")

            has_minor = len(minor_items) > 0
            for idx, (ct, dur) in enumerate(primary_items):
                is_last = (idx == len(primary_items) - 1) and not has_minor
                prefix = "      └─" if is_last else "      ├─"
                clean_t_display = ct if len(ct) <= 72 else ct[:69] + "..."
                print(f"{prefix} {format_duration(dur):>4}: {clean_t_display}")

            if has_minor:
                minor_sec = sum(item[1] for item in minor_items)
                count = len(minor_items)
                print(f"      └─  + {count} quick glance tab{'s' if count > 1 else ''} (< 1m each, {format_duration(minor_sec)} total)")

    # 3. Clean Chronological Timeline (Smart Compaction & Bridge)
    timeline_blocks = data.get("timeline_blocks", [])
    if timeline_blocks or yesterday_night_blocks:
        print("\n" + "-" * 68)
        print("🕒 CHRONOLOGICAL TIMELINE (Clean Flow with Exact Times):")
        print("-" * 68)

        def process_blocks(blocks_list):
            merged = []
            cur = None
            for b in blocks_list:
                dur = b.get("duration_seconds", 0)
                proc = b.get("process", "Unknown")
                raw_title = b.get("title", "")
                clean_t = _clean_window_title(raw_title, proc)
                start_t = b.get("start", "")
                end_t = b.get("end", "")

                if dur < 15 and proc != "AFK":
                    continue

                if cur and cur["process"] == proc and (cur["clean_title"] == clean_t or proc == "AFK"):
                    cur["end"] = end_t
                    cur["duration"] += dur
                else:
                    if cur and cur["duration"] >= 20:
                        merged.append(cur)
                    cur = {
                        "start": start_t,
                        "end": end_t,
                        "process": proc,
                        "clean_title": clean_t,
                        "duration": dur,
                    }
            if cur and cur["duration"] >= 20:
                merged.append(cur)
            return merged

        def get_badge(proc: str, title: str) -> str:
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

        def get_phase_info(time_str: str) -> str:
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

        def print_item(item):
            dur_f = format_duration(item["duration"])
            badge = get_badge(item["process"], item["clean_title"])
            clean_title_display = item["clean_title"] if len(item["clean_title"]) <= 65 else item["clean_title"][:62] + "..."
            start_12 = format_time_12h(item.get("start", ""))
            end_12 = format_time_12h(item.get("end", ""))
            if item["process"] == "AFK":
                print(f"  [{start_12} - {end_12}] ({dur_f:>4})  {badge}  Away From Desk / Rest Break")
            else:
                proc_label = item["process"][:-4] if item["process"].lower().endswith(".exe") else item["process"]
                print(f"  [{start_12} - {end_12}] ({dur_f:>4})  {badge}  {proc_label}: {clean_title_display}")

        if yesterday_night_blocks and not view_yesterday:
            merged_y = process_blocks(yesterday_night_blocks)
            if merged_y:
                print("  ─── 🌙 Yesterday Late-Night Flow (Bridged Across Midnight) ───")
                for item in merged_y[-10:]:
                    print_item(item)
                print("  ─── ☀️ Today (12:00 AM - Present) ───")

        merged_today = process_blocks(timeline_blocks)
        if hours_limit:
            cutoff_today_m = max(0, (now_dt.hour * 60 + now_dt.minute) - hours_limit * 60)
            merged_today = [
                item for item in merged_today
                if parse_time_to_minutes(item.get("end", "00:00")) >= cutoff_today_m
            ]

        items_to_display = merged_today[-timeline_limit:] if (timeline_limit and timeline_limit > 0) else merged_today

        current_phase = None
        for item in items_to_display:
            phase = get_phase_info(item["start"])
            if phase != current_phase and len(items_to_display) > 8:
                current_phase = phase
                print(f"\n  ─── {phase} ───")
            print_item(item)

    print("=" * 68 + "\n")


def test_delivery(config: AppConfig, dispatcher: DeliveryDispatcher):
    """Test notification channels with a sample payload."""
    from core.auditor import AuditResult
    print("[Delivery Test] Testing configured notification targets...")
    dummy_result = AuditResult(
        date=date.today().isoformat(),
        focus_score="8.5",
        report_markdown="# Test Audit\n\nThis is a test notification from The Silent AI Daily Auditor.",
        report_path=config.storage.reports_folder / f"test_report_{date.today().isoformat()}.md",
        summary_text=f"Test Notification from AI Daily Auditor!\nScore: 8.5/10 | Everything is configured correctly.",
        distilled_data={
            "formatted_screen_time": "5h 20m",
            "formatted_afk_time": "1h 10m",
            "sorted_apps": ["Code.exe", "chrome.exe", "WindowsTerminal.exe"],
        },
    )
    statuses = dispatcher.dispatch(dummy_result)
    print(f"[Delivery Test] Finished: {statuses}")


_pid_lock_handles = {}


def _is_this_tracker_process(process):
    """Scope single-instance checks to this entry point, not arbitrary main.py."""
    args = process.cmdline()
    if any(flag in args for flag in ('--status', '--yesterday', '--hours', '--test-delivery', '--audit-now')):
        return False
    script = Path(__file__).resolve()
    for arg in args[1:]:
        if Path(arg).name.casefold() != 'main.py':
            continue
        candidate = Path(arg)
        if not candidate.is_absolute():
            candidate = Path(process.cwd()) / candidate
        if candidate.resolve() == script:
            return True
    return False


def acquire_pid_lock(pid_file: Path, check_process_table: bool = True) -> bool:
    """Ensure a single running daemon instance using PID file and process table scan."""
    import psutil
    current_pid = os.getpid()
    key = str(pid_file.resolve())
    if key in _pid_lock_handles:
        return True

    # 1. Check existing PID file
    if pid_file.exists():
        try:
            with open(pid_file, "r", encoding="utf-8") as f:
                old_pid = int(f.read().strip())
            if psutil.pid_exists(old_pid) and old_pid != current_pid:
                try:
                    proc = psutil.Process(old_pid)
                    if _is_this_tracker_process(proc):
                        return False
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
        except Exception:
            pass

    # 2. Fallback check: inspect active processes for other main.py daemons
    if check_process_table:
        try:
            for p in psutil.process_iter(["pid", "name", "cmdline"]):
                if p.info["pid"] != current_pid and p.info["cmdline"]:
                    p_name = (p.info["name"] or "").lower()
                    if not p_name.startswith("python"):
                        continue
                    # Match daemon or tray instances of this project
                    if _is_this_tracker_process(p):
                        return False
        except Exception:
            pass

    try:
        pid_file.parent.mkdir(parents=True, exist_ok=True)
        # Lock a sidecar: a Windows byte lock on tracker.pid itself prevents
        # status/stop tools from reading the PID while capture is running.
        handle = open(pid_file.with_suffix(pid_file.suffix + '.lock'), 'a+b')
        try:
            handle.seek(0)
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            pid_file.write_text(str(current_pid), encoding='utf-8')
        except Exception:
            handle.close()
            return False
        _pid_lock_handles[key] = handle
    except OSError as error:
        print(f'[Startup] Cannot acquire tracker lock: {type(error).__name__}')
        return False
    return True


def release_pid_lock(pid_file: Path):
    """Remove PID file on clean exit."""
    handle = _pid_lock_handles.pop(str(pid_file.resolve()), None)
    if handle:
        handle.close()
    if pid_file.exists():
        try:
            with open(pid_file, "r", encoding="utf-8") as f:
                old_pid = int(f.read().strip())
            if old_pid == os.getpid():
                pid_file.unlink()
        except Exception:
            pass


def setup_fast_shutdown_handler(sensory: SensoryEngine, storage: ActivityStorage, pid_file: Optional[Path] = None):
    """Fast-flush handler on Windows: flush locally in <10ms, do NOT block on network."""
    import atexit
    atexit.register(storage.close)
    if pid_file:
        atexit.register(release_pid_lock, pid_file)

    def _flush_and_exit(signum=None, frame=None):
        try:
            storage.close()
        except Exception:
            pass
        if pid_file:
            try:
                release_pid_lock(pid_file)
            except Exception:
                pass
        sys.exit(0)

    # Standard signal handlers
    try:
        signal.signal(signal.SIGINT, _flush_and_exit)
        signal.signal(signal.SIGTERM, _flush_and_exit)
    except Exception:
        pass

    # Windows Console Ctrl Handler (registered whenever win32api is available to catch shutdown/logoff)
    try:
        import win32api
        def win_handler(event):
            try:
                storage.flush()
            except Exception:
                pass
            if pid_file:
                try:
                    release_pid_lock(pid_file)
                except Exception:
                    pass
            return False

        win32api.SetConsoleCtrlHandler(win_handler, True)
    except Exception:
        pass


def main():
    parser = argparse.ArgumentParser(description="The Silent AI Daily Auditor")
    parser.add_argument("--tray", action="store_true", help="Run with Windows System Tray icon")
    parser.add_argument("--audit-now", action="store_true", help="Immediately run audit on today's data and exit")
    parser.add_argument("--status", action="store_true", help="Print today's tracked metrics and exit")
    parser.add_argument("--yesterday", action="store_true", help="Print yesterday's full metrics and exit")
    parser.add_argument("--hours", type=int, default=None, help="Filter status timeline to last N hours (spans midnight)")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of timeline items shown in terminal (default: show all)")
    parser.add_argument("--test-delivery", action="store_true", help="Send test notification to configured channels")
    parser.add_argument("--web", action="store_true", help="Run web dashboard standalone server")
    parser.add_argument("--daemon", action="store_true", help="Run tracking daemon (default)")
    parser.add_argument("--watch", "-w", action="store_true", help="Live watch mode: automatically refresh status every N seconds")
    parser.add_argument("--interval", type=int, default=5, help="Refresh interval in seconds for --watch mode (default: 5)")

    parser.add_argument("--demo", action="store_true", help="Serve the dashboard with synthetic sample data (no tracking, no external calls)")

    args = parser.parse_args()

    config = load_config()
    if args.demo:
        from core.demo import generate_demo_data, apply_demo_config
        generate_demo_data()
        config = apply_demo_config(config)
        args.web = True
    storage = ActivityStorage(config.storage)
    auditor = DailyAuditor(config, storage)
    dispatcher = DeliveryDispatcher(config.delivery)

    # Web Dashboard execution
    if args.web:
        import uvicorn
        from web.app import create_app

        # Start sensory tracking in background if another daemon instance is not running
        pid_file = config.storage.temp_file_path.parent / "tracker.pid"
        is_tracking = False
        sensory = None
        if args.demo:
            print("🎭 Demo mode: synthetic data only, tracking and external delivery disabled.")
        elif acquire_pid_lock(pid_file):
            # Capture starts before recovery can contact any external service.

            def on_day_change(yesterday_str: str):
                try:
                    prev_data = storage.get_data_for_date(yesterday_str) or storage.get_yesterday_data() or storage.get_current_data()
                    if prev_data and prev_data.get("total_tracked_seconds", 0) >= 30:
                        res = auditor.audit_day_data(prev_data)
                        dispatcher.dispatch(res)
                except Exception as err:
                    print(f"[Day Boundary] Error during day change audit: {err}")

            sensory = SensoryEngine(config, storage, on_day_change=on_day_change)
            setup_fast_shutdown_handler(sensory, storage, pid_file=pid_file)
            sensory.start(background=True)
            start_previous_day_recovery(config, storage, auditor, dispatcher)
            is_tracking = True
            print(f"🚀 Sensory Tracking Engine active in background (saving to {config.storage.temp_file_path})")
        elif not args.demo:
            print("[Notice] Background tracking daemon is already active.")

        # Check if dashboard server is already running on the configured port
        port_in_use = False
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(0.5)
                port_in_use = (s.connect_ex((config.web.host, config.web.port)) == 0)
        except Exception:
            port_in_use = False

        if port_in_use:
            print(f"✅ Web Dashboard is already active on http://{config.web.host}:{config.web.port}")
            print(f"Opening http://{config.web.host}:{config.web.port} in your browser...")
            try:
                webbrowser.open(f"http://{config.web.host}:{config.web.port}")
            except Exception:
                pass
            if is_tracking and sensory:
                # A separate dashboard may own the port without owning capture.
                # Keep this newly started tracker alive instead of exiting after
                # five seconds and silently abandoning its daemon thread.
                try:
                    while True:
                        time.sleep(5)
                except KeyboardInterrupt:
                    pass
                finally:
                    sensory.stop()
                    release_pid_lock(pid_file)
            return

        print(f"🌐 Launching Silent AI Daily Auditor Web Dashboard on http://{config.web.host}:{config.web.port} ...")
        from web.services.timeline_service import init_timeline_service
        init_timeline_service(config=config, storage=storage)
        app_inst = create_app(config)
        try:
            uvicorn.run(app_inst, host=config.web.host, port=config.web.port, log_level="info")
        finally:
            if is_tracking and sensory:
                print("\n[Stopping] Flushing sensory state to disk...")
                sensory.stop()
                storage.flush()
                release_pid_lock(pid_file)
        return

    # Quick actions (do not require daemon PID lock)
    if args.status or args.yesterday:
        if args.watch:
            try:
                while True:
                    storage.reload()
                    os.system("cls" if os.name == "nt" else "clear")
                    print_status(storage, view_yesterday=args.yesterday, hours_limit=args.hours, timeline_limit=args.limit, session_gap_minutes=config.tracker.session_gap_minutes)
                    print(f"\n[🔄 Live Watch Mode · {datetime.now().strftime('%I:%M:%S %p')}] Updating every {args.interval}s │ Press Ctrl+C to exit")
                    time.sleep(args.interval)
            except KeyboardInterrupt:
                print("\n[Exited Live Watch Mode]")
            except Exception as e:
                print(f"\n[Error in Live Watch]: {e}")
                import traceback
                traceback.print_exc()
            return
        else:
            print_status(storage, view_yesterday=args.yesterday, hours_limit=args.hours, timeline_limit=args.limit, session_gap_minutes=config.tracker.session_gap_minutes)
            return

    if args.test_delivery:
        test_delivery(config, dispatcher)
        return

    if args.audit_now:
        print("[Audit Now] Triggering immediate audit on today's activity...")
        result = auditor.audit_current_day()
        if result:
            dispatcher.dispatch(result)
            # Optional cloud sync
            if getattr(config.supabase, "enabled", False):
                from core.cloud_sync import SupabaseCloudSync
                cloud_sync = SupabaseCloudSync(config.supabase)
                cloud_sync.sync_daily_chronicle(result)
                cloud_sync.sync_macro_sessions(result.distilled_data)
        else:
            print("[Audit Now] Insufficient activity logged today to audit.")
        return

    # Check for single-instance daemon lock
    pid_file = config.storage.temp_file_path.parent / "tracker.pid"
    if not acquire_pid_lock(pid_file):
        print(f"[Notice] An instance of The Silent AI Daily Auditor is already running. Exiting.")
        return

    # Check Next-Boot Recovery for interrupted sessions from previous day
    # Recovery is launched after sampling, never before it.

    # Initialize sensory engine with day change handler
    def on_day_change(yesterday_str: str):
        print(f"[Day Boundary] Triggering audit for {yesterday_str}...")
        try:
            prev_data = storage.get_data_for_date(yesterday_str) or storage.get_yesterday_data() or storage.get_current_data()
            if not prev_data or prev_data.get("total_tracked_seconds", 0) < 30:
                print(f"[Day Boundary] Less than 30s of activity recorded for {yesterday_str}. Skipping audit.")
                return
            result = auditor.audit_day_data(prev_data)
            dispatcher.dispatch(result)
            if getattr(config.supabase, "enabled", False):
                from core.cloud_sync import SupabaseCloudSync
                cloud_sync = SupabaseCloudSync(config.supabase)
                cloud_sync.sync_daily_chronicle(result)
                cloud_sync.sync_macro_sessions(result.distilled_data)
        except Exception as err:
            print(f"[Day Boundary] Error during day change audit: {err}")

    sensory = SensoryEngine(config, storage, on_day_change=on_day_change)
    setup_fast_shutdown_handler(sensory, storage, pid_file=pid_file)
    sensory.start(background=True)
    start_previous_day_recovery(config, storage, auditor, dispatcher)

    print("=" * 60)
    print("🚀 The Silent AI Daily Auditor started")
    print(f"Tick Interval: {config.tracker.tick_interval_seconds}s | Idle Threshold: {config.tracker.idle_threshold_seconds}s")
    print(f"Temp File: {config.storage.temp_file_path}")
    print(f"Scheduled Daily Audit: {config.schedule.auto_report_time}")
    if getattr(config.web, "enabled", True):
        print(f"Web Dashboard: http://{config.web.host}:{config.web.port}")
    print("=" * 60)

    # Launch Web Server Daemon Thread if enabled
    if getattr(config.web, "enabled", True):
        import uvicorn
        from web.app import create_app
        from web.services.timeline_service import init_timeline_service
        init_timeline_service(config=config, storage=storage)

        def _run_web():
            try:
                app_inst = create_app(config)
                uv_cfg = uvicorn.Config(
                    app_inst,
                    host=config.web.host,
                    port=config.web.port,
                    log_level="warning",
                )
                server = uvicorn.Server(uv_cfg)
                server.run()
            except Exception as w_err:
                print(f"[Web] Warning: Web server error: {w_err}")

        web_thread = threading.Thread(target=_run_web, name="WebServerThread", daemon=True)
        web_thread.start()

        if getattr(config.web, "auto_open_browser", False):
            webbrowser.open(f"http://{config.web.host}:{config.web.port}")

    # Start at the next scheduled occurrence. Previous-day recovery owns missed
    # reports; >=04:00 must not audit a freshly booted day after just 30 seconds.
    report_due = next_report_time(datetime.now(), config.schedule.auto_report_time)

    def check_scheduled_report():
        nonlocal report_due
        now = datetime.now()
        if now < report_due:
            return
        report_due = next_report_time(now, config.schedule.auto_report_time)
        cutoff_time = f'{config.schedule.day_boundary_cutoff_hour:02d}:00'
        if config.schedule.auto_report_time == cutoff_time:
            return  # The day-change callback audits the concluded logical day.
        print(f'\n[Schedule] Target report time reached. Auditing current day...')
        try:
            result = auditor.audit_current_day()
            if result:
                dispatcher.dispatch(result)
        except Exception as error:
            print(f'[Schedule] Audit error: {error}')

    def _schedule_loop():
        while True:
            time.sleep(5)
            check_scheduled_report()

    # Start scheduled report daemon thread so auto-audits fire whether running headless or in tray
    schedule_worker = threading.Thread(target=_schedule_loop, name="ScheduledReportWorker", daemon=True)
    schedule_worker.start()

    # Mode A: System Tray
    if args.tray:
        try:
            from core.tray import SystemTrayApp

            def toggle_pause() -> bool:
                if sensory.is_paused():
                    sensory.resume()
                    return False
                else:
                    sensory.pause()
                    return True

            def run_manual_audit():
                res = auditor.audit_current_day()
                if res:
                    dispatcher.dispatch(res)

            def open_logs():
                folder = str(config.storage.reports_folder)
                if os.name == "nt":
                    os.startfile(folder)

            def view_status():
                status_bat = Path(__file__).resolve().parent / "status.bat"
                if os.name == "nt" and status_bat.exists():
                    os.startfile(str(status_bat))
                else:
                    import subprocess
                    subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--status"])

            def open_web():
                import webbrowser
                webbrowser.open(f"http://{config.web.host}:{config.web.port}")

            def on_tray_exit(audit_before_exit: bool):
                sensory.stop()
                if audit_before_exit:
                    res = auditor.audit_current_day()
                    if res:
                        dispatcher.dispatch(res)
                storage.flush()
                sys.exit(0)

            tray_app = SystemTrayApp(
                on_pause_toggle=toggle_pause,
                on_run_audit=run_manual_audit,
                on_open_logs=open_logs,
                on_exit=on_tray_exit,
                on_view_status=view_status,
                on_open_web=open_web,
            )
            # Blocking on main thread
            tray_app.run()
            return
        except ImportError as e:
            print(f"[Warning] Tray dependencies not fully available ({e}). Falling back to headless daemon.")

    # Mode B: Headless background daemon
    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        print("\n[Stopping] Flushing state to disk...")
        sensory.stop()
        print("[Stopped] Goodnight!")
    except Exception as e:
        import traceback
        crash_log = config.storage.temp_file_path.parent / "daemon_crash.log"
        with open(crash_log, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now()}] Daemon loop crash: {e}\n{traceback.format_exc()}\n")
        sensory.stop()


if __name__ == "__main__":
    try:
        main()
    except Exception as ex:
        import traceback
        from pathlib import Path
        crash_log = Path(__file__).resolve().parent / "data" / "daemon_crash.log"
        try:
            with open(crash_log, "a", encoding="utf-8") as f:
                f.write(f"[{datetime.now()}] Top-level main() crash: {ex}\n{traceback.format_exc()}\n")
        except Exception:
            pass
