"""Server-Sent Events (SSE) router for real-time browser push notifications."""

import asyncio
import json
import time
from typing import AsyncGenerator
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from web.services.broadcast_hub import get_broadcast_hub
from web.services.timeline_service import get_timeline_service

router = APIRouter(prefix="/api/v1/stream", tags=["Stream"])


async def sse_event_generator(request: Request) -> AsyncGenerator[str, None]:
    """Yield Server-Sent Events to browser clients without polling disk."""
    hub = get_broadcast_hub()
    client_queue = hub.register(maxsize=30)
    timeline_service = get_timeline_service()

    try:
        # 1. Send immediate snapshot on connect
        initial_status = timeline_service.get_status_payload()
        init_json = json.dumps({
            "type": "init",
            "status": initial_status.model_dump(),
        }, ensure_ascii=False)
        yield f"data: {init_json}\n\n"

        last_status_push = time.monotonic()
        last_window_key = None

        # 2. Stream live updates as SensoryEngine ticks
        while True:
            # Check if client disconnected
            if await request.is_disconnected():
                break

            try:
                # Wait up to 15s for a broadcast tick
                payload = await asyncio.wait_for(client_queue.get(), timeout=15.0)
                if payload.get("type") == "tick":
                    win_key = (payload.get("process"), payload.get("title"), bool(payload.get("is_afk")))
                    now_mono = time.monotonic()
                    if win_key == last_window_key and (now_mono - last_status_push) < 5.0:
                        continue
                    last_window_key = win_key
                    last_status_push = now_mono
                    status = await asyncio.to_thread(timeline_service.get_status_payload,
                        active_window_info=payload)
                    payload = {**payload, "status": status.model_dump(),
                               "current_session": status.current_session}
                msg_json = json.dumps(payload, ensure_ascii=False)
                yield f"data: {msg_json}\n\n"
            except asyncio.TimeoutError:
                # Send periodic heartbeat to keep HTTP connection alive
                yield ": keepalive\n\n"
                # Refresh freshness even if capture stopped; a connected web
                # server must not leave an old session labeled current forever.
                status = await asyncio.to_thread(timeline_service.get_status_payload)
                yield f"data: {json.dumps({'type':'init','status':status.model_dump()},ensure_ascii=False)}\n\n"

    except (asyncio.CancelledError, GeneratorExit):
        pass
    finally:
        hub.unregister(client_queue)


@router.get("")
async def stream_live_events(request: Request):
    """Subscribe to real-time 5-second telemetry and active window updates."""
    return StreamingResponse(
        sse_event_generator(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
