"""Shared clipping/aggregation semantics for date, range, app and category scope."""
from collections import defaultdict
from datetime import datetime, timezone
from core.sessions import normalize_intervals
from core.classification import categorize_activity


def scope_data(data, *, cutoff_hour=4, start=None, end=None, category=None, app=None):
    if not any((start, end, category, app)):
        return data
    left = datetime.fromisoformat(start).astimezone(timezone.utc) if start else None
    right = datetime.fromisoformat(end).astimezone(timezone.utc) if end else None
    result, activities = [], defaultdict(lambda: defaultdict(int))
    total, afk = 0, 0
    for interval in normalize_intervals(data.get("timeline_blocks", []), data["date"], cutoff_hour):
        process, title = interval.get("process", ""), interval.get("title", "")
        selected_category = interval.get("category") or categorize_activity(process, title)
        if category and selected_category != category:
            continue
        if app and process.removesuffix(".exe").casefold() != app.removesuffix(".exe").casefold():
            continue
        a, b = interval["start_dt"], interval["end_dt"]
        clipped_a, clipped_b = max(a,left) if left else a, min(b,right) if right else b
        if clipped_b <= clipped_a:
            continue
        fraction = (clipped_b-clipped_a).total_seconds()/(b-a).total_seconds()
        seconds = round(interval["duration_seconds"]*fraction)
        if seconds <= 0:
            continue
        interval = {k:v for k,v in interval.items() if k not in ("start_dt", "end_dt")}
        interval.update(start=clipped_a.astimezone().strftime("%H:%M"),end=clipped_b.astimezone().strftime("%H:%M"),
                        start_utc=clipped_a.isoformat(),end_utc=clipped_b.isoformat(),duration_seconds=seconds,
                        category=selected_category)
        result.append(interval)
        if interval["state"] in ("active", "afk"):
            total += seconds
            afk += seconds if interval["state"] == "afk" else 0
            activities[process][title] += seconds
    return {**data, "timeline_blocks":result, "activities":dict(activities),
            "total_tracked_seconds":total, "afk_seconds":afk}
