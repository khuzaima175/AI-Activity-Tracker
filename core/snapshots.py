"""Order daily observations without letting an older audit replace newer capture."""
from datetime import datetime, timezone


def snapshot_order(data):
    timestamp = data.get('last_updated_utc') or data.get('last_updated') or data.get('created_at')
    try:
        updated = datetime.fromisoformat(timestamp)
        if updated.tzinfo is None:
            updated = updated.astimezone()
        epoch = updated.astimezone(timezone.utc).timestamp()
    except (TypeError, ValueError, OverflowError):
        epoch = 0
    return (epoch, data.get('total_tracked_seconds', 0),
            len(data.get('timeline_blocks', [])), len(data.get('power_events', [])))
