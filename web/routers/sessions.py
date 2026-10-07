"""Observed computer sessions; never derived from OS uptime."""
from datetime import datetime
from fastapi import APIRouter, Query
from core.sessions import compute_sessions
from core.storage import get_logical_date
from web.services.timeline_service import get_timeline_service
from web.query_params import validate_date

router = APIRouter(prefix="/api/v1/sessions", tags=["Sessions"])


@router.get("")
def get_sessions(date: str = Query("today", pattern=r"^(today|\d{4}-\d{2}-\d{2})$"), all_dates: bool = False):
    service = get_timeline_service()
    validate_date(date)
    return service.get_computer_sessions(date,all_dates=all_dates)
