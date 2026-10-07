"""Tier 2: Data Distillation and Prompt Construction.

Purges micro-switches (<min_duration_seconds), deduplicates noise, aggregates
activities by application and duration, compresses the timeline into chronological
work sessions, and formats a clean, token-efficient payload for Gemini.
"""

from typing import Any, Dict, List, Optional
from core.config import TrackerConfig

GAME_PROCESSES = {
    "factorio.exe",
    "steam.exe",
    "steamwebhelper.exe",
    "epicgameslauncher.exe",
    "gta5.exe",
    "cyberpunk2077.exe",
    "witcher3.exe",
    "eldenring.exe",
    "minecraft.exe",
    "javaw.exe",
    "csgo.exe",
    "cs2.exe",
    "dota2.exe",
    "valorant.exe",
    "r5apex.exe",
    "overwatch.exe",
    "fortniteclient-win64-shipping.exe",
    "leagueclient.exe",
    "genshinimpact.exe",
    "starrail.exe",
    "rpcs3.exe",
    "yuzu.exe",
    "ryujinx.exe",
    "cemu.exe",
    "retroarch.exe",
    "dolphin.exe",
}

GAME_KEYWORDS = (
    "factorio",
    "mortal kombat",
    "dodi repack",
    "fitgirl repack",
    "game repack",
    "gameplay",
    "playstation",
    "steam community",
    "nexusmods",
    "speedrun",
)


def is_game_activity(process_name: str, window_title: str) -> bool:
    """Identify if an activity is a video game or gaming-related setup/repack."""
    proc = process_name.lower()
    title = window_title.lower()
    if proc in GAME_PROCESSES:
        return True
    return any(kw in proc or kw in title for kw in GAME_KEYWORDS)


def parse_time_to_minutes(time_str: str) -> int:
    """Convert 'HH:MM' string to minutes from midnight."""
    try:
        parts = time_str.strip().split(":")
        return int(parts[0]) * 60 + int(parts[1])
    except Exception:
        return 0


def format_minutes_to_time(minutes: int) -> str:
    """Convert minutes from midnight back to 'HH:MM'."""
    m = minutes % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def format_time_12h(time_str: str, leading_zero: bool = True) -> str:
    """Convert 'HH:MM' (24-hour) string to 12-hour AM/PM format (e.g. '02:35 PM' or '2:35 PM').
    
    If the string is already in AM/PM or invalid, safely returns the input.
    """
    if not time_str or not isinstance(time_str, str):
        return ""
    clean = time_str.strip()
    if any(m in clean.upper() for m in ("AM", "PM")):
        return clean
    try:
        parts = clean.split(":")
        h = int(parts[0])
        m = int(parts[1]) if len(parts) > 1 else 0
        period = "AM" if h < 12 else "PM"
        h12 = h % 12
        if h12 == 0:
            h12 = 12
        if leading_zero:
            return f"{h12:02d}:{m:02d} {period}"
        return f"{h12}:{m:02d} {period}"
    except Exception:
        return time_str


def compute_time_gap_minutes(prev_end_m: int, next_start_m: int) -> int:
    """Calculate positive minutes between two 'HH:MM' times.

    Correctly handles true midnight wrap-around (e.g. 23:50 -> 00:15 or 20:30 -> 08:30)
    while protecting against clock skew, jitter, or minor overlapping blocks (e.g. 14:05 -> 14:04)
    which must NEVER be misidentified as a 23h 59m gap.
    """
    if next_start_m >= prev_end_m:
        return next_start_m - prev_end_m

    # Potential midnight wrap-around
    wrap_gap = (1440 - prev_end_m) + next_start_m

    # Negative delta during daytime with small difference indicates clock jitter / overlap: 0 gap
    if prev_end_m - next_start_m < 60 and prev_end_m < 1080:
        return 0

    # True overnight gap: ended in evening/night (>= 18:00 / 1080m) or resumed in morning (<= 12:00 / 720m)
    if prev_end_m >= 1080 or next_start_m <= 720:
        return wrap_gap

    return 0


def format_duration(seconds: int) -> str:
    """Format seconds into human-readable hours and minutes string."""
    if seconds < 60:
        return f"{seconds}s"
    minutes = seconds // 60
    hours = minutes // 60
    remaining_minutes = minutes % 60
    if hours > 0:
        return f"{hours}h {remaining_minutes}m"
    return f"{remaining_minutes}m"


DEV_AI_PROCS = {
    "code.exe",
    "cursor.exe",
    "windsurf.exe",
    "zed.exe",
    "antigravity.exe",
    "pycharm64.exe",
    "idea64.exe",
    "windowsterminal.exe",
    "cmd.exe",
    "powershell.exe",
    "pwsh.exe",
    "warp.exe",
    "devenv.exe",
    "sublime_text.exe",
}

DEV_AI_KEYWORDS = (
    "chatgpt",
    "claude",
    "cursor",
    "gemini",
    "deepseek",
    "github",
    "localhost",
    "127.0.0.1",
    "stackoverflow",
    "v0.dev",
    "bolt.new",
    "perplexity",
    "antigravity",
    "terminal",
    "python",
    "test_",
    "ollama",
    "jupyter",
    "colab",
    ".py",
    ".ts",
    ".js",
    ".json",
    ".md",
    ".html",
    ".css",
    "diff",
    "commit",
    "git",
    "pull request",
)


def is_dev_ai_activity(process_name: str, window_title: str) -> bool:
    """Check if activity is part of the modern developer / AI vibe-coding ecosystem."""
    proc = process_name.lower()
    title = window_title.lower()
    if proc in DEV_AI_PROCS:
        return True
    return any(kw in proc or kw in title for kw in DEV_AI_KEYWORDS)


def compute_fragmentation_metrics(
    raw_blocks: List[Dict[str, Any]],
    total_screen_time_sec: int,
) -> Dict[str, Any]:
    """Calculate the Attention Fragmentation Index tuned for the Vibe Coding era.

    In modern AI-assisted development, rapid switching between IDE, terminal,
    AI chatbots, and localhost previews is natural, productive workflow.
    
    Categorizes 10-minute active intervals into:
    - Deep Flow State (<= 10 switches / 10m): Immersed single-task or steady focus.
    - Active Vibe Coding / Balanced (10.1 - 35 switches / 10m, or up to 50 / 10m for AI/dev loops):
      Fast-paced AI prompting, code generation, terminal testing, and tab referencing.
    - High-Frequency Multitasking (35.1 - 50 switches / 10m): Frequent multi-app hopping without dev focus.
    - Context-Thrashing (> 50 switches / 10m, or > 35 for non-dev apps): Frantic distraction.
    """
    if not raw_blocks or total_screen_time_sec <= 0:
        return {
            "total_switches": 0,
            "app_switches": 0,
            "tab_switches": 0,
            "vibe_switches": 0,
            "switches_per_10m": 0.0,
            "level": "Insufficient data",
            "badge": "Insufficient data",
            "description": "No active screen time or switches recorded.",
            "flow_state_pct": 0.0,
            "balanced_pct": 0.0,
            "thrashing_pct": 0.0,
            "longest_flow_session": {
                "process": "None",
                "title": "None",
                "duration_seconds": 0,
                "formatted": "0m",
                "start": "",
                "end": "",
            },
            "longest_dev_session": {
                "duration_seconds": 0,
                "formatted": "0m",
                "start": "",
                "end": "",
            },
        }

    # 1. Filter out AFK and System sleep blocks
    active_blocks: List[Dict[str, Any]] = []
    for b in raw_blocks:
        proc = b.get("process", "")
        title = b.get("title", "")
        dur = b.get("duration_seconds", 0)
        is_offline = (
            proc in ("AFK", "System", "Excluded")
            or b.get("is_gap")
            or "sleep" in title.lower()
            or "away from keyboard" in title.lower()
        )
        if not is_offline and dur > 0:
            active_blocks.append(b)

    # 2. Count transitions & track vibe-coding toolchain switches
    total_switches = 0
    app_switches = 0
    tab_switches = 0
    vibe_switches = 0

    for i in range(1, len(active_blocks)):
        prev = active_blocks[i - 1]
        curr = active_blocks[i]
        p_proc = prev.get("process", "")
        p_title = prev.get("title", "")
        c_proc = curr.get("process", "")
        c_title = curr.get("title", "")

        is_switch = (c_proc != p_proc) or (c_title != p_title)
        if is_switch:
            total_switches += 1
            if c_proc != p_proc:
                app_switches += 1
            else:
                tab_switches += 1

            # Check if this switch occurred inside the dev/AI ecosystem
            if is_dev_ai_activity(p_proc, p_title) and is_dev_ai_activity(c_proc, c_title):
                vibe_switches += 1

    # 3. Switching rate per 10m (Velocity)
    active_10m_units = total_screen_time_sec / 600.0
    switches_per_10m = round(total_switches / max(1.0, active_10m_units), 1)

    # 4. Longest uninterrupted focus session in a single application
    longest_flow_dur = 0
    longest_flow_proc = "None"
    longest_flow_title = "None"
    longest_flow_start = ""
    longest_flow_end = ""

    cur_dur = 0
    cur_proc = ""
    cur_title = ""
    cur_start = ""
    cur_end = ""

    for b in raw_blocks:
        proc = b.get("process", "")
        title = b.get("title", "")
        dur = b.get("duration_seconds", 0)
        is_offline = (
            proc in ("AFK", "System", "Excluded")
            or b.get("is_gap")
            or "sleep" in title.lower()
            or "away from keyboard" in title.lower()
        )

        if is_offline or dur <= 0:
            if cur_dur > longest_flow_dur:
                longest_flow_dur = cur_dur
                longest_flow_proc = cur_proc
                longest_flow_title = cur_title
                longest_flow_start = cur_start
                longest_flow_end = cur_end
            cur_dur = 0
            cur_proc = ""
        else:
            if cur_proc and proc == cur_proc:
                cur_dur += dur
                cur_end = b.get("end", cur_end)
            else:
                if cur_dur > longest_flow_dur:
                    longest_flow_dur = cur_dur
                    longest_flow_proc = cur_proc
                    longest_flow_title = cur_title
                    longest_flow_start = cur_start
                    longest_flow_end = cur_end
                cur_dur = dur
                cur_proc = proc
                cur_title = title
                cur_start = b.get("start", "")
                cur_end = b.get("end", "")

    if cur_dur > longest_flow_dur:
        longest_flow_dur = cur_dur
        longest_flow_proc = cur_proc
        longest_flow_title = cur_title
        longest_flow_start = cur_start
        longest_flow_end = cur_end

    # 4b. Longest continuous Unified Developer / AI Session
    longest_dev_dur = 0
    longest_dev_start = ""
    longest_dev_end = ""
    cur_dev_dur = 0
    cur_dev_start = ""
    cur_dev_end = ""

    for b in raw_blocks:
        proc = b.get("process", "")
        title = b.get("title", "")
        dur = b.get("duration_seconds", 0)
        is_offline = (
            proc in ("AFK", "System", "Excluded")
            or b.get("is_gap")
            or "sleep" in title.lower()
            or "away from keyboard" in title.lower()
        )
        is_dev = is_dev_ai_activity(proc, title)

        if is_offline or not is_dev:
            # Allow brief glancing interruptions (<= 90s, like checking music or quick notes) without breaking the sprint
            if not is_offline and dur <= 90 and cur_dev_dur > 0:
                cur_dev_dur += dur
                cur_dev_end = b.get("end", cur_dev_end)
            else:
                if cur_dev_dur > longest_dev_dur:
                    longest_dev_dur = cur_dev_dur
                    longest_dev_start = cur_dev_start
                    longest_dev_end = cur_dev_end
                cur_dev_dur = 0
                cur_dev_start = ""
                cur_dev_end = ""
        else:
            if cur_dev_dur == 0:
                cur_dev_start = b.get("start", "")
            cur_dev_dur += dur
            cur_dev_end = b.get("end", "")

    if cur_dev_dur > longest_dev_dur:
        longest_dev_dur = cur_dev_dur
        longest_dev_start = cur_dev_start
        longest_dev_end = cur_dev_end

    # 5. Wall-clock 10-minute micro buckets and 30-minute macro session buckets
    bucket_switches = [0] * 144
    bucket_vibe_switches = [0] * 144
    bucket_active_sec = [0] * 144

    macro_switches = [0] * 48
    macro_vibe = [0] * 48
    macro_active_sec = [0] * 48

    for b in active_blocks:
        s_m = parse_time_to_minutes(b.get("start", "00:00"))
        dur_b = b.get("duration_seconds", 0)
        b_idx = min(143, max(0, s_m // 10))
        m_idx = min(47, max(0, s_m // 30))
        bucket_active_sec[b_idx] += dur_b
        macro_active_sec[m_idx] += dur_b

    for i in range(1, len(active_blocks)):
        prev = active_blocks[i - 1]
        curr = active_blocks[i]
        p_proc = prev.get("process", "")
        p_title = prev.get("title", "")
        c_proc = curr.get("process", "")
        c_title = curr.get("title", "")
        if (c_proc != p_proc or c_title != p_title):
            s_m = parse_time_to_minutes(curr.get("start", "00:00"))
            b_idx = min(143, max(0, s_m // 10))
            m_idx = min(47, max(0, s_m // 30))
            bucket_switches[b_idx] += 1
            macro_switches[m_idx] += 1
            if is_dev_ai_activity(p_proc, p_title) and is_dev_ai_activity(c_proc, c_title):
                bucket_vibe_switches[b_idx] += 1
                macro_vibe[m_idx] += 1

    flow_time = 0
    balanced_time = 0
    thrashing_time = 0

    for idx in range(144):
        a_sec = bucket_active_sec[idx]
        if a_sec < 30:
            continue
        # Normalize switch count to 10 minutes of active time
        norm_rate = bucket_switches[idx] * (600.0 / a_sec)
        is_vibe_bucket = (
            bucket_switches[idx] > 0
            and (bucket_vibe_switches[idx] >= bucket_switches[idx] * 0.35)
        )

        # 30-minute macro-session smoothing:
        # If the 10m micro slice had a spike (e.g. debugging/testing), check if the 30m macro arc was focused
        m_idx = idx // 3
        m_sec = macro_active_sec[m_idx]
        macro_rate = (macro_switches[m_idx] * (600.0 / m_sec)) if m_sec >= 120 else norm_rate
        is_macro_vibe = (macro_switches[m_idx] > 0 and (macro_vibe[m_idx] >= macro_switches[m_idx] * 0.30))

        if norm_rate <= 10.0:
            flow_time += a_sec
        elif norm_rate <= 35.0 or (is_vibe_bucket and norm_rate <= 50.0):
            balanced_time += a_sec
        elif (is_macro_vibe and macro_rate <= 35.0) or macro_rate <= 15.0:
            # Micro spike happened inside a focused 30-minute macro session arc (e.g. prompt -> watch AI -> test)
            balanced_time += a_sec
        else:
            thrashing_time += a_sec

    total_assessed = flow_time + balanced_time + thrashing_time
    is_vibe_dominant = (total_switches > 0 and vibe_switches >= total_switches * 0.35)

    if total_assessed > 0:
        flow_pct = round((flow_time / total_assessed) * 100.0, 1)
        bal_pct = round((balanced_time / total_assessed) * 100.0, 1)
        thrash_pct = round((thrashing_time / total_assessed) * 100.0, 1)
    else:
        flow_pct = 100.0 if switches_per_10m <= 10.0 else 0.0
        bal_pct = 100.0 if (switches_per_10m > 10.0 and (switches_per_10m <= 35.0 or (is_vibe_dominant and switches_per_10m <= 50.0))) else 0.0
        thrash_pct = 100.0 if not (switches_per_10m <= 35.0 or (is_vibe_dominant and switches_per_10m <= 50.0)) else 0.0

    # 6. Overall level classification (Vibe Coding Aware)
    if switches_per_10m <= 10.0:
        level = "Deep Flow State 🌊"
        badge = "🌊 Deep Flow"
        desc = "High cognitive immersion with minimal context-switching."
    elif switches_per_10m <= 35.0 or (is_vibe_dominant and switches_per_10m <= 50.0):
        if is_vibe_dominant:
            level = "Active Vibe Coding Flow ⚡🤖"
            badge = "⚡ Vibe Coding Flow"
            desc = "Rapid, productive toolchain iteration (IDE, AI models, terminal, localhost)."
        else:
            level = "Balanced Focus ⚖️"
            badge = "⚖️ Balanced Focus"
            desc = "Steady, focused execution with purposeful task transitions."
    elif switches_per_10m <= 38.0 and not is_vibe_dominant:
        level = "High-Frequency Multitasking 🔀"
        badge = "🔀 Multitasking"
        desc = "Frequent context-switching; attention spread across multiple windows."
    else:
        level = "High Context-Thrashing ⚡"
        badge = "⚡ Context-Thrashing"
        desc = "Severe attention fragmentation and frantic task jumping."

    longest_proc_disp = (
        longest_flow_proc[:-4]
        if longest_flow_proc.lower().endswith(".exe")
        else longest_flow_proc
    )

    # State describes the day-level switching rule; the sentence also reports
    # the measured distribution instead of asserting cognitive immersion.
    desc = f"{switches_per_10m} switches per 10 active minutes; {flow_pct}% steady blocks, {thrash_pct}% high-switching blocks."
    if thrash_pct >= 15:
        desc += " Mixed attention: consider a short single-task block."

    return {
        "total_switches": total_switches,
        "app_switches": app_switches,
        "tab_switches": tab_switches,
        "vibe_switches": vibe_switches,
        "switches_per_10m": switches_per_10m,
        "level": level,
        "badge": badge,
        "description": desc,
        "flow_state_pct": flow_pct,
        "balanced_pct": bal_pct,
        "thrashing_pct": thrash_pct,
        "longest_flow_session": {
            "process": longest_proc_disp,
            "title": longest_flow_title,
            "duration_seconds": longest_flow_dur,
            "formatted": format_duration(longest_flow_dur),
            "start": longest_flow_start,
            "end": longest_flow_end,
        },
        "longest_dev_session": {
            "duration_seconds": longest_dev_dur,
            "formatted": format_duration(longest_dev_dur),
            "start": longest_dev_start,
            "end": longest_dev_end,
        },
    }


def distill_activity_data(
    raw_data: Dict[str, Any],
    tracker_config: TrackerConfig,
) -> Dict[str, Any]:
    """Clean, gap-detect, and filter raw day data to produce an accurate digest."""
    min_dur = tracker_config.min_duration_seconds
    activities = raw_data.get("activities", {})
    total_tracked = raw_data.get("total_tracked_seconds", 0)
    afk_seconds = raw_data.get("afk_seconds", 0)
    target_date = raw_data.get("date", "Unknown Date")

    filtered_apps: Dict[str, List[Dict[str, Any]]] = {}
    app_totals: Dict[str, int] = {}
    gaming_apps: Dict[str, List[Dict[str, Any]]] = {}
    gaming_totals: Dict[str, int] = {}
    total_screen_time = 0
    total_gaming_time = 0

    for app_name, titles in activities.items():
        if app_name.lower() in ("afk", "system sleep / hibernation", "system sleep / inactive gap"):
            continue

        clean_entries = []
        app_sec = 0

        for title, dur in titles.items():
            if dur >= min_dur or is_game_activity(app_name, title):
                entry = {"title": title, "duration": dur, "formatted": format_duration(dur)}
                clean_entries.append(entry)
                app_sec += dur

        if clean_entries:
            clean_entries.sort(key=lambda x: x["duration"], reverse=True)
            filtered_apps[app_name] = clean_entries
            app_totals[app_name] = app_sec
            total_screen_time += app_sec

            # Check if gaming
            game_entries = [e for e in clean_entries if is_game_activity(app_name, e["title"])]
            if game_entries or is_game_activity(app_name, ""):
                gaming_apps[app_name] = game_entries if game_entries else clean_entries
                game_sec = sum(e["duration"] for e in gaming_apps[app_name])
                gaming_totals[app_name] = game_sec
                total_gaming_time += game_sec

    # Sort apps by total time spent descending
    sorted_apps = sorted(filtered_apps.keys(), key=lambda k: app_totals.get(k, 0), reverse=True)

    # Distill chronological timeline sessions with gap detection
    raw_blocks = raw_data.get("timeline_blocks", [])
    condensed_timeline: List[Dict[str, Any]] = []
    current_session: Optional[Dict[str, Any]] = None

    for block in raw_blocks:
        dur = block.get("duration_seconds", 0)
        proc = block.get("process", "Unknown")
        title = block.get("title", "")
        start_t = block.get("start", "")
        end_t = block.get("end", "")

        # 1. Decompose extended AFK blocks where system was mostly asleep/off
        # e.g. start=09:41, end=11:03 (82m), but dur=586s (10m)
        if proc == "AFK" and start_t and end_t and not block.get("start_utc"):
            s_min = parse_time_to_minutes(start_t)
            e_min = parse_time_to_minutes(end_t)
            span_m = compute_time_gap_minutes(s_min, e_min)
            if span_m >= 15 and dur < (span_m * 60 - 300):
                # Flush existing session
                if current_session:
                    condensed_timeline.append(current_session)
                    current_session = None

                active_idle_m = max(1, dur // 60)
                idle_end_m = s_min + active_idle_m
                idle_end_t = format_minutes_to_time(idle_end_m)

                condensed_timeline.append({
                    "start": start_t,
                    "end": idle_end_t,
                    "process": "AFK",
                    "title": "Away From Keyboard / Idle Pause",
                    "duration": dur,
                    "category": "Offline",
                })
                sleep_gap_sec = (span_m - active_idle_m) * 60
                condensed_timeline.append({
                    "start": idle_end_t,
                    "end": end_t,
                    "process": "System",
                    "title": "⏸️ System Sleep / Offline Gap",
                    "duration": sleep_gap_sec,
                    "category": "Offline",
                    "is_gap": True,
                })
                continue

        # 2. Check for wall-clock gap between previous session and current block
        if current_session and start_t:
            cur_end_m = parse_time_to_minutes(current_session["end"])
            next_start_m = parse_time_to_minutes(start_t)
            if current_session.get("end_utc") and block.get("start_utc"):
                from datetime import datetime
                gap_m = max(0,(datetime.fromisoformat(block['start_utc'])-datetime.fromisoformat(current_session['end_utc'])).total_seconds()/60)
            else:
                gap_m = compute_time_gap_minutes(cur_end_m, next_start_m)
            if gap_m >= 5:
                # Flush previous session
                if current_session["duration"] >= min_dur or current_session.get("is_game") or current_session["process"] == "AFK":
                    condensed_timeline.append(current_session)
                gap_sec = gap_m * 60
                gap_label = "Overnight Sleep / Offline Gap" if gap_sec >= 14400 else "System Sleep / Offline Gap"
                condensed_timeline.append({
                    "start": current_session["end"],
                    "end": start_t,
                    "process": "System",
                    "title": f"⏸️ {gap_label}",
                    "duration": gap_sec,
                    "category": "Offline",
                    "is_gap": True,
                })
                current_session = None

        # Filter out sub-10s momentary noise (unless it's a game)
        is_game = block.get("is_game", is_game_activity(proc, title))
        if dur < min_dur and proc != "AFK" and not is_game:
            if current_session and current_session["process"] == proc:
                current_session["end"] = end_t
                current_session["duration"] += dur
                continue
            elif dur < 10:
                continue

        # Merge contiguous activity if same process and title
        if (
            current_session
            and current_session["process"] == proc
            and (current_session["title"] == title or proc == "AFK")
        ):
            current_session["end"] = end_t
            current_session["duration"] += dur
            current_session["end_utc"] = block.get("end_utc")
        else:
            if current_session and (current_session["duration"] >= min_dur or current_session.get("is_game") or current_session["process"] == "AFK"):
                condensed_timeline.append(current_session)

            category = "Gaming" if is_game else ("Offline" if proc in ("AFK", "System") else "Work/Media")
            category = block.get('category',category)
            current_session = {
                "end_utc":block.get('end_utc'), "is_work":block.get('is_work',False),
                "start": start_t,
                "end": end_t,
                "process": proc,
                "title": title,
                "duration": dur,
                "is_game": is_game,
                "category": category,
            }

    if current_session and (current_session["duration"] >= min_dur or current_session.get("is_game") or current_session["process"] == "AFK"):
        condensed_timeline.append(current_session)

    # Extract closing productive sessions (last non-AFK, non-system blocks logged before day end)
    closing_work_sessions = []
    for s in reversed(condensed_timeline):
        if s["process"] not in ("AFK", "System") and not s.get("is_gap"):
            closing_work_sessions.append(s)
            if len(closing_work_sessions) >= 3:
                break
    closing_work_sessions.reverse()

    productive_work_seconds = max(0, total_screen_time - total_gaming_time)
    if raw_blocks and any('is_work' in b for b in raw_blocks):
        productive_work_seconds = sum(b.get('duration_seconds',0) for b in raw_blocks if b.get('is_work'))
        total_gaming_time = sum(b.get('duration_seconds',0) for b in raw_blocks if b.get('is_game'))
    fragmentation = compute_fragmentation_metrics(raw_blocks, total_screen_time)

    return {
        "date": target_date,
        "total_tracked_seconds": total_tracked,
        "total_screen_time_seconds": total_screen_time,
        "productive_work_seconds": productive_work_seconds,
        "afk_seconds": afk_seconds,
        "gaming_seconds": total_gaming_time,
        "formatted_screen_time": format_duration(total_screen_time),
        "formatted_work_time": format_duration(productive_work_seconds),
        "formatted_afk_time": format_duration(afk_seconds),
        "formatted_gaming_time": format_duration(total_gaming_time),
        "formatted_total_time": format_duration(total_tracked),
        "sorted_apps": sorted_apps,
        "app_totals": app_totals,
        "filtered_apps": filtered_apps,
        "gaming_apps": gaming_apps,
        "gaming_totals": gaming_totals,
        "timeline": condensed_timeline,
        "closing_work_sessions": closing_work_sessions,
        "fragmentation": fragmentation,
    }


def build_audit_prompt(distilled: Dict[str, Any]) -> str:
    """Construct the high-density text prompt payload for Gemini."""
    date_str = distilled["date"]
    screen_time = distilled["formatted_screen_time"]
    work_time = distilled.get("formatted_work_time", format_duration(max(0, distilled.get("total_screen_time_seconds", 0) - distilled.get("gaming_seconds", 0))))
    afk_time = distilled["formatted_afk_time"]
    total_time = distilled["formatted_total_time"]
    gaming_time = distilled.get("formatted_gaming_time", "0m")

    lines = [
        f"You are the Silent AI Daily Auditor, an elite executive focus and productivity coach.",
        f"Below is the complete, high-signal, offline-tracked activity digest for the entire day: {date_str}.",
        "",
        f"=== OVERVIEW ===",
        f"- Date: {date_str}",
        f"- Total Active Screen Span Logged: {screen_time}",
        f"- Dedicated Productive Work Span: {work_time}",
        f"- Gaming & Interactive Recreation Time: {gaming_time}",
        f"- Away From Keyboard (AFK / Screen Breaks): {afk_time}",
        "",
    ]

    # Dedicated cognitive flow & attention fragmentation metrics
    frag = distilled.get("fragmentation", {})
    if frag and distilled.get("total_screen_time_seconds", 0) > 0:
        l_sess = frag.get("longest_flow_session", {})
        l_fmt = l_sess.get("formatted", "0m")
        l_proc = l_sess.get("process", "None")
        l_title = l_sess.get("title", "None")
        if len(l_title) > 60:
            l_title = l_title[:57] + "..."

        lines.append("=== ⚡ COGNITIVE FLOW & ATTENTION FRAGMENTATION ===")
        lines.append(f"- Attention State: {frag.get('level', 'N/A')}")
        lines.append(f"- Switching Velocity: {frag.get('switches_per_10m', 0)} window switches / 10 active minutes")
        lines.append(f"- Total Transitions: {frag.get('total_switches', 0)} switches ({frag.get('app_switches', 0)} app switches, {frag.get('tab_switches', 0)} tab glances)")
        lines.append(f"- Cognitive Flow Distribution: {frag.get('flow_state_pct', 0)}% Deep Flow 🌊 │ {frag.get('balanced_pct', 0)}% Balanced ⚖️ │ {frag.get('thrashing_pct', 0)}% Thrashing ⚡")
        lines.append(f"- Longest Unbroken Flow Block: {l_fmt} ({l_proc}: \"{l_title}\")")
        lines.append(f"- Behavioral Summary: {frag.get('description', '')}")
        lines.append("")

    # Dedicated morning launchpad closing work context
    if distilled.get("closing_work_sessions"):
        lines.append("=== 🚀 CLOSING WORK SESSIONS (MORNING LAUNCHPAD CONTEXT) ===")
        lines.append("These were the final active tasks or files worked on before day end:")
        for cw in distilled["closing_work_sessions"]:
            dur_fmt = format_duration(cw["duration"])
            lines.append(f"  - [{cw['start']} - {cw['end']}] ({dur_fmt}) {cw['process']}: {cw['title']}")
        lines.append("")

    # Dedicated gaming highlight section in prompt
    if distilled.get("gaming_apps"):
        lines.append("=== 🎮 DETECTED GAMING & RECREATIONAL ACTIVITY (MANDATORY GAMING LOG) ===")
        lines.append("IMPORTANT: These are VIDEO GAMES. Do NOT classify them as Deep Work or Software Engineering!")
        for g_app, g_items in distilled["gaming_apps"].items():
            g_tot = distilled["gaming_totals"].get(g_app, 0)
            lines.append(f"  • {g_app} (Total: {format_duration(g_tot)})")
            for item in g_items:
                lines.append(f"      - {item['formatted']}: \"{item['title']}\"")
        lines.append("")

    lines.append("=== DETAILED TIME TALLY BY APPLICATION & WINDOW TITLE ===")
    for app in distilled["sorted_apps"]:
        app_total_sec = distilled["app_totals"][app]
        app_fmt = format_duration(app_total_sec)
        badge = " [🎮 Game]" if is_game_activity(app, "") else ""
        lines.append(f"\n[Application: {app}{badge}] (Total: {app_fmt})")
        for item in distilled["filtered_apps"][app]:
            lines.append(f"  - {item['formatted']}: \"{item['title']}\"")

    lines.append("\n=== CHRONOLOGICAL SESSION FLOW (Daily Routine Timeline with Exact Times & Gaps) ===")
    for sess in distilled["timeline"][:300]:
        dur_fmt = format_duration(sess["duration"])
        proc = sess["process"]
        title = sess["title"]
        badge = " [🎮 Game]" if sess.get("is_game") else (" [⏸️ Offline Gap]" if sess.get("is_gap") else "")
        lines.append(f"  [{sess['start']} - {sess['end']}] ({dur_fmt}){badge} {proc}: {title}")

    lines.extend(
        [
            "",
            "=== YOUR MISSION ===",
            "You are the user's Elite Personal Biographer, Daily Chronicler, and Executive Focus Coach.",
            "This report is a comprehensive, deeply detailed Daily Journal of the user's entire day's routine, activities, media, gaming, research, offline breaks, and creative output.",
            "Document the whole day with rich detail, narrative flair, and analytical clarity in clean GitHub Flavored Markdown.",
            "",
            "=== CRITICAL REQUIREMENTS & RULES ===",
            "1. GAMES ARE NEVER DEEP WORK: Video games (e.g., Factorio, Mortal Kombat, Steam games, repacks, emulators) MUST NEVER be classified as 'Deep Work & Code'! They belong strictly under 'Gaming & Interactive Play' (Row 2 in table, and Section 6).",
            "2. PRESERVE EXACT TIMESTAMPS: Always display exact timestamps [HH:MM - HH:MM] for every session, video, game, work block, and break.",
            "3. RESPECT OFFLINE GAPS: If the timeline indicates an 'Offline / Sleep Gap' (e.g. system power-off or sleep), DO NOT hallucinate that preceding activities (like browsing or Wikipedia) continued across the gap. Explicitly report that the system was offline or resting during those hours.",
            "4. GRANULAR CHRONOLOGY: Section 4 MUST be a comprehensive, step-by-step chronological itinerary covering EVERY distinct phase and session across the day from start to finish. DO NOT compress the day into just 3 broad bullets!",
            "5. EVALUATE ATTENTION FRAGMENTATION & FLOW: Factually evaluate cognitive continuity using the 'COGNITIVE FLOW & ATTENTION FRAGMENTATION' metrics in Section 2 (Focus Score) and Section 9 (Attention Leaks). If context-switching is high (Context-Thrashing ⚡), note the cognitive friction and task-jumping. If switching velocity is low (Deep Flow 🌊), commend the unbroken focus and sustained immersion.",
            "",
            "Categorize all activities accurately across their whole routine:",
            "  - Deep Work & Code: Programming, writing, terminal operations, Antigravity IDE, architecture, software building.",
            "  - Gaming & Interactive Play: Video games (Factorio, Steam, Mortal Kombat, etc.), gaming downloads/setups, mods.",
            "  - Skill Acquisition & Learning: Technical tutorials, documentation, courses, Stack Overflow, GitHub.",
            "  - Leisure, Media & Entertainment: YouTube videos (vlogs, comedy, music), streaming platforms (NetMirror), movies, Wikipedia deep dives, social feeds.",
            "  - Communication & Social: Messaging, Discord, Slack, email, community interactions.",
            "  - Offline Life, Sleep & Breaks: Overnight sleep, system power-off periods, meals, coffee breaks, screen-free rest.",
            "",
            "Generate the report using EXACTLY this rich markdown layout:",
            "",
            f"# 📔 Daily Chronicle & Executive Audit: {date_str}",
            "",
            "## 1. 🌅 Day Story & Narrative Overview",
            "*A rich 2-3 paragraph executive summary telling the complete narrative of the user's day: how it began, the games played and creative exploration, technical engineering highlights, media enjoyed, offline rest gaps, and how the day concluded.*",
            "",
            "## 2. 📊 Focus & Energy Score: [Score between 1.0 and 10.0]/10",
            "*Provide an objective evaluation of today's discipline, creative throughput, and balance between deep focus, gaming/intentional leisure, and rest.*",
            "",
            "## 3. ⏱️ Holistic Routine & Time Breakdown",
            "| Routine Category | Duration | Percentage | Summary / Highlights |",
            "| :--- | :--- | :--- | :--- |",
            "| **💻 Deep Work & Code** | Xh Ym | Z% | Specific software projects, IDE files & terminal |",
            "| **🎮 Gaming & Interactive Play** | Xh Ym | Z% | Factorio, Steam, gaming sessions & setups |",
            "| **🎓 Skill Acquisition & Learning** | Xh Ym | Z% | Tech researched, documentation & tutorials |",
            "| **🎬 Leisure, Media & Streaming** | Xh Ym | Z% | YouTube, movies, feeds, Wikipedia deep dives |",
            "| **💬 Communication & Social** | Xh Ym | Z% | Discord, email, messaging |",
            "| **💤 Offline Life, Sleep & Breaks** | Xh Ym | Z% | Overnight sleep, power-off gaps, AFK pauses |",
            "",
            "## 4. 🕒 Chronological Daily Routine & Flow (Exact Times & Session Sequence)",
            "*Provide a comprehensive, chronological sequence of EVERY distinct session across the day. Walk through the day phase by phase:*",
            "- **[HH:MM - HH:MM] (Duration)** [Emoji Badge + Category]: [Rich description of activity, software/game/video engaged with, and context]",
            "*(For offline or sleep gaps, explicitly state: e.g. `[11:29 - 12:31] (1h 2m) ⏸️ System Offline / Power-Off Gap`)*",
            "",
            "## 5. 🎬 Media & Video Journal (YouTube & Streaming Breakdown)",
            "*(Identify and catalog all streaming/video titles from the log. Explicitly include the EXACT TIME RANGE [HH:MM - HH:MM] when each video was watched. Distinguish educational study from leisure)*",
            "| Time Range | Video / Media Title | Duration | Type | Key Subject / Summary & Takeaway |",
            "| :--- | :--- | :--- | :--- | :--- |",
            "| [HH:MM - HH:MM] | *[Exact or clean title]* | Xm | 🎓 Educational / 🎮 Leisure / 🎵 Music | *[What it covered or what was learned]* |",
            "*(If no media was logged, state: 'No streaming media logged today.')*",
            "",
            "## 6. 🎮 Gaming, Interactive Play & Virtual Worlds",
            "*(Dedicated deep dive into video games played, game downloads, or game strategy study with exact timestamps)*",
            "- **[Game Title]** ([HH:MM - HH:MM], Duration Xm): [Detailed account of gameplay, mechanics/logistics engaged with, or game repack/download setup]",
            "*(If no games were logged, state: 'No gaming sessions logged today.')*",
            "",
            "## 7. 💻 Software Engineering, Code & Professional Projects",
            "*(Granular breakdown of specific projects, code files edited in Antigravity IDE / VS Code, and terminal operations with exact timestamps)*",
            "- **[Project / Repository / File]** ([HH:MM - HH:MM]): [Exact files worked on, duration, and what was developed or solved]",
            "",
            "## 8. 📚 Research, Ideas & Knowledge Exploration",
            "*(Detailed notes on documentation, articles, AI leaderboards, Wikipedia deep dives, or technical problems investigated)*",
            "- **[Topic / Technology]** ([HH:MM - HH:MM]): [Insights gathered, solutions discovered, or questions explored]",
            "",
            "## 9. 🧭 The Coach & Biographer's Daily Reflections",
            "- **🌟 Daily Wins & Highlights**: [Key achievements and strong habits demonstrated today]",
            "- **⚠️ Attention & Energy Leaks**: [Where friction, fatigue, or rabbit holes occurred]",
            "- **💡 Actionable Idea for Tomorrow's Routine**: [1 practical directive to kick off tomorrow smoothly]",
            "- **🚀 Tomorrow Morning Launchpad (3 Concrete Next Steps)**: [Based directly on the closing work sessions above, provide exactly 3 low-friction, immediate first steps to execute tomorrow morning to eliminate startup paralysis]",
        ]
    )

    return "\n".join(lines)
