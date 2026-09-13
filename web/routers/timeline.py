"""Timeline API router for chronological activity flows partitioned by session phases."""

from fastapi import APIRouter
from web.schemas.timeline import TimelineResponseSchema
from web.services.timeline_service import get_timeline_service

router = APIRouter(prefix="/api/v1/timeline", tags=["Timeline"])


@router.get("/today", response_model=TimelineResponseSchema)
def get_today_timeline():
    """Retrieve today's complete 24-hour chronological timeline partitioned by session phases."""
    service = get_timeline_service()
    return service.get_timeline_payload()


@router.get("/{target_date}", response_model=TimelineResponseSchema)
def get_historical_timeline(target_date: str):
    """Retrieve historical chronological timeline for a specific date (YYYY-MM-DD)."""
    service = get_timeline_service()
    return service.get_timeline_payload(target_date=target_date)
