"""Audit API router for reading and triggering Gemini focus audits."""

import asyncio
import secrets
import time
from pydantic import BaseModel
from typing import Optional
from fastapi import APIRouter, HTTPException

from core.auditor import DailyAuditor
from core.delivery import DeliveryDispatcher
from web.schemas.timeline import AuditResponseSchema, TriggerAuditResponse
from web.services.timeline_service import get_timeline_service

router = APIRouter(prefix="/api/v1/audit", tags=["Audit"])


class AuditRequest(BaseModel):
    preview_id: str


@router.post('/preview')
def preview_audit():
    service=get_timeline_service()
    data=service.read_temp_today_resilient()
    if data.get('total_tracked_seconds',0)<30:
        raise HTTPException(400,'Record at least 30 seconds before auditing')
    prepared=DailyAuditor(service.config,service.storage).prepare_payload(data)
    now=time.time()
    service.audit_previews={key:value for key,value in service.audit_previews.items() if now-value['created']<180}
    if len(service.audit_previews)>=5:
        oldest=min(service.audit_previews,key=lambda key:service.audit_previews[key]['created'])
        del service.audit_previews[oldest]
    id=secrets.token_urlsafe(24)
    service.audit_previews[id]={'created':now,'data':data,'prepared':prepared}
    delivery=service.config.delivery
    destinations=['Local report']
    if delivery.output_mode in ('all','email') and delivery.email_to: destinations.append('Configured email recipient')
    if delivery.output_mode in ('all','discord') and delivery.discord_webhook_url: destinations.append('Configured Discord webhook')
    if delivery.output_mode in ('all','telegram') and delivery.telegram_bot_token: destinations.append('Configured Telegram chat')
    return {'preview_id':id,'date':data['date'],'provider':'Gemini','prompt':prepared[2],
            'destinations':destinations,'expires_in_seconds':180}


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
async def trigger_manual_audit(request: AuditRequest):
    """Trigger an immediate on-demand Gemini focus audit and multi-channel dispatch."""
    service = get_timeline_service()
    config = service.config
    storage = service.storage
    preview=service.audit_previews.pop(request.preview_id,None)
    if not preview or time.time()-preview['created']>=180:
        raise HTTPException(409,'Preview expired. Refresh the preview before sending.')

    # Run distillation & LLM call in worker thread so event loop remains responsive
    def _run_audit():
        auditor = DailyAuditor(config, storage)
        dispatcher = DeliveryDispatcher(config.delivery)
        result = auditor.audit_day_data(preview['data'],prepared=preview['prepared'],checkpoint_only=True)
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
