"""Synthetic demo dataset so the dashboard can be explored without real tracking.

Everything here is fabricated with a fixed random seed. Nothing is read from or
written to the real ``data/`` or ``daily_logs/`` folders: output goes to
``data/demo/`` (git-ignored) and the tracker never starts in demo mode.
"""
from __future__ import annotations

import json
import random
import uuid
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

from core.config import AppConfig, PROJECT_ROOT
from core.storage import get_logical_date

DEMO_DIR = PROJECT_ROOT / "data" / "demo"
DEMO_PORT = 8421
DAYS = 7

# (process, title choices, weight-ish typical minutes)
WORK = [
    ("Code.exe", ["tracker/core/sessions.py - Visual Studio Code", "dashboard.css - Visual Studio Code",
                  "test_sessions.py - Visual Studio Code"]),
    ("WindowsTerminal.exe", ["pytest - Windows Terminal", "git log - Windows Terminal"]),
    ("chrome.exe", ["FastAPI Documentation - Google Chrome", "SQLite WAL mode - Stack Overflow - Google Chrome",
                    "Pull request #42 - GitHub - Google Chrome"]),
]
LEARN = [
    ("chrome.exe", ["Python asyncio Tutorial - YouTube - Google Chrome", "Designing Data-Intensive Apps - Google Chrome"]),
    ("Notion.exe", ["Study Notes - Notion"]),
]
COMMS = [
    ("Slack.exe", ["#general - Slack"]),
    ("WhatsApp.exe", ["WhatsApp"]),
]
MEDIA = [
    ("chrome.exe", ["Lo-fi Beats Mix - YouTube - Google Chrome", "Movie Trailer Breakdown - YouTube - Google Chrome"]),
    ("vlc.exe", ["Sci-Fi Movie Night - VLC media player"]),
    ("Spotify.exe", ["Spotify"]),
]
GAMING = [("RobloxPlayerBeta.exe", ["Roblox"]), ("chess.exe", ["Chess Puzzles"])]

REPORT = """# 📔 Daily Chronicle & Executive Audit: {date}

> Sample report generated for demo mode. No real activity was recorded.

## 1. 🌅 Day Story & Narrative Overview
A {mood} day. Work started around {start} with a long editor-and-terminal stretch, followed by a learning block and a lighter, media-heavy evening. Window switching stayed moderate, with one clear deep-focus run.

## 2. 📊 Focus & Energy Score: {score}/10
*Solid engagement with a clear deep-work window and sensible breaks.*

## 3. ⏱️ Holistic Routine & Time Breakdown
| Routine Category | Duration | Percentage | Summary / Highlights |
| :--- | :--- | :--- | :--- |
| **💻 Deep Work & Code** | {work} | {work_pct}% | Editor, terminal and documentation. |
| **🎓 Skill Acquisition & Learning** | {learn} | {learn_pct}% | Tutorials and notes. |
| **🎬 Leisure, Media & Streaming** | {media} | {media_pct}% | Music and video. |
| **💬 Communication & Social** | {comms} | {comms_pct}% | Chat. |

## 4. 💡 Coaching
- Protect the morning block; it produced the longest uninterrupted focus.
- Batch chat checks to reduce context switching.
"""


def _hm(seconds: int) -> str:
    return f"{seconds // 3600}h {seconds % 3600 // 60}m"


def _build_day(day: datetime, rng: random.Random, end_at: datetime | None) -> Tuple[Dict[str, Any], Dict[str, int]]:
    """Build one synthetic day starting ~09:00 local; stop at ``end_at`` if given."""
    cursor = day.replace(hour=9, minute=rng.randint(0, 40), second=0, microsecond=0)
    finish = day.replace(hour=23, minute=0, second=0, microsecond=0)
    if end_at is not None:
        finish = min(finish, end_at)

    # Rough shape of a day: work, learn, break, work, comms, media, gaming.
    plan = [("work", 4), ("learn", 2), ("afk", 1), ("work", 4), ("comms", 1), ("afk", 1),
            ("media", 3), ("gaming", 1), ("media", 2)]
    pools = {"work": WORK, "learn": LEARN, "comms": COMMS, "media": MEDIA, "gaming": GAMING}
    blocks: List[Dict[str, Any]] = []
    activities: Dict[str, Dict[str, int]] = {}
    afk_seconds = 0
    total = 0

    for kind, chunks in plan:
        for _ in range(chunks):
            if cursor >= finish:
                break
            minutes = rng.randint(6, 22) if kind not in ("afk", "comms") else rng.randint(3, 12)
            end = min(cursor + timedelta(minutes=minutes), finish)
            secs = int((end - cursor).total_seconds())
            if kind == "afk":
                process, title, state = "AFK", "Away From Keyboard / Idle", "afk"
                afk_seconds += secs
            else:
                process, titles = rng.choice(pools[kind])
                title, state = rng.choice(titles), "active"
            blocks.append(_block(cursor, end, process, title, secs, state))
            activities.setdefault(process, {})
            activities[process][title] = activities[process].get(title, 0) + secs
            total += secs
            cursor = end + timedelta(seconds=rng.randint(0, 20))
        if cursor >= finish:
            break

    date_str = get_logical_date(day, 4)
    last = (blocks[-1]["end_utc"] if blocks else datetime.now(timezone.utc).isoformat())
    data = {
        "date": date_str,
        "created_at": day.replace(hour=9, minute=0).isoformat(),
        "last_updated": cursor.replace(tzinfo=None).isoformat(),
        "last_updated_utc": last,
        "total_tracked_seconds": total,
        "afk_seconds": afk_seconds,
        "activities": activities,
        "timeline_blocks": blocks,
        "power_events": [],
        "audited": end_at is None,
    }
    if end_at is None:
        data["audited_tracked_seconds"] = total
    return data, {"total": total}


def _block(start: datetime, end: datetime, process: str, title: str, secs: int, state: str) -> Dict[str, Any]:
    s = start.astimezone(timezone.utc)
    e = end.astimezone(timezone.utc)
    block = {
        "start": start.strftime("%H:%M"), "end": end.strftime("%H:%M"),
        "process": process, "title": title, "duration_seconds": secs,
        "id": uuid.uuid4().hex, "start_utc": s.isoformat(), "end_utc": e.isoformat(), "state": state,
    }
    if state == "active":
        block["end_is_precise"] = True
    return block


def _report(data: Dict[str, Any], rng: random.Random) -> str:
    cats = {"work": 0, "learn": 0, "media": 0, "comms": 0}
    names = {"Code.exe": "work", "WindowsTerminal.exe": "work", "Notion.exe": "learn", "Slack.exe": "comms",
             "WhatsApp.exe": "comms", "vlc.exe": "media", "Spotify.exe": "media"}
    for proc, titles in data["activities"].items():
        cat = names.get(proc)
        for title, secs in titles.items():
            c = cat or ("learn" if ("Tutorial" in title or "Data-Intensive" in title)
                        else "media" if ("YouTube" in title and "Tutorial" not in title) else "work")
            cats[c] += secs
    total = max(1, sum(cats.values()))
    pct = {k: round(v * 100 / total, 1) for k, v in cats.items()}
    return REPORT.format(
        date=data["date"], mood=rng.choice(["productive", "steady", "balanced"]),
        start=data["timeline_blocks"][0]["start"], score=round(rng.uniform(6.4, 8.6), 1),
        work=_hm(cats["work"]), work_pct=pct["work"], learn=_hm(cats["learn"]), learn_pct=pct["learn"],
        media=_hm(cats["media"]), media_pct=pct["media"], comms=_hm(cats["comms"]), comms_pct=pct["comms"],
    )


def generate_demo_data(cutoff_hour: int = 4) -> Path:
    """(Re)create the synthetic dataset under data/demo and return its folder."""
    import shutil
    if DEMO_DIR.exists():
        shutil.rmtree(DEMO_DIR)
    (DEMO_DIR / "archive").mkdir(parents=True)
    (DEMO_DIR / "reports").mkdir()

    rng = random.Random(1234)
    now = datetime.now().astimezone()
    for offset in range(DAYS - 1, -1, -1):
        day = now - timedelta(days=offset)
        is_today = offset == 0
        end_at = now - timedelta(minutes=1) if is_today else None
        if is_today and now.hour < 10:
            # Too early in the morning for a meaningful "today": use an earlier end point.
            end_at = day.replace(hour=10, minute=30)
        data, _ = _build_day(day, rng, end_at)
        if not data["timeline_blocks"]:
            continue
        date_str = data["date"]
        target = DEMO_DIR / "temp_today.json" if is_today else DEMO_DIR / "archive" / f"activity_{date_str}.json"
        target.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        if not is_today:
            (DEMO_DIR / "reports" / f"report_{date_str}.md").write_text(_report(data, rng), encoding="utf-8")
    return DEMO_DIR


def apply_demo_config(config: AppConfig) -> AppConfig:
    """Return a config whose storage points at the demo folder and web port is the demo port."""
    storage = replace(
        config.storage,
        temp_file_path=DEMO_DIR / "temp_today.json",
        reports_folder=DEMO_DIR / "reports",
        archive_folder=DEMO_DIR / "archive",
    )
    web = replace(
        config.web, port=DEMO_PORT, access_token="",
        cors_origins=[f"http://127.0.0.1:{DEMO_PORT}", f"http://localhost:{DEMO_PORT}"],
    )
    # Demo must never call an external service or deliver anything.
    return replace(
        config, storage=storage, web=web,
        ai=replace(config.ai, api_key=None),
        delivery=type(config.delivery)(),
        supabase=type(config.supabase)(),
    )
