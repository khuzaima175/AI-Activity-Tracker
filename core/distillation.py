"""Tier 2: Data Distillation and Prompt Construction.

Purges micro-switches (<min_duration_seconds), deduplicates noise, aggregates
activities by application and duration, compresses the timeline into chronological
work sessions, and formats a clean, token-efficient payload for Gemini.
"""

from typing import Any, Dict, List
from core.config import TrackerConfig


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


def distill_activity_data(
    raw_data: Dict[str, Any],
    tracker_config: TrackerConfig,
) -> Dict[str, Any]:
    """Clean and filter raw day data to produce a distilled digest."""
    min_dur = tracker_config.min_duration_seconds
    activities = raw_data.get("activities", {})
    total_tracked = raw_data.get("total_tracked_seconds", 0)
    afk_seconds = raw_data.get("afk_seconds", 0)
    target_date = raw_data.get("date", "Unknown Date")

    filtered_apps: Dict[str, List[Dict[str, Any]]] = {}
    app_totals: Dict[str, int] = {}
    total_screen_time = 0

    for app_name, titles in activities.items():
        if app_name.lower() in ("afk", "system sleep / hibernation"):
            continue

        clean_entries = []
        app_sec = 0

        for title, dur in titles.items():
            if dur >= min_dur:
                clean_entries.append({"title": title, "duration": dur, "formatted": format_duration(dur)})
                app_sec += dur

        if clean_entries:
            # Sort windows by duration descending
            clean_entries.sort(key=lambda x: x["duration"], reverse=True)
            filtered_apps[app_name] = clean_entries
            app_totals[app_name] = app_sec
            total_screen_time += app_sec

    # Sort apps by total time spent descending
    sorted_apps = sorted(filtered_apps.keys(), key=lambda k: app_totals.get(k, 0), reverse=True)

    # Distill chronological timeline sessions
    timeline_blocks = raw_data.get("timeline_blocks", [])
    condensed_timeline = []
    current_session = None

    for block in timeline_blocks:
        dur = block.get("duration_seconds", 0)
        proc = block.get("process", "Unknown")
        title = block.get("title", "")
        start_t = block.get("start", "")
        end_t = block.get("end", "")

        if dur < min_dur and proc != "AFK":
            # Check if this can extend the current session if it's the same process
            if current_session and current_session["process"] == proc:
                current_session["end"] = end_t
                current_session["duration"] += dur
                continue
            elif dur < 10:  # Skip momentary sub-10s noise
                continue

        if (
            current_session
            and current_session["process"] == proc
            and (current_session["title"] == title or proc == "AFK")
        ):
            current_session["end"] = end_t
            current_session["duration"] += dur
        else:
            if current_session and current_session["duration"] >= min_dur:
                condensed_timeline.append(current_session)
            current_session = {
                "start": start_t,
                "end": end_t,
                "process": proc,
                "title": title,
                "duration": dur,
            }

    if current_session and current_session["duration"] >= min_dur:
        condensed_timeline.append(current_session)

    return {
        "date": target_date,
        "total_tracked_seconds": total_tracked,
        "total_screen_time_seconds": total_screen_time,
        "afk_seconds": afk_seconds,
        "formatted_screen_time": format_duration(total_screen_time),
        "formatted_afk_time": format_duration(afk_seconds),
        "formatted_total_time": format_duration(total_tracked),
        "sorted_apps": sorted_apps,
        "app_totals": app_totals,
        "filtered_apps": filtered_apps,
        "timeline": condensed_timeline,
    }


def build_audit_prompt(distilled: Dict[str, Any]) -> str:
    """Construct the high-density text prompt payload for Gemini."""
    date_str = distilled["date"]
    screen_time = distilled["formatted_screen_time"]
    afk_time = distilled["formatted_afk_time"]
    total_time = distilled["formatted_total_time"]

    lines = [
        f"You are the Silent AI Daily Auditor, an elite executive focus and productivity coach.",
        f"Below is the complete, high-signal, offline-tracked activity digest for the entire day: {date_str}.",
        "",
        f"=== OVERVIEW ===",
        f"- Date: {date_str}",
        f"- Total Day Span Logged: {total_time}",
        f"- Active Screen Work Time: {screen_time}",
        f"- Away From Keyboard (AFK / Breaks / Rest): {afk_time}",
        "",
        "=== DETAILED TIME TALLY BY APPLICATION & WINDOW TITLE ===",
    ]

    for app in distilled["sorted_apps"]:
        app_total_sec = distilled["app_totals"][app]
        app_fmt = format_duration(app_total_sec)
        lines.append(f"\n[Application: {app}] (Total: {app_fmt})")
        for item in distilled["filtered_apps"][app]:
            lines.append(f"  - {item['formatted']}: \"{item['title']}\"")

    lines.append("\n=== CHRONOLOGICAL SESSION FLOW (Daily Routine Timeline with Exact Times) ===")
    # Include full chronological day sessions (up to 300 to preserve full morning-to-night coverage)
    for sess in distilled["timeline"][:300]:
        dur_fmt = format_duration(sess["duration"])
        proc = sess["process"]
        title = sess["title"]
        lines.append(f"  [{sess['start']} - {sess['end']}] ({dur_fmt}) {proc}: {title}")

    lines.extend(
        [
            "",
            "=== YOUR MISSION ===",
            "You are the user's Elite Personal Biographer, Daily Chronicler, and Executive Focus Coach.",
            "This report is NOT just a narrow work log—it is a comprehensive, deeply detailed Daily Journal of the user's entire day's routine, activities, media, research, offline breaks, and creative output.",
            "Document the whole day with rich detail, narrative flair, and analytical clarity in clean GitHub Flavored Markdown.",
            "IMPORTANT: Always preserve and display EXACT timestamps [HH:MM - HH:MM] for activities, video watches, work blocks, and breaks.",
            "",
            "Categorize all activities accurately across their whole routine:",
            "  - Deep Work: Coding, writing, terminal operations, architecture, project building.",
            "  - Skill Acquisition & Learning: Technical tutorials, documentation, courses, Stack Overflow, GitHub.",
            "  - Leisure, Media & Entertainment: YouTube videos (vlogs, gaming, music, memes), streaming, social feeds, gaming.",
            "  - Communication & Social: Messaging, Discord, Slack, email, community interactions.",
            "  - Offline / AFK: Meals, coffee breaks, gym/walks, screen-free rest periods.",
            "",
            "Generate the report using EXACTLY this rich markdown layout:",
            "",
            f"# 📔 Daily Chronicle & Executive Audit: {date_str}",
            "",
            "## 1. 🌅 Day Story & Narrative Overview",
            "*A rich 2-3 paragraph executive summary telling the complete narrative of the user's day: how it began, the key projects and learning highlights, the media and entertainment enjoyed, the daily rhythm and routine with exact time frames, and how the day concluded.*",
            "",
            "## 2. 📊 Focus & Energy Score: [Score between 1.0 and 10.0]/10",
            "*Provide an objective evaluation of today's discipline, creative output, and balance between deep focus and intentional leisure.*",
            "",
            "## 3. ⏱️ Holistic Routine & Time Breakdown",
            "| Routine Category | Duration | Percentage | Summary / Highlights |",
            "| :--- | :--- | :--- | :--- |",
            "| **Deep Work & Engineering** | Xh Ym | Z% | Specific projects & files |",
            "| **Skill Acquisition & Docs** | Xh Ym | Z% | Tech researched & educational videos |",
            "| **Leisure, Media & Entertainment** | Xh Ym | Z% | YouTube, gaming, feeds |",
            "| **Communication & Community** | Xh Ym | Z% | Discord, chat, collaboration |",
            "| **Offline Life / AFK Breaks** | Xh Ym | Z% | Screen breaks, meals & rest |",
            "",
            "## 4. 🕒 Chronological Daily Routine & Flow (Exact Times)",
            "*Break down the day into distinct chronological phases with exact time ranges [HH:MM - HH:MM] based on the timeline blocks:*",
            "- **🌅 Morning Session ([HH:MM - HH:MM])**: [When the day started, initial momentum, first focus blocks or browsing]",
            "- **☀️ Midday & Afternoon Focus ([HH:MM - HH:MM])**: [Core work blocks, projects tackled, problem-solving sprints, breaks]",
            "- **🌇 Evening & Wind-Down ([HH:MM - HH:MM])**: [Late research, leisure media, comedy/videos watched, relaxing, wrap-up]",
            "",
            "## 5. 🎬 Media & Video Journal (YouTube & Streaming Breakdown)",
            "*(Identify and catalog all streaming/video titles from the log. Explicitly include the EXACT TIME RANGE [HH:MM - HH:MM] when each video was watched. Distinguish educational study from leisure)*",
            "| Time Range | Video / Media Title | Duration | Type | Key Subject / Summary & Takeaway |",
            "| :--- | :--- | :--- | :--- | :--- |",
            "| [HH:MM - HH:MM] | *[Exact or clean title]* | Xm | 🎓 Educational / 🎮 Leisure / 🎵 Music | *[What it covered or what was learned]* |",
            "*(If no media was logged, state: 'No streaming media logged today.')*",
            "",
            "## 6. 💻 Projects, Code & Tasks Deep Dive",
            "*Granular breakdown of specific projects, code files edited (e.g. in VS Code / Antigravity IDE), and terminal operations with exact timestamps:*",
            "- **[Project / Repository / File]** ([HH:MM - HH:MM]): [Exact files worked on, duration, and what was developed or solved]",
            "",
            "## 7. 📚 Research, Ideas & Knowledge Exploration",
            "*Detailed notes on documentation, articles, search queries, or technical problems investigated:*",
            "- **[Topic / Technology]** ([HH:MM - HH:MM]): [Insights gathered, solutions discovered, or questions explored]",
            "",
            "## 8. 🧭 The Coach & Biographer's Daily Reflections",
            "- **🌟 Daily Wins & Highlights**: [Key achievements and strong habits demonstrated today]",
            "- **⚠️ Attention & Energy Leaks**: [Where friction, fatigue, or rabbit holes occurred]",
            "- **💡 Actionable Idea for Tomorrow's Routine**: [1 practical directive to kick off tomorrow smoothly]",
        ]
    )

    return "\n".join(lines)
