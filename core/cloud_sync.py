"""Asynchronous Distilled Cloud Sync Layer (Supabase).

Quota Protection Philosophy:
- Strictly prohibits syncing raw 5-second sampling ticks from temp_today.json.
- Syncs only distilled, noise-filtered macro-sessions (~20-40 rows/day) and 1 daily chronicle row.
- Maintains an offline resilience queue in data/pending_sync.json for interrupted connections.
"""

from datetime import datetime
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from core.auditor import AuditResult
from core.config import SupabaseConfig

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class SupabaseCloudSync:
    """Manages quota-protected, distilled synchronization with Supabase."""

    def __init__(self, config: SupabaseConfig, queue_path: Optional[Path] = None):
        self.config = config
        self.queue_path = queue_path or (PROJECT_ROOT / "data" / "pending_sync.json")
        self._client = None

    def _get_client(self):
        """Lazy-initialize Supabase client if enabled and keys exist."""
        if not self.config.enabled:
            return None

        url = self.config.url or os.getenv("SUPABASE_URL", "").strip()
        key = self.config.key or os.getenv("SUPABASE_KEY", os.getenv("SUPABASE_SERVICE_KEY", "")).strip()

        if not url or not key:
            return None

        if self._client is None:
            try:
                from supabase import create_client
                self._client = create_client(url, key)
            except Exception as e:
                print(f"[CloudSync] Warning: Failed to initialize Supabase client: {e}")
                return None

        return self._client

    def is_configured(self) -> bool:
        """Check if Supabase is enabled and credentials are provided."""
        return self._get_client() is not None

    def _append_to_offline_queue(self, op_type: str, payload: Dict[str, Any]) -> None:
        """Append failed or offline sync operation to local JSON queue."""
        self.queue_path.parent.mkdir(parents=True, exist_ok=True)
        queue_items = []
        if self.queue_path.exists():
            try:
                with open(self.queue_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        queue_items = data
            except Exception:
                queue_items = []

        queue_items.append({
            "type": op_type,
            "payload": payload,
            "queued_at": datetime.now().isoformat(),
        })

        try:
            with open(self.queue_path, "w", encoding="utf-8") as f:
                json.dump(queue_items, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[CloudSync] Error saving to pending queue: {e}")

    def sync_daily_chronicle(self, result: AuditResult, user_id: str = "default_user") -> Tuple[bool, str]:
        """Sync a single daily chronicle row (< 1 row/day) to daily_chronicles table."""
        client = self._get_client()
        distilled = result.distilled_data
        frag = distilled.get("fragmentation", {})

        record = {
            "user_id": user_id,
            "date": result.date,
            "focus_score": str(result.focus_score),
            "screen_time_seconds": distilled.get("total_screen_time_seconds", 0),
            "productive_work_seconds": distilled.get("productive_work_seconds", 0),
            "afk_seconds": distilled.get("afk_seconds", 0),
            "gaming_seconds": distilled.get("gaming_seconds", 0),
            "switches_per_10m": frag.get("switches_per_10m", 0.0),
            "flow_state_pct": frag.get("flow_state_pct", 0.0),
            "cognitive_state": frag.get("level", "Deep Flow State 🌊"),
            "report_markdown": result.report_markdown,
            "updated_at": datetime.now().isoformat(),
        }

        if not client:
            # Offline or unconfigured: queue locally
            if self.config.enabled:
                self._append_to_offline_queue("chronicle", record)
                return True, "Queued offline in data/pending_sync.json"
            return False, "Supabase sync is disabled"

        try:
            client.table("daily_chronicles").upsert(record, on_conflict="user_id,date").execute()
            print(f"[CloudSync] Successfully synced daily chronicle for {result.date} to Supabase!")
            return True, "Synced successfully"
        except Exception as e:
            print(f"[CloudSync] Supabase sync error for {result.date}: {e}. Saving to pending queue.")
            self._append_to_offline_queue("chronicle", record)
            return False, str(e)

    def sync_macro_sessions(
        self,
        distilled_data: Dict[str, Any],
        user_id: str = "default_user",
    ) -> Tuple[bool, str]:
        """Sync distilled macro-sessions (~20-40 rows/day) to activity_sessions table.
        
        Strictly operates on distilled macro-sessions; NEVER raw 5s ticks.
        """
        timeline = distilled_data.get("timeline", [])
        if not timeline:
            return True, "No timeline sessions to sync"

        target_date = distilled_data.get("date", datetime.now().strftime("%Y-%m-%d"))
        records = []

        for s in timeline:
            dur = s.get("duration", s.get("duration_seconds", 0))
            if dur < 15 and s.get("process") != "AFK":
                continue

            records.append({
                "user_id": user_id,
                "date": target_date,
                "start_time": s.get("start", "00:00"),
                "end_time": s.get("end", "00:00"),
                "process": s.get("process", "Unknown"),
                "title_scrubbed": s.get("title", "Untitled"),
                "duration_seconds": dur,
                "category": s.get("category", "Work/Media"),
                "is_game": bool(s.get("is_game", False)),
            })

        client = self._get_client()
        if not client:
            if self.config.enabled:
                self._append_to_offline_queue("macro_sessions", {"date": target_date, "records": records})
                return True, f"Queued {len(records)} macro-sessions offline"
            return False, "Supabase sync is disabled"

        try:
            # Batch insert in chunks of 50
            for i in range(0, len(records), 50):
                chunk = records[i : i + 50]
                client.table("activity_sessions").insert(chunk).execute()

            print(f"[CloudSync] Synced {len(records)} distilled macro-sessions for {target_date} to Supabase!")
            return True, f"Synced {len(records)} macro-sessions"
        except Exception as e:
            print(f"[CloudSync] Macro-sessions sync error: {e}. Saving to pending queue.")
            self._append_to_offline_queue("macro_sessions", {"date": target_date, "records": records})
            return False, str(e)

    def flush_pending_queue(self) -> int:
        """Replay pending offline operations if network connection is restored."""
        client = self._get_client()
        if not client or not self.queue_path.exists():
            return 0

        try:
            with open(self.queue_path, "r", encoding="utf-8") as f:
                queue_items = json.load(f)
        except Exception:
            return 0

        if not queue_items:
            return 0

        flushed = 0
        remaining = []

        for item in queue_items:
            op_type = item.get("type")
            payload = item.get("payload", {})
            try:
                if op_type == "chronicle":
                    client.table("daily_chronicles").upsert(payload, on_conflict="user_id,date").execute()
                    flushed += 1
                elif op_type == "macro_sessions":
                    records = payload.get("records", [])
                    if records:
                        client.table("activity_sessions").insert(records).execute()
                    flushed += 1
            except Exception as e:
                print(f"[CloudSync] Failed to flush queued item: {e}")
                remaining.append(item)

        if remaining:
            with open(self.queue_path, "w", encoding="utf-8") as f:
                json.dump(remaining, f, indent=2, ensure_ascii=False)
        else:
            self.queue_path.unlink(missing_ok=True)

        return flushed
