"""Audit API router for reading and triggering Gemini focus audits."""

import asyncio
from typing import Optional
from fastapi import APIRouter, HTTPException

from core.auditor import DailyAuditor
from core.delivery import DeliveryDispatcher
from web.schemas.timeline import AuditResponseSchema, TriggerAuditResponse
from web.services.timeline_service import get_timeline_service

router = APIRouter(prefix="/api/v1/audit", tags=["Audit"])


@router.get("/today", response_model=AuditResponseSchema)
def get_today_audit_report():
    """Retrieve today's generated markdown chronicle report if available."""
    service = get_timeline_service()
    return service.get_audit_report()


@router.get("/{target_date}", response_model=AuditResponseSchema)
def get_historical_audit_report(target_date: str):
    """Retrieve historical markdown chronicle report for a specific date (YYYY-MM-DD)."""
    service = get_timeline_service()
    return service.get_audit_report(target_date=target_date)


@router.post("/trigger", response_model=TriggerAuditResponse)
async def trigger_manual_audit():
    """Trigger an immediate on-demand Gemini focus audit and multi-channel dispatch."""
    service = get_timeline_service()
    config = service.config
    storage = service.storage

    # Run distillation & LLM call in worker thread so event loop remains responsive
    def _run_audit():
        auditor = DailyAuditor(config, storage)
        dispatcher = DeliveryDispatcher(config.delivery)
        result = auditor.audit_current_day()
        if result:
            dispatcher.dispatch(result)
            return result
        return None

    try:
        result = await asyncio.to_thread(_run_audit)
        if not result:
            return TriggerAuditResponse(
                success=False,
                message="Insufficient activity recorded today to generate an audit (minimum 30s required).",
                date=storage.get_current_data().get("date", "today"),
            )

        return TriggerAuditResponse(
            success=True,
            message="Audit successfully generated and dispatched to configured channels!",
            date=result.date,
            focus_score=result.focus_score,
            report_markdown=result.report_markdown,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Audit generation failed: {str(e)}")
