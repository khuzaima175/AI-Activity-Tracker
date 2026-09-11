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
from datetime import datetime, date
import os
from pathlib import Path
import signal
import sys
import time
from typing import Optional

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
from core.sensory_engine import SensoryEngine
from core.auditor import DailyAuditor
from core.delivery import DeliveryDispatcher


def handle_previous_day_recovery(config: AppConfig, storage: ActivityStorage, auditor: DailyAuditor, dispatcher: DeliveryDispatcher):
    """Next-Boot Recovery Pattern: Audit yesterday's data if interrupted by power cut or shutdown."""
    if not config.schedule.auto_audit_yesterday_on_startup:
        return

    prev_data = storage.check_for_unaudited_previous_day()
    if prev_data:
        p_date = prev_data.get("date", "yesterday")
        print(f"[Recovery] Found un-audited activity from {p_date} (e.g. from previous shutdown).")
        print(f"[Recovery] Generating audit now...")
        try:
            result = auditor.audit_day_data(prev_data)
            dispatcher.dispatch(result)
            print(f"[Recovery] Successfully audited and archived {p_date}!")
        except Exception as e:
            print(f"[Recovery] Error auditing previous day data: {e}")


def print_status(storage: ActivityStorage):
    """Print current day's tracked metrics and exact chronological timeline."""
    data = storage.get_current_data()
    from core.distillation import format_duration

    today_str = data.get("date", date.today().isoformat())
    total_sec = data.get("total_tracked_seconds", 0)
    afk_sec = data.get("afk_seconds", 0)
    work_sec = max(0, total_sec - afk_sec)
    activities = data.get("activities", {})

    print("\n" + "=" * 65)
    print(f"📈 SILENT AUDITOR — REAL-TIME STATUS ({today_str})")
    print("=" * 65)
    print(f"Total Tracked Time: {format_duration(total_sec)}")
    print(f"Active Screen Time: {format_duration(work_sec)}")
    print(f"AFK / Rest Time:    {format_duration(afk_sec)}")
    print("-" * 65)
    print("Application & Activity Breakdown:")

    if not activities:
        print("  (No activity logged yet today)")
    else:
        for app, titles in sorted(activities.items()):
            if app == "AFK":
                continue
            app_total = sum(titles.values())
            print(f"\n  • {app} ({format_duration(app_total)})")
            # List all activities (no hiding earlier ones)
            for title, dur in sorted(titles.items(), key=lambda x: x[1], reverse=True):
                if dur >= 5:  # filter momentary 1-3s accidental switches
                    clean_t = title if len(title) <= 85 else title[:82] + "..."
                    print(f"      - {format_duration(dur)}: {clean_t}")

    # Exact Chronological Timeline with Start & End Times
    timeline_blocks = data.get("timeline_blocks", [])
    if timeline_blocks:
        print("\n" + "-" * 65)
        print("🕒 EXACT TIMELINE LOG (What you did at each time today):")
        print("-" * 65)

        # Merge contiguous blocks for clean reading
        merged_timeline = []
        current = None
        for b in timeline_blocks:
            dur = b.get("duration_seconds", 0)
            if dur < 10 and b.get("process") != "AFK":
                continue
            proc = b.get("process", "Unknown")
            title = b.get("title", "")
            start_t = b.get("start", "")
            end_t = b.get("end", "")

            if current and current["process"] == proc and (current["title"] == title or proc == "AFK"):
                current["end"] = end_t
                current["duration"] += dur
            else:
                if current and current["duration"] >= 15:
                    merged_timeline.append(current)
                current = {
                    "start": start_t,
                    "end": end_t,
                    "process": proc,
                    "title": title,
                    "duration": dur,
                }
        if current and current["duration"] >= 15:
            merged_timeline.append(current)

        for item in merged_timeline[-30:]:  # Display up to 30 most recent timeline entries
            dur_f = format_duration(item["duration"])
            clean_item_t = item["title"] if len(item["title"]) <= 70 else item["title"][:67] + "..."
            if item["process"] == "AFK":
                print(f"  [{item['start']} - {item['end']}] ({dur_f}) ☕ Away From Desk / Rest")
            else:
                print(f"  [{item['start']} - {item['end']}] ({dur_f}) {item['process']}: {clean_item_t}")

    print("=" * 65 + "\n")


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


def acquire_pid_lock(pid_file: Path, check_process_table: bool = True) -> bool:
    """Ensure a single running daemon instance using PID file and process table scan."""
    import psutil
    current_pid = os.getpid()

    # 1. Check existing PID file
    if pid_file.exists():
        try:
            with open(pid_file, "r", encoding="utf-8") as f:
                old_pid = int(f.read().strip())
            if psutil.pid_exists(old_pid) and old_pid != current_pid:
                try:
                    proc = psutil.Process(old_pid)
                    cmdline = " ".join(proc.cmdline())
                    if "main.py" in cmdline:
                        return False
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
        except Exception:
            pass

    # 2. Fallback check: inspect active processes for other main.py daemons
    if check_process_table:
        try:
            for p in psutil.process_iter(["pid", "cmdline"]):
                if p.info["pid"] != current_pid and p.info["cmdline"]:
                    cmdline_str = " ".join(p.info["cmdline"])
                    # Match daemon or tray instances of this project
                    if "main.py" in cmdline_str and not any(flag in cmdline_str for flag in ("--status", "--test-delivery", "--audit-now")):
                        return False
        except Exception:
            pass

    try:
        pid_file.parent.mkdir(parents=True, exist_ok=True)
        with open(pid_file, "w", encoding="utf-8") as f:
            f.write(str(current_pid))
    except Exception:
        pass
    return True


def release_pid_lock(pid_file: Path):
    """Remove PID file on clean exit."""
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
    atexit.register(storage.flush)
    if pid_file:
        atexit.register(release_pid_lock, pid_file)

    def _flush_and_exit(signum=None, frame=None):
        try:
            storage.flush()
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

    # Windows Console Ctrl Handler (only if attached to a real console)
    if sys.stdout is not None and hasattr(sys.stdin, "isatty") and sys.stdin.isatty():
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
        except Exception as e:
            pass


def main():
    parser = argparse.ArgumentParser(description="The Silent AI Daily Auditor")
    parser.add_argument("--tray", action="store_true", help="Run with Windows System Tray icon")
    parser.add_argument("--audit-now", action="store_true", help="Immediately run audit on today's data and exit")
    parser.add_argument("--status", action="store_true", help="Print today's tracked metrics and exit")
    parser.add_argument("--test-delivery", action="store_true", help="Send test notification to configured channels")
    parser.add_argument("--daemon", action="store_true", help="Run tracking daemon (default)")

    args = parser.parse_args()

    config = load_config()
    storage = ActivityStorage(config.storage)
    auditor = DailyAuditor(config, storage)
    dispatcher = DeliveryDispatcher(config.delivery)

    # Quick actions (do not require daemon PID lock)
    if args.status:
        print_status(storage)
        return

    if args.test_delivery:
        test_delivery(config, dispatcher)
        return

    if args.audit_now:
        print("[Audit Now] Triggering immediate audit on today's activity...")
        result = auditor.audit_current_day()
        if result:
            dispatcher.dispatch(result)
        else:
            print("[Audit Now] Insufficient activity logged today to audit.")
        return

    # Check for single-instance daemon lock
    pid_file = config.storage.temp_file_path.parent / "tracker.pid"
    if not acquire_pid_lock(pid_file):
        print(f"[Notice] An instance of The Silent AI Daily Auditor is already running. Exiting.")
        return

    # Check Next-Boot Recovery for interrupted sessions from previous day
    handle_previous_day_recovery(config, storage, auditor, dispatcher)

    # Initialize sensory engine with day change handler
    def on_day_change(yesterday_str: str):
        print(f"[Day Boundary] Triggering audit for {yesterday_str}...")
        try:
            prev_data = storage.get_current_data()
            result = auditor.audit_day_data(prev_data)
            dispatcher.dispatch(result)
        except Exception as err:
            print(f"[Day Boundary] Error during day change audit: {err}")

    sensory = SensoryEngine(config, storage, on_day_change=on_day_change)
    setup_fast_shutdown_handler(sensory, storage, pid_file=pid_file)

    print("=" * 60)
    print("🚀 The Silent AI Daily Auditor started")
    print(f"Tick Interval: {config.tracker.tick_interval_seconds}s | Idle Threshold: {config.tracker.idle_threshold_seconds}s")
    print(f"Temp File: {config.storage.temp_file_path}")
    print(f"Scheduled Daily Audit: {config.schedule.auto_report_time}")
    print("=" * 60)

    # Track scheduled report trigger for today
    auto_report_done_today = False

    def check_scheduled_report():
        nonlocal auto_report_done_today
        target_time_str = config.schedule.auto_report_time  # "21:00"
        now_time_str = datetime.now().strftime("%H:%M")

        if now_time_str >= target_time_str:
            if not auto_report_done_today:
                print(f"\n[Schedule] Target report time ({target_time_str}) reached. Auditing day...")
                try:
                    result = auditor.audit_current_day()
                    if result:
                        dispatcher.dispatch(result)
                        auto_report_done_today = True
                except Exception as e:
                    print(f"[Schedule] Audit error: {e}")
        else:
            auto_report_done_today = False

    # Mode A: System Tray
    if args.tray:
        try:
            from core.tray import SystemTrayApp

            # Start sensory engine on background daemon thread (Pro-Tip #3)
            sensory.start(background=True)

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
            )
            # Blocking on main thread
            tray_app.run()
            return
        except ImportError as e:
            print(f"[Warning] Tray dependencies not fully available ({e}). Falling back to headless daemon.")

    # Mode B: Headless background daemon
    sensory.start(background=True)

    try:
        while True:
            time.sleep(15)
            check_scheduled_report()
    except KeyboardInterrupt:
        print("\n[Stopping] Flushing state to disk...")
        sensory.stop()
        print("[Stopped] Goodnight!")


if __name__ == "__main__":
    main()
