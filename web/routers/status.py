"""Status API router for real-time metrics and system state."""

from typing import List, Optional
from fastapi import APIRouter, Query, Depends
from web.query_params import query_scope, validate_date
from web.schemas.timeline import StatusResponseSchema
from web.services.timeline_service import get_timeline_service

router = APIRouter(prefix="/api/v1/status", tags=["Status"])


@router.get("", response_model=StatusResponseSchema)
def get_current_status(date: Optional[str] = Query(None, pattern=r"^(today|\d{4}-\d{2}-\d{2})$", description="YYYY-MM-DD or 'today'"), scope: dict = Depends(query_scope)):
    """Retrieve today's real-time focus metrics or historical day's focus metrics."""
    service = get_timeline_service()
    return service.get_status_payload(target_date=validate_date(date), scope=scope)


@router.get("/dates", response_model=List[str])
def get_available_dates():
    """List available dates with tracked activity logs (newest first)."""
    service = get_timeline_service()
    cutoff = getattr(service.config.schedule, "day_boundary_cutoff_hour", 4)
    from core.storage import get_logical_date
    today_str = get_logical_date(cutoff_hour=cutoff)

    dates = [today_str]
    dates.extend(d for d in service.history.dates() if d not in dates)
    archive_folder = service.archive_folder
    if archive_folder.exists():
        for p in archive_folder.glob("activity_*.json"):
            # skip raw backups
            if "_raw.json" in p.name:
                continue
            d_part = p.name.replace("activity_", "").replace(".json", "")
            if d_part not in dates and len(d_part) == 10:
                dates.append(d_part)

    dates.sort(reverse=True)
    return dates
