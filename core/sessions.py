"""Pure session inference from observed intervals, independent of OS uptime."""

from datetime import datetime, timedelta, timezone
from collections import defaultdict


def normalize_intervals(blocks, logical_date, cutoff_hour=4):
    """Normalize UTC intervals or approximate legacy HH:MM blocks.

    Legacy blocks have minute precision and sometimes identical endpoints. Their
    recorded duration is retained; legacy time-of-day is anchored to logical date.
    """
    normalized = []
    anchor = datetime.fromisoformat(logical_date)
    previous_start = None
    for index, block in enumerate(blocks):
        duration = max(0, int(block.get("duration_seconds", 0)))
        if not duration:
            continue
        precise = bool(block.get("start_utc") and block.get("end_utc"))
        try:
            if precise:
                start = datetime.fromisoformat(block["start_utc"])
                end = datetime.fromisoformat(block["end_utc"])
                if start.tzinfo is None or end.tzinfo is None:
                    raise ValueError("UTC interval requires an offset")
                start, end = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
            else:
                hour, minute = map(int, block.get("start", "00:00").split(":")[:2])
                start = anchor + timedelta(days=hour < cutoff_hour, hours=hour, minutes=minute)
                start = start.astimezone(timezone.utc)
                if previous_start and start < previous_start and (previous_start-start).total_seconds() > 43200:
                    start += timedelta(days=1)
                end = start + timedelta(seconds=duration)
            if end <= start:
                continue
        except (ValueError, TypeError, KeyError):
            continue
        previous_start = start
        proc = block.get("process", "Unknown")
        title = block.get("title", "").lower()
        state = block.get("state") or (
            "offline" if proc == "System" or "sleep" in title or block.get("is_gap") else
            "afk" if proc == "AFK" else "excluded" if proc == "Excluded" else "active"
        )
        normalized.append({**block, "id": block.get("id", f"legacy-{index}"),
                           "start_dt": start, "end_dt": end, "state": state,
                           "duration_seconds": duration, "approximate": not precise or block.get('approximate',False),
                           "end_is_precise": precise and block.get('end_is_precise',True)})
    return sorted(normalized, key=lambda b: (b["start_dt"], b["end_dt"]))


def compute_sessions(timeline_blocks, gap_minutes=15, *, logical_date="1970-01-01", cutoff_hour=4,
                     as_of=None, is_live=False, power_events=None):
    """Split on offline/unobserved gaps strictly greater than gap_minutes.

    AFK and excluded intervals preserve continuity. Gaming is a subset of active.
    Open means recently observed, never proven boot/wake or screen-on status.
    """
    if gap_minutes <= 0:
        raise ValueError("gap_minutes must be positive")
    from core.distillation import is_game_activity
    intervals = normalize_intervals(timeline_blocks, logical_date, cutoff_hour)
    sessions, current = [], None
    offline = []
    boundaries = []
    for event in power_events or []:
        try:
            stamp = datetime.fromisoformat(event['timestamp_utc'])
            if stamp.tzinfo is not None and event.get('kind') in ('suspend','resume','shutdown','logoff'):
                boundaries.append((stamp.astimezone(timezone.utc),event['kind']))
        except (KeyError,TypeError,ValueError):
            continue
    boundaries = sorted(set(boundaries))
    for block in intervals:
        if block["state"] == "offline":
            offline.append(block)
            continue
        start, end = block["start_dt"], block["end_dt"]
        boundary_between = current and any(current['start_dt'] < stamp <= start and stamp >= current['end_dt'] for stamp,kind in boundaries)
        if current is None or boundary_between or (start-current["end_dt"]).total_seconds() > gap_minutes*60:
            if current:
                current['end_reason'] = 'offline'
            current = {"id": block["id"], "start_dt": start, "end_dt": end,
                       "active_seconds": 0, "afk_seconds": 0, "gaming_seconds": 0,
                       "excluded_seconds": 0, "approximate": block["approximate"], "apps": defaultdict(int)}
            current["end_precise"] = block["end_is_precise"]
            current['end_reason'] = None
            current['logical_date'] = block.get('logical_date',logical_date)
            sessions.append(current)
        # Clip overlap so repeated observations cannot double-count duration.
        uncovered_start = max(start, current["end_dt"]) if current["active_seconds"] or current["afk_seconds"] or current["excluded_seconds"] else start
        seconds = min(block["duration_seconds"], max(0, int((end-uncovered_start).total_seconds())))
        if end >= current["end_dt"]:
            current["end_precise"] = block["end_is_precise"]
        current["end_dt"] = max(end, current["end_dt"])
        current["approximate"] |= block["approximate"]
        if block["state"] == "afk":
            current["afk_seconds"] += seconds
        elif block["state"] == "excluded":
            current["excluded_seconds"] += seconds
        else:
            current["active_seconds"] += seconds
            current["apps"][block.get("process", "Unknown")] += seconds
            if block.get("is_game", is_game_activity(block.get("process", ""), block.get("title", ""))):
                current["gaming_seconds"] += seconds
    result = []
    for session in sessions:
        start, end = session.pop("start_dt"), session.pop("end_dt")
        closing = next(((stamp,kind) for stamp,kind in boundaries if stamp >= end and stamp > start and kind in ('suspend','shutdown','logoff')),None)
        # A close belongs to this envelope only if no later session begins first.
        next_start = next((s['start_dt'] for s in sessions if 'start_dt' in s and s['start_dt'] > start),None)
        if closing and (next_start is None or closing[0] <= next_start):
            if (closing[0]-end).total_seconds() <= gap_minutes*60:
                end = closing[0]
            session['end_reason'] = closing[1]
        span = max(0, int((end-start).total_seconds()))
        # Offline intervals are unioned inside the envelope, avoiding duplicates.
        offline_seconds, last_end = 0, start
        for block in offline:
            left, right = max(start, block["start_dt"], last_end), min(end, block["end_dt"])
            if right > left:
                offline_seconds += int((right-left).total_seconds())
                last_end = right
        known = session["active_seconds"] + session["afk_seconds"] + session["excluded_seconds"]
        offline_seconds = min(offline_seconds, max(0, span-known))
        apps = session.pop("apps")
        end_precise = session.pop("end_precise")
        age = (as_of-end).total_seconds() if as_of else 0
        open_session = bool(is_live and as_of and end_precise and not session['end_reason'] and 0 <= age <= 30)
        result.append({**session, "start_utc": start.isoformat(), "end_utc": end.isoformat(),
                       "span_seconds": span, "offline_seconds": offline_seconds,
                       "unknown_seconds": max(0, span-known-offline_seconds),
                       "active_percentage": round(session["active_seconds"]/span*100, 1) if span else 0,
                       "top_app": max(apps, key=apps.get) if apps else None,
                       "is_open": open_session, "boundary": "power_event" if session['end_reason'] in ('suspend','shutdown','logoff') else "observed", "time_basis": "utc",
                       "elapsed_seconds": max(span,int((as_of-start).total_seconds())) if open_session else span,
                       "freshness_seconds": max(0,int(30-age)) if open_session else 0})
    return result
