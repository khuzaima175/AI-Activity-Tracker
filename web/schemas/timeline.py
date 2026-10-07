"""Pydantic schemas for The Silent AI Daily Auditor Web API."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class CategoryAllocationItem(BaseModel):
    category: str
    duration_seconds: int
    formatted: str
    percentage: float


class TopAppItem(BaseModel):
    name: str
    duration_seconds: int
    formatted: str
    primary_titles: List[Dict[str, Any]] = Field(default_factory=list)
    minor_count: int = 0
    minor_duration_seconds: int = 0
    minor_duration_formatted: str = "0m"


class CognitiveFlowSchema(BaseModel):
    level: str
    badge: str
    switches_per_10m: float
    total_switches: int
    app_switches: int
    tab_switches: int
    vibe_switches: int = 0
    flow_state_pct: float
    balanced_pct: float
    thrashing_pct: float
    longest_flow_formatted: str = "0m"
    longest_flow_detail: str = "None"
    unified_dev_formatted: Optional[str] = None
    unified_dev_span: Optional[str] = None
    description: str = ""
    longest_work_detail: str = "No work focus recorded"
    editor_seconds: int = 0
    dev_arc_seconds: int = 0


class ActiveWindowSchema(BaseModel):
    process: str
    title: str
    is_afk: bool = False
    timestamp: str


class StatusResponseSchema(BaseModel):
    date: str
    total_seconds: int
    total_formatted: str
    active_work_seconds: int
    active_work_formatted: str
    work_percentage: int
    afk_seconds: int
    afk_formatted: str
    afk_percentage: int
    gaming_seconds: int
    gaming_formatted: str
    categories: List[CategoryAllocationItem] = Field(default_factory=list)
    top_apps: List[TopAppItem] = Field(default_factory=list)
    cognitive_flow: CognitiveFlowSchema
    is_tracking_paused: bool = False
    active_window: Optional[ActiveWindowSchema] = None
    last_updated: Optional[str] = None
    sessions: List[Dict[str, Any]] = Field(default_factory=list)
    current_session: Optional[Dict[str, Any]] = None
    settings: Dict[str, Any] = Field(default_factory=dict)
    goals: List[Dict[str, Any]] = Field(default_factory=list)
    actual_work_seconds: int = 0


class TimelineBlockSchema(BaseModel):
    id: Optional[str] = None
    start_utc: Optional[str] = None
    end_utc: Optional[str] = None
    is_work: bool = False
    classification_source: str = "built-in"
    start: str
    end: str
    process: str
    title: str
    duration_seconds: int
    formatted: str
    category: str
    badge: str
    is_game: bool = False
    is_gap: bool = False


class SessionPhaseSchema(BaseModel):
    phase_name: str
    items: List[TimelineBlockSchema] = Field(default_factory=list)


class TimelineResponseSchema(BaseModel):
    date: str
    phases: List[SessionPhaseSchema] = Field(default_factory=list)
    total_items: int = 0
    cutoff_hour: int = 4
    day_start_utc: Optional[str] = None
    day_end_utc: Optional[str] = None


class AuditResponseSchema(BaseModel):
    date: str
    focus_score: str = "N/A"
    report_markdown: str = ""
    exists: bool = False
    generated_at: Optional[str] = None


class TriggerAuditResponse(BaseModel):
    success: bool
    message: str
    date: str
    focus_score: Optional[str] = None
    report_markdown: Optional[str] = None
