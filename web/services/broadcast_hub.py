"""Thread-safe Multi-Client Server-Sent Events (SSE) Broadcast Hub.

Bridges the native background SensoryEngine thread with FastAPI's asyncio event loop.
Ensures zero Win32 ctypes blocking on the web server event loop while guaranteeing
that multiple browser tabs receive live 5-second tick broadcasts simultaneously without stealing.
"""

import asyncio
from typing import Any, Dict, Optional, Set


class SSEBroadcastHub:
    """Manages SSE client queues and thread-safe broadcast dispatch."""

    def __init__(self, loop: Optional[asyncio.AbstractEventLoop] = None):
        self._loop = loop
        self._listeners: Set[asyncio.Queue] = set()

    @property
    def loop(self) -> Optional[asyncio.AbstractEventLoop]:
        return self._loop

    @loop.setter
    def loop(self, value: asyncio.AbstractEventLoop) -> None:
        self._loop = value

    def register(self, maxsize: int = 30) -> asyncio.Queue:
        """Register a new browser client SSE listener queue."""
        q: asyncio.Queue = asyncio.Queue(maxsize=maxsize)
        self._listeners.add(q)
        return q

    def unregister(self, q: asyncio.Queue) -> None:
        """Unregister a disconnected client queue."""
        self._listeners.discard(q)

    def client_count(self) -> int:
        """Return active connected SSE client count."""
        return len(self._listeners)

    def broadcast_from_thread(self, payload: Dict[str, Any]) -> None:
        """Broadcast live tick payload from background sensory thread to all active clients.
        
        Thread-safe and non-blocking: uses loop.call_soon_threadsafe.
        """
        if not self._loop or self._loop.is_closed() or not self._listeners:
            return

        def _push():
            for q in list(self._listeners):
                try:
                    q.put_nowait(payload)
                except asyncio.QueueFull:
                    # Drop slow client ticks to protect server memory
                    pass
                except Exception:
                    pass

        try:
            self._loop.call_soon_threadsafe(_push)
        except Exception:
            pass


# Global singleton instance
_global_hub: Optional[SSEBroadcastHub] = None


def get_broadcast_hub() -> SSEBroadcastHub:
    """Retrieve or initialize the global SSEBroadcastHub singleton."""
    global _global_hub
    if _global_hub is None:
        _global_hub = SSEBroadcastHub()
    return _global_hub
