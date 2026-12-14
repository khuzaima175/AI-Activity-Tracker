"""Tier 3: Gemini Cognitive Synthesis (The Daily Coach).

Executes a single high-context prompt to Google Gemini, evaluating the day's
activities semantically, computing the Focus Score, categorizing work vs. distraction,
and generating the Executive Daily Audit Markdown report.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any, Dict, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from google import genai
from core.config import AppConfig
from core.distillation import distill_activity_data, build_audit_prompt
from core.storage import ActivityStorage
from core.privacy import sanitize_day
from core.sessions import compute_sessions
import json


@dataclass
class AuditResult:
    date: str
    focus_score: str
    report_markdown: str
    report_path: Path
    summary_text: str
    distilled_data: Dict[str, Any]


class DailyAuditor:
    """Invokes Gemini LLM to audit tracked day metadata and output reports."""

    def __init__(self, config: AppConfig, storage: ActivityStorage):
        self.config = config
        self.storage = storage
        self._client: Optional[genai.Client] = None

    def _get_client(self) -> genai.Client:
        if self._client is None:
            from google import genai
            api_key = self.config.ai.api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
            if not api_key:
                raise ValueError("No Gemini API key found. Please set GEMINI_API_KEY in .env or config.json.")
            self._client = genai.Client(api_key=api_key)
        return self._client

    def _call_gemini_inproc(self, prompt: str) -> str:
        client = self._get_client()
        models_to_try = [
            self.config.ai.model,
            self.config.ai.fallback_model,
        ] + list(getattr(self.config.ai, "additional_fallbacks", ["gemini-3.7-flash", "gemini-3.6-flash"]))
        # Deduplicate while preserving order
        unique_models = []
        for m in models_to_try:
            if m and m not in unique_models:
                unique_models.append(m)

        last_error = None
        for model_name in unique_models:
            try:
                print(f"[DailyAuditor] Requesting audit from {model_name}...")
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                if response and response.text:
                    return response.text.strip()
            except Exception as e:
                print(f"[DailyAuditor] Model {model_name} failed: {e}. Attempting fallback...")
                last_error = e

        raise RuntimeError(f"All Gemini models failed. Last error: {last_error}")

    def _call_gemini_with_fallback(self, prompt: str) -> str:
        """Run Gemini SDK in a short-lived subprocess so ~48 MB of SDK imports are freed immediately after the audit."""
        if self._client is not None or os.environ.get("TRACKER_INPROC_GEMINI") == "1":
            return self._call_gemini_inproc(prompt)

        req_bytes = json.dumps(
            {
                "prompt": prompt,
                "api_key": getattr(self.config.ai, "api_key", None),
                "model": getattr(self.config.ai, "model", None),
                "fallback_model": getattr(self.config.ai, "fallback_model", None),
                "additional_fallbacks": list(getattr(self.config.ai, "additional_fallbacks", [])),
            },
            ensure_ascii=False,
        ).encode("utf-8")

        project_root = str(Path(__file__).resolve().parents[1])
        existing_py_path = os.environ.get("PYTHONPATH", "")
        env = {
            **os.environ,
            "PYTHONPATH": f"{project_root}{os.pathsep}{existing_py_path}" if existing_py_path else project_root,
        }

        with tempfile.TemporaryDirectory() as tmp_dir:
            out_path = Path(tmp_dir) / "audit_result.json"
            try:
                proc = subprocess.run(
                    [sys.executable, "-m", "core.auditor", str(out_path)],
                    input=req_bytes,
                    capture_output=True,
                    timeout=120,
                    cwd=project_root,
                    env=env,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            except subprocess.TimeoutExpired as exc:
                msg = f"Gemini audit worker timed out after {exc.timeout}s and was killed"
                print(f"[DailyAuditor] ERROR: {msg}")
                raise RuntimeError(msg) from exc

            payload = None
            if out_path.exists():
                try:
                    payload = json.loads(out_path.read_text(encoding="utf-8"))
                except Exception as parse_err:
                    msg = f"Gemini audit worker wrote invalid JSON ({parse_err})"
                    print(f"[DailyAuditor] ERROR: {msg}")
                    raise RuntimeError(msg) from parse_err

            stdout_text = (proc.stdout or b"").decode("utf-8", errors="replace").strip()
            if payload is None and stdout_text:
                for line in reversed(stdout_text.splitlines()):
                    line = line.strip()
                    if line.startswith("{") and line.endswith("}"):
                        try:
                            payload = json.loads(line)
                            break
                        except Exception:
                            continue

            if isinstance(payload, dict):
                if payload.get("ok") and payload.get("text"):
                    return payload["text"].strip()
                if payload.get("error"):
                    print(f"[DailyAuditor] ERROR from worker: {payload['error']}")
                    raise RuntimeError(payload["error"])

            stderr_text = (proc.stderr or b"").decode("utf-8", errors="replace").strip()
            msg = f"Gemini audit worker failed (exit {proc.returncode}): {stderr_text or stdout_text}"
            print(f"[DailyAuditor] ERROR: {msg}")
            raise RuntimeError(msg)

    def prepare_payload(self, data):
        clean = sanitize_day(data, self.config.privacy)
        distilled = distill_activity_data(clean, self.config.tracker)
        sessions = compute_sessions(clean.get('timeline_blocks',[]),self.config.tracker.session_gap_minutes,
            logical_date=clean['date'],cutoff_hour=self.config.schedule.day_boundary_cutoff_hour,
            power_events=clean.get('power_events',[]))
        facts = [{k:s[k] for k in ('span_seconds','active_seconds','afk_seconds','gaming_seconds','offline_seconds','unknown_seconds','approximate','boundary')} for s in sessions]
        prompt = build_audit_prompt(distilled) + '\n\nOBSERVED COMPUTER SESSIONS (not uptime, boot, or physical sitting):\n' + json.dumps(facts)
        return clean, distilled, prompt

    def audit_day_data(self, data: Dict[str, Any], *, prepared=None, checkpoint_only=False) -> AuditResult:
        """Run audit on a specific day's data structure."""
        target_date = data.get("date", datetime.now().strftime("%Y-%m-%d"))

        # Step 1: Distill raw data
        clean, distilled, prompt = prepared or self.prepare_payload(data)

        # Step 3: Call Gemini
        report_markdown = self._call_gemini_with_fallback(prompt)

        # Step 4: Extract Focus Score from generated report (supports markdown bold/italics/backticks)
        focus_score = "N/A"
        score_match = re.search(
            r"Focus(?:\s*&\s*Energy)?\s*Score:\s*[*_`]*([0-9]+(?:\.[0-9]+)?)[*_`]*\s*/\s*10",
            report_markdown,
            re.IGNORECASE,
        )
        if not score_match:
            score_match = re.search(
                r"Score:\s*[*_`]*([0-9]+(?:\.[0-9]+)?)[*_`]*\s*/\s*10",
                report_markdown,
                re.IGNORECASE,
            )
        if score_match:
            focus_score = score_match.group(1)

        # Step 5: Save report markdown to daily_logs/report_YYYY-MM-DD.md
        report_filename = f"report_{target_date}.md"
        report_path = self.config.storage.reports_folder / report_filename
        report_path.parent.mkdir(parents=True, exist_ok=True)

        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report_markdown)

        # Step 6: Create summary text for toasts / notifications (clearly segregates work from gaming)
        work_fmt = distilled.get("formatted_work_time", distilled["formatted_screen_time"])
        gaming_fmt = distilled.get("formatted_gaming_time", "0m")
        afk_fmt = distilled["formatted_afk_time"]
        gaming_part = f" | Gaming: {gaming_fmt}" if distilled.get("gaming_seconds", 0) > 0 else ""
        summary_text = (
            f"Daily Audit Complete for {target_date}!\n"
            f"Focus Score: {focus_score}/10 | Work: {work_fmt}{gaming_part} | AFK: {afk_fmt}"
        )

        # Step 7: Archive data and reset local active state
        self.storage.archive_day(data, checkpoint_only=checkpoint_only)

        print(f"[DailyAuditor] Audit successfully completed! Report saved to {report_path}")

        return AuditResult(
            date=target_date,
            focus_score=focus_score,
            report_markdown=report_markdown,
            report_path=report_path,
            summary_text=summary_text,
            distilled_data=distilled,
        )

    def audit_current_day(self) -> Optional[AuditResult]:
        """Audit today's current in-progress data."""
        self.storage.flush()
        current_data = self.storage.get_current_data()
        total_time = current_data.get("total_tracked_seconds", 0)

        if total_time < 30:
            print("[DailyAuditor] Less than 30s of activity tracked today. Skipping audit.")
            return None

        # CLI audits have their own storage instance. They must never flush a
        # stale in-memory snapshot over the daemon's newer capture.
        return self.audit_day_data(current_data, checkpoint_only=True)


def _run_subprocess_worker() -> None:
    """Entrypoint for `python -m core.auditor [output_json_path]` subprocess worker."""
    out_file = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    out_buf = sys.stdout.buffer
    # Redirect print() and SDK stdout notices to stderr so stdout stays clean
    sys.stdout = sys.stderr

    def _emit(payload: Dict[str, Any]) -> None:
        raw = json.dumps(payload, ensure_ascii=False)
        if out_file is not None:
            out_file.write_text(raw, encoding="utf-8")
        else:
            out_buf.write((raw + "\n").encode("utf-8"))
            out_buf.flush()

    try:
        req = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        from core.config import load_config
        cfg = load_config()
        if "api_key" in req and req["api_key"] is not None:
            cfg.ai.api_key = req["api_key"]
        if req.get("model"):
            cfg.ai.model = req["model"]
        if req.get("fallback_model"):
            cfg.ai.fallback_model = req["fallback_model"]
        if req.get("additional_fallbacks"):
            cfg.ai.additional_fallbacks = req["additional_fallbacks"]
        auditor = DailyAuditor.__new__(DailyAuditor)
        auditor.config = cfg
        auditor.storage = None
        auditor._client = None
        text = auditor._call_gemini_inproc(req["prompt"])
        _emit({"ok": True, "text": text})
    except Exception as exc:
        _emit({"ok": False, "error": str(exc)})
        sys.exit(2)


if __name__ == "__main__":
    _run_subprocess_worker()
