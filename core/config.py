"""Configuration manager for The Silent AI Daily Auditor."""

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
from typing import List, Optional
from dotenv import load_dotenv

# Project Root Directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load environment variables (.env)
load_dotenv(PROJECT_ROOT / ".env")


@dataclass
class TrackerConfig:
    tick_interval_seconds: int = 5
    session_gap_minutes: int = 15
    idle_threshold_seconds: int = 180
    min_duration_seconds: int = 30
    audio_idle_threshold_seconds: int = 1800  # 30m when background audio is actively rendering
    meeting_idle_threshold_seconds: int = 1800  # 30m for silent/screen-share meetings
    meeting_processes: List[str] = field(
        default_factory=lambda: [
            "zoom.exe",
            "teams.exe",
            "ms-teams.exe",
            "webexmta.exe",
            "webex.exe",
            "slack.exe",
        ]
    )
    meeting_keywords: List[str] = field(
        default_factory=lambda: [
            "zoom meeting",
            "google meet",
            "microsoft teams",
            "webex",
            "huddle",
            "meet.google.com",
        ]
    )


@dataclass
class PrivacyConfig:
    ignored_apps: List[str] = field(
        default_factory=lambda: [
            "1Password.exe",
            "Bitwarden.exe",
            "LockApp.exe",
            "explorer.exe",
            "SearchHost.exe",
            "ShellExperienceHost.exe",
            "Taskmgr.exe",
        ]
    )
    ignored_titles: List[str] = field(default_factory=list)
    mask_titles: List[str] = field(
        default_factory=lambda: [
            "Bank",
            "PayPal",
            "Incognito",
            "Private Browsing",
            "1Password",
            "Bitwarden",
            "KeePass",
        ]
    )
    custom_title_masks: dict = field(default_factory=dict)


@dataclass
class StorageConfig:
    temp_file_path: Path = PROJECT_ROOT / "data" / "temp_today.json"
    reports_folder: Path = PROJECT_ROOT / "daily_logs"
    archive_folder: Path = PROJECT_ROOT / "data" / "archive"
    day_boundary_cutoff_hour: int = 4


@dataclass
class DeliveryConfig:
    output_mode: str = "all"  # "file", "discord", "telegram", "email", "all"
    discord_webhook_url: str = ""
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    enable_desktop_toast: bool = True
    resend_api_key: str = ""
    email_to: str = ""
    email_from: str = "Daily Chronicle <onboarding@resend.dev>"
    email_reply_to: str = ""


@dataclass
class ScheduleConfig:
    auto_report_time: str = "04:00"  # HH:MM 24-hour format
    auto_audit_yesterday_on_startup: bool = True
    day_boundary_cutoff_hour: int = 4  # Biological day cutoff (e.g. 04:00 AM)


@dataclass
class AIConfig:
    model: str = "gemini-3.5-flash-lite"
    fallback_model: str = "gemini-3.8-flash"
    additional_fallbacks: List[str] = field(default_factory=lambda: ["gemini-3.7-flash", "gemini-3.6-flash"])
    api_key: Optional[str] = None


@dataclass
class FocusGuardianConfig:
    enabled: bool = True
    user_name: str = "User"
    focus_hours_start: str = "09:00"
    focus_hours_end: str = "18:00"
    nudge_threshold_minutes: int = 45
    cooldown_minutes: int = 30
    distraction_keywords: List[str] = field(
        default_factory=lambda: [
            "youtube",
            "netflix",
            "instagram",
            "facebook",
            "twitter",
            "x.com",
            "tiktok",
            "reddit",
            "twitch",
        ]
    )
    educational_keywords: List[str] = field(
        default_factory=lambda: [
            "tutorial",
            "course",
            "how to",
            "guide",
            "lecture",
            "documentation",
            "learn",
            "crash course",
            "conference",
            "tech talk",
            "ted talk",
            "conference talk",
            "full course",
            "explained",
            "deep dive",
            "walkthrough",
        ]
    )
    whitelisted_channels: List[str] = field(
        default_factory=lambda: [
            "theprimeagen",
            "fireship",
            "andrej karpathy",
            "3blue1brown",
            "lex fridman",
            "computerphile",
            "freecodecamp",
            "mit opencourseware",
            "sentdex",
            "networkchuck",
            "veritasium",
        ]
    )


@dataclass
class WebConfig:
    enabled: bool = True
    host: str = "127.0.0.1"
    port: int = 8420
    auto_open_browser: bool = False
    access_token: str = ""
    cors_origins: List[str] = field(default_factory=lambda: ["http://127.0.0.1:8420", "http://localhost:8420"])


@dataclass
class SupabaseConfig:
    enabled: bool = False
    url: str = ""
    key: str = ""
    sync_macro_sessions: bool = True
    sync_on_audit: bool = True


@dataclass
class AppConfig:
    tracker: TrackerConfig = field(default_factory=TrackerConfig)
    privacy: PrivacyConfig = field(default_factory=PrivacyConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)
    delivery: DeliveryConfig = field(default_factory=DeliveryConfig)
    schedule: ScheduleConfig = field(default_factory=ScheduleConfig)
    ai: AIConfig = field(default_factory=AIConfig)
    guardian: FocusGuardianConfig = field(default_factory=FocusGuardianConfig)
    web: WebConfig = field(default_factory=WebConfig)
    supabase: SupabaseConfig = field(default_factory=SupabaseConfig)


def load_config(config_path: Optional[Path] = None) -> AppConfig:
    """Load configuration from config.json, falling back to defaults and .env."""
    if config_path is None:
        config_path = PROJECT_ROOT / "config.json"

    raw_data = {}
    if config_path.exists():
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                raw_data = json.load(f)
        except Exception as e:
            print(f"[Warning] Failed to parse {config_path}: {e}. Using defaults.")

    # Machine-specific domains/aliases stay outside tracked configuration.
    private_rules = config_path.parent / "data" / "privacy.json"
    if private_rules.exists():
        with private_rules.open(encoding="utf-8") as handle:
            local_privacy = json.load(handle)
        if not isinstance(local_privacy, dict):
            raise ValueError("data/privacy.json must contain a privacy object")
        raw_data["privacy"] = {**raw_data.get("privacy", {}), **local_privacy}

    tracker_raw = raw_data.get("tracker", {})
    meeting_procs = tracker_raw.get("meeting_processes", [
        "zoom.exe", "teams.exe", "ms-teams.exe", "webexmta.exe", "webex.exe", "slack.exe"
    ])
    meeting_kws = tracker_raw.get("meeting_keywords", [
        "zoom meeting", "google meet", "microsoft teams", "webex", "huddle", "meet "
    ])
    tracker = TrackerConfig(
        session_gap_minutes=int(tracker_raw.get("session_gap_minutes", 15)),
        tick_interval_seconds=int(tracker_raw.get("tick_interval_seconds", 5)),
        idle_threshold_seconds=int(tracker_raw.get("idle_threshold_seconds", 180)),
        min_duration_seconds=int(tracker_raw.get("min_duration_seconds", 30)),
        audio_idle_threshold_seconds=int(tracker_raw.get("audio_idle_threshold_seconds", 1800)),
        meeting_idle_threshold_seconds=int(tracker_raw.get("meeting_idle_threshold_seconds", 1800)),
        meeting_processes=[str(p).lower() for p in meeting_procs],
        meeting_keywords=[str(k).lower() for k in meeting_kws],
    )

    privacy_raw = raw_data.get("privacy", {})
    privacy = PrivacyConfig(
        ignored_apps=[str(app).lower() for app in privacy_raw.get("ignored_apps", [])],
        ignored_titles=[str(title).lower() for title in privacy_raw.get("ignored_titles", [])],
        mask_titles=privacy_raw.get("mask_titles", []),
        custom_title_masks=privacy_raw.get("custom_title_masks", {}),
    )

    schedule_raw = raw_data.get("schedule", {})
    cutoff_hour = int(schedule_raw.get("day_boundary_cutoff_hour", 4))

    storage_raw = raw_data.get("storage", {})
    temp_path = storage_raw.get("temp_file_path", "./data/temp_today.json")
    reports_folder = storage_raw.get("reports_folder", "./daily_logs")
    archive_folder = storage_raw.get("archive_folder", "./data/archive")

    storage = StorageConfig(
        temp_file_path=(PROJECT_ROOT / temp_path).resolve() if not Path(temp_path).is_absolute() else Path(temp_path),
        reports_folder=(PROJECT_ROOT / reports_folder).resolve() if not Path(reports_folder).is_absolute() else Path(reports_folder),
        archive_folder=(PROJECT_ROOT / archive_folder).resolve() if not Path(archive_folder).is_absolute() else Path(archive_folder),
        day_boundary_cutoff_hour=cutoff_hour,
    )

    delivery_raw = raw_data.get("delivery", {})
    delivery = DeliveryConfig(
        output_mode=str(delivery_raw.get("output_mode", "all")).lower(),
        discord_webhook_url=os.getenv("DISCORD_WEBHOOK_URL", "").strip(),
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", "").strip(),
        telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", delivery_raw.get("telegram_chat_id", "")).strip(),
        enable_desktop_toast=bool(delivery_raw.get("enable_desktop_toast", True)),
        resend_api_key=os.getenv("RESEND_API_KEY", "").strip(),
        email_to=os.getenv("REPORT_EMAIL_TO", delivery_raw.get("email_to", "")).strip(),
        email_from=os.getenv("REPORT_EMAIL_FROM", delivery_raw.get("email_from", "Daily Chronicle <onboarding@resend.dev>")).strip(),
        email_reply_to=os.getenv("REPORT_EMAIL_REPLY_TO", delivery_raw.get("email_reply_to", "")).strip(),
    )

    schedule_raw = raw_data.get("schedule", {})
    schedule = ScheduleConfig(
        auto_report_time=str(schedule_raw.get("auto_report_time", "04:00")),
        auto_audit_yesterday_on_startup=bool(schedule_raw.get("auto_audit_yesterday_on_startup", True)),
        day_boundary_cutoff_hour=int(schedule_raw.get("day_boundary_cutoff_hour", 4)),
    )

    ai_raw = raw_data.get("ai", {})
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    ai = AIConfig(
        model=os.getenv("VIBEBRAIN_MODEL", ai_raw.get("model", "gemini-3.5-flash-lite")),
        fallback_model=os.getenv("VIBEBRAIN_FALLBACK_MODEL", ai_raw.get("fallback_model", "gemini-3.8-flash")),
        additional_fallbacks=ai_raw.get("additional_fallbacks", ["gemini-3.7-flash", "gemini-3.6-flash"]),
        api_key=api_key,
    )

    guardian_raw = raw_data.get("guardian", {})
    guardian = FocusGuardianConfig(
        enabled=bool(guardian_raw.get("enabled", True)),
        user_name=os.getenv("REPORT_USER_NAME") or str(guardian_raw.get("user_name", "User")),
        focus_hours_start=str(guardian_raw.get("focus_hours_start", "09:00")),
        focus_hours_end=str(guardian_raw.get("focus_hours_end", "18:00")),
        nudge_threshold_minutes=int(guardian_raw.get("nudge_threshold_minutes", 45)),
        cooldown_minutes=int(guardian_raw.get("cooldown_minutes", 30)),
        distraction_keywords=guardian_raw.get(
            "distraction_keywords",
            ["youtube", "netflix", "instagram", "facebook", "twitter", "x.com", "tiktok", "reddit", "twitch"],
        ),
        educational_keywords=guardian_raw.get(
            "educational_keywords",
            [
                "tutorial",
                "course",
                "how to",
                "guide",
                "lecture",
                "documentation",
                "learn",
                "crash course",
                "conference",
                "tech talk",
                "ted talk",
                "conference talk",
                "full course",
                "explained",
                "deep dive",
                "walkthrough",
            ],
        ),
        whitelisted_channels=guardian_raw.get(
            "whitelisted_channels",
            [
                "theprimeagen",
                "fireship",
                "andrej karpathy",
                "3blue1brown",
                "lex fridman",
                "computerphile",
                "freecodecamp",
                "mit opencourseware",
                "sentdex",
                "networkchuck",
                "veritasium",
            ],
        ),
    )

    web_raw = raw_data.get("web", {})
    web = WebConfig(
        access_token=os.getenv("TRACKER_WEB_TOKEN", "").strip(),
        enabled=bool(web_raw.get("enabled", True)),
        host=str(web_raw.get("host", "127.0.0.1")),
        port=int(web_raw.get("port", 8420)),
        auto_open_browser=bool(web_raw.get("auto_open_browser", False)),
        cors_origins=web_raw.get("cors_origins", ["http://127.0.0.1:8420", "http://localhost:8420"]),
    )

    supabase_raw = raw_data.get("supabase", {})
    supabase = SupabaseConfig(
        enabled=bool(supabase_raw.get("enabled", False)),
        url=os.getenv("SUPABASE_URL", supabase_raw.get("url", "")).strip(),
        key=os.getenv("SUPABASE_KEY", os.getenv("SUPABASE_SERVICE_KEY", "")).strip(),
        sync_macro_sessions=bool(supabase_raw.get("sync_macro_sessions", True)),
        sync_on_audit=bool(supabase_raw.get("sync_on_audit", True)),
    )

    return AppConfig(
        tracker=tracker,
        privacy=privacy,
        storage=storage,
        delivery=delivery,
        schedule=schedule,
        ai=ai,
        guardian=guardian,
        web=web,
        supabase=supabase,
    )
