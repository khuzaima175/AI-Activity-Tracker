> Current behavior: see [IMPLEMENTATION_NOTES.md](IMPLEMENTATION_NOTES.md). Historical descriptions and changelog entries may describe earlier behavior.

# 🤖 Agent Handover & Master Project Changelog

> **ATTENTION ANTIGRAVITY / AI CODING ASSISTANTS:**
> **READ THIS FILE FIRST AT THE START OF ANY NEW CHAT SESSION.**
> This file contains the live status, architecture decisions, solved bugs, what works, known gotchas, and the protocol for logging future changes.

---

## Current handover — 2026-10-15

Windows tracker with FastAPI, plain JavaScript/CSS, SSE, JSON recovery/archive capture and a SQLite history mirror. Optional Gemini/delivery/Supabase can send data externally. No screen recording or keylogging; CPU/battery performance is not quantitatively benchmarked here.

Read [IMPLEMENTATION_NOTES.md](IMPLEMENTATION_NOTES.md) for shipped behavior, [ARCHITECTURE.md](ARCHITECTURE.md) for defaults/contracts, and [ROADMAP.md](ROADMAP.md) for partial/planned milestones. All frontend modules are under `web/static/`. Keep private rules, secrets, generated reports and test profiles out of commits.

## 🛠️ Detailed Changelog & Bug Fix History

### [2026-10-15] — Preserve overnight capture and diagnose silent startup failures

**Problem/Goal:** Investigate missing sessions and near-empty saved days. A previous-day file marked audited was discarded on startup even when newer activity had been added after its audit checkpoint. Older imports/audits could regress history; recovery blocked sampling; scheduled audits ran immediately after morning startup; process checks matched unrelated main.py programs; a busy dashboard port could end a newly started tracker; resume persistence errors could leave sampling suspended.

**How It Was Solved:** Preserve recovery until writer-controlled archival/rollover; use atomic archives and transactional snapshot freshness guards; choose freshest historical data; make CLI audits checkpoint-only; run recovery after sampling in a background worker; schedule the next clock occurrence; hold a sidecar capture lock with project-scoped PID checks; keep capture alive when the web port is occupied; clear suspended state in resume cleanup; add private rotating startup/error/health logs and route the tracker batch file through the standard launcher.

**Validation:** 106 isolated Python tests passed, including 13 new reliability regressions and a real two-process lock check. Power and provider behavior is synthetic/mocked; no real shutdown, sleep or audit transmission was performed. The currently running tracker needs a restart to load these changes. Missing historic observations were not invented or rewritten.

**Files Modified/Added:**

- `.gitignore`
- `ARCHITECTURE.md`
- `CORE_ARCHITECTURE_AND_FEATURES.md`
- `FEATURE_EXPLAINER_AND_LEARNINGS.md`
- `IMPLEMENTATION_NOTES.md`
- `README.md`
- `ROADMAP.md`
- `core/auditor.py`
- `core/history.py`
- `core/power_events.py`
- `core/runtime.py`
- `core/sensory_engine.py`
- `core/snapshots.py`
- `core/storage.py`
- `main.py`
- `start_tracker.bat`
- `tests/test_capture_reliability.py`
- `tests/test_lifecycle.py`
- `web/services/timeline_service.py`

### [2026-10-07] — Live computer sessions, dashboard accuracy, controls and documentation

**Problem/Goal:** Make active/work numbers and focus descriptions trustworthy, add a current computer-use timer and complete session history, repair the goals layout, and deliver the authorized corrections/range/goals foundation with clear privacy/access behavior.

**How It Was Solved:** Added UTC interval identities, anonymous exclusion continuity, shared classification/clipping, SQLite history mirroring, independent work intent, corrections/future rules, whole-day goals, range filtering, factual metrics, and exact masked audit previews. Added mandatory LAN pairing/token checks and environment credential loading. Added passive Windows power boundaries, cross-day computer sessions, a live hero and Sessions tab. Refined goals presets/editing/duplicate protection, responsive layout, command navigation, themes and accents. Synchronized all eight repository documentation files; private generated reports remain ignored.

**Validation:** 93 Python tests passed in the latest release check, plus JavaScript syntax/diff checks and isolated synthetic desktop/390px mobile interactions. Passive Windows listener lifecycle and synthetic shutdown/sleep mappings were tested. No physical sleep/shutdown or real audit transmission was triggered. Remaining limitations are documented; SQLite-only capture, full rule editor, trends, goal alerts and the larger roadmap are not claimed as shipped.

**Files Modified/Added:**

- `.env.example`
- `.gitignore`
- `AGENT_HANDOVER_AND_CHANGELOG.md`
- `ARCHITECTURE.md`
- `CORE_ARCHITECTURE_AND_FEATURES.md`
- `FEATURE_EXPLAINER_AND_LEARNINGS.md`
- `IMPLEMENTATION_NOTES.md`
- `README.md`
- `ROADMAP.md`
- `SECURITY_REVIEW.md`
- `config.json`
- `core/auditor.py`
- `core/classification.py`
- `core/config.py`
- `core/distillation.py`
- `core/history.py`
- `core/power_events.py`
- `core/privacy.py`
- `core/queries.py`
- `core/sensory_engine.py`
- `core/sessions.py`
- `core/storage.py`
- `main.py`
- `tests/test_computer_session_lifecycle.py`
- `tests/test_dashboard_integrity.py`
- `tests/test_end_to_end.py`
- `tests/test_fragmentation.py`
- `tests/test_history_queries.py`
- `tests/test_sensory.py`
- `tests/test_sessions.py`
- `tests/test_web_api.py`
- `web/app.py`
- `web/query_params.py`
- `web/routers/audit.py`
- `web/routers/preferences.py`
- `web/routers/sessions.py`
- `web/routers/status.py`
- `web/routers/stream.py`
- `web/routers/timeline.py`
- `web/schemas/timeline.py`
- `web/security.py`
- `web/services/timeline_service.py`
- `web/static/css/components.css`
- `web/static/css/dashboard.css`
- `web/static/css/tokens.css`
- `web/static/index.html`
- `web/static/js/api.js`
- `web/static/js/app.js`
- `web/static/js/components/appearance.js`
- `web/static/js/components/audit_preview.js`
- `web/static/js/components/command_palette.js`
- `web/static/js/components/computer_sessions.js`
- `web/static/js/components/correction_editor.js`
- `web/static/js/components/daily_goals.js`
- `web/static/js/components/day_ribbon.js`
- `web/static/js/components/metrics_card.js`
- `web/static/js/components/nav_bar.js`
- `web/static/js/components/settings_viewer.js`
- `web/static/js/components/timeline_stream.js`
- `web/static/js/state.js`

### Historical entries

The following dated entries describe their original releases. Their thresholds, paths, claims, and validation results are historical; use the current references above for development.

### [2026-09-16] — 12-Hour Clock (AM/PM) Migration & Single-Line Timeline Layout

#### 1. Full-Stack 12-Hour Clock (AM/PM) Presentation
- **Problem**: Time ranges throughout the system were formatted in 24-hour military time (e.g., `06:32`, `14:35`, `21:00`), which felt technical rather than executive.
- **How It Was Fixed**:
  - Implemented `format_time_12h(time_str)` in [core/distillation.py](../core/distillation.py) to reliably transform 24-hour strings into `hh:mm AM/PM` (e.g. `"14:35"` $\to$ `"02:35 PM"`).
  - Added matching `formatTime12h()` in [web/static/js/state.js](../web/static/js/state.js).
  - Updated Day Ribbon axis markers in [web/static/js/components/day_ribbon.js](../web/static/js/components/day_ribbon.js) to `4 AM, 8 AM, 12 PM, 4 PM, 8 PM, 12 AM, 4 AM`.
  - Updated timeline intervals, popovers, and phase headers in [web/static/js/components/timeline_stream.js](../web/static/js/components/timeline_stream.js) and [web/services/timeline_service.py](../web/services/timeline_service.py).
  - Updated terminal status output in [main.py](../main.py).
- **Files Modified**: [core/distillation.py](../core/distillation.py), [web/services/timeline_service.py](../web/services/timeline_service.py), [web/static/js/state.js](../web/static/js/state.js), [web/static/js/components/day_ribbon.js](../web/static/js/components/day_ribbon.js), [web/static/js/components/timeline_stream.js](../web/static/js/components/timeline_stream.js), [web/static/js/components/nav_bar.js](../web/static/js/components/nav_bar.js), [main.py](../main.py), [tests/test_distillation_games.py](../tests/test_distillation_games.py).

#### 2. Timeline Time Column Single-Line Layout
- **Problem**: When 12-hour intervals with AM/PM (`[06:32 AM – 06:34 AM]`) were rendered, the `.timeline-time-col` width of `110px` caused the end timestamp to wrap to a second line.
- **How It Was Fixed**:
  - In [web/static/css/components.css](../web/static/css/components.css), increased `.timeline-time-col` width to `175px`, added `white-space: nowrap;`, adjusted font sizing to `11.5px` and optimized letter spacing for crisp, single-line alignment on desktop and mobile.
- **Files Modified**: [web/static/css/components.css](../web/static/css/components.css).

### [2026-09-14] — Comprehensive System Hardening, DST Immunity & Meeting Detection

#### 1. DST & Clock Jump Immunity (Monotonic & UTC Timing)
- **Problem**: Daylight Saving Time shifts and NTP clock corrections caused `gap_seconds` to calculate as negative or phantom 1-hour sleep gaps, breaking the 04:00 AM biological day anchor.
- **How It Was Fixed**:
  - Replaced `time.time()` with `time.monotonic()` in [core/sensory_engine.py](../core/sensory_engine.py) for strict delta tick measurement.
  - Migrated all storage gap calculations in [core/storage.py](../core/storage.py) to use UTC-aware `datetime.now(timezone.utc)`. Clamped negative deltas to 0.
- **Files Modified**: [core/sensory_engine.py](../core/sensory_engine.py), [core/storage.py](../core/storage.py).

#### 2. Silent Screen-Share & Meeting Recognition
- **Problem**: Users in 2-hour Zoom/Teams meetings with muted mics/speakers were flagged as AFK after 3 minutes because `GetLastInputInfo` detected zero mouse/keyboard input and `pycaw` heard no audio.
- **How It Was Fixed**:
  - Added `meeting_idle_threshold_seconds = 1800`, `meeting_processes`, and `meeting_keywords` to [core/config.py](../core/config.py) and [config.json](../config.json).
  - Implemented `is_meeting_active()` in [core/sensory_engine.py](../core/sensory_engine.py). If a meeting app is in the foreground, the idle threshold automatically relaxes to 1800s (30m), completely eliminating false AFK drops during silent presentations.
- **Files Modified**: [core/sensory_engine.py](../core/sensory_engine.py), [core/config.py](../core/config.py), [config.json](../config.json), [tests/test_sensory.py](../tests/test_sensory.py).

#### 3. 04:00 AM Rollover Race Condition Fix
- **Problem**: If the daemon was running during the 04:00 AM biological cutoff, the day-change callback occasionally triggered after the storage engine had already flushed and reset `current_data` to today's blank schema, resulting in auditing an empty day.
- **How It Was Fixed**:
  - In [main.py](../main.py), `on_day_change()` now verifies if `current_data` has already rolled over. If it has, it safely retrieves the concluded day's payload from `storage.get_data_for_date(yesterday_str)` before passing it to the Gemini auditor.
- **Files Modified**: [main.py](../main.py), [core/storage.py](../core/storage.py), [tests/test_storage.py](../tests/test_storage.py).

#### 4. Web Dashboard Memory Leaks & Historical State
- **Problem**: Leaving the web dashboard open for long periods caused memory leaks due to un-memoized re-renders on every 1s SSE tick. Additionally, selecting a historical date in the UI left the top-level KPI cards frozen on "today's" live numbers.
- **How It Was Fixed**:
  - Upgraded `GET /api/v1/status` to accept a `?date=YYYY-MM-DD` query parameter in [web/routers/status.py](../web/routers/status.py) and [web/services/timeline_service.py](../web/services/timeline_service.py).
  - Implemented strict memoization hashing in `web/static/js/components/nav_bar.js` to bypass DOM wipes if state hasn't changed.
  - Updated `web/static/js/app.js` SSE listener to ignore live ticks if `selectedDate !== 'today'`.
  - Added full support for `activeAppFilter` in `web/static/js/state.js` and `web/static/js/components/timeline_stream.js` with observer cleanup.
  - Fixed 03:55-04:05 AM negative span rendering in `web/static/js/components/day_ribbon.js`.
  - Synchronized static labels in `web/static/js/components/settings_viewer.js`.
- **Files Modified**: [web/routers/status.py](../web/routers/status.py), [web/services/timeline_service.py](../web/services/timeline_service.py), [web/static/js/api.js](../web/static/js/api.js), [web/static/js/app.js](../web/static/js/app.js), [web/static/js/state.js](../web/static/js/state.js), [web/static/js/components/nav_bar.js](../web/static/js/components/nav_bar.js), [web/static/js/components/timeline_stream.js](../web/static/js/components/timeline_stream.js), [web/static/js/components/day_ribbon.js](../web/static/js/components/day_ribbon.js), [web/static/js/components/settings_viewer.js](../web/static/js/components/settings_viewer.js), [tests/test_web_api.py](../tests/test_web_api.py).

#### 5. Browser Title Ghosting & Launcher Hardening
- **Problem**: Rapid Alt-Tabbing occasionally caught Chrome's window handle before the tab title updated, logging the previous tab's title. Launchers failed if Python 3.10-3.14 (non-3.13) was installed.
- **How It Was Fixed**:
  - Added a 50ms settle-time debounce check for browser processes in [core/sensory_engine.py](../core/sensory_engine.py).
  - Expanded [launch_tracker.vbs](launch_tracker.vbs) to scan `%LOCALAPPDATA%\Programs\Python` for Python310 through Python314.
  - Hardened [stop_tracker.bat](stop_tracker.bat) with PowerShell `Win32_Process` CommandLine filtering to ensure only daemon processes are stopped.
- **Files Modified**: [core/sensory_engine.py](../core/sensory_engine.py), [launch_tracker.vbs](launch_tracker.vbs), [stop_tracker.bat](stop_tracker.bat).

### [2026-09-13] — Critical Reliability Fixes & Handover System

#### 1. Fixed Midnight Rollover Deadlock (Activity Dropping)
- **Problem**: When the daemon ran continuously overnight past 00:00, `record_activity` detected `current_data["date"] != today_str` and immediately flushed and returned. If the day change audit callback failed (e.g. offline, rate limit), `current_data["date"]` remained yesterday's date. As a result, **every subsequent 5-second tick returned immediately**, causing the tracker to silently drop all activity for the new day.
- **How It Was Fixed**:
  - In [core/storage.py](../core/storage.py), implemented self-healing day rollover:
  - When `current_data["date"] != today_str`, the storage engine automatically archives yesterday's accumulated data to `data/archive/activity_{prev_date}.json`, resets `self.current_data` to today's schema, and immediately continues recording the tick without returning early.
- **Files Modified**: [core/storage.py](../core/storage.py), [tests/test_storage.py](../tests/test_storage.py).

#### 2. Fixed False 24-Hour Sleep Gap on Minor Clock Skew / Jitter
- **Problem**: In [core/distillation.py](../core/distillation.py), gap calculation assumed that whenever `next_start_m < cur_end_m`, it **must** be a midnight crossing (`1440 - cur_end_m + next_start_m`). If application switches or clock adjustments caused `next_start_m` to be even 1 minute earlier during daytime (e.g. 14:05 vs 14:04), this produced a delta of 1439 minutes, injecting a phantom **23 hour and 59 minute `[⏸️ Overnight Sleep / Offline Gap]`** into the middle of the afternoon!
- **How It Was Fixed**:
  - Created `compute_time_gap_minutes(prev_end_m, next_start_m)`:
    - If `next_start_m >= prev_end_m`: returns normal difference `next_start_m - prev_end_m`.
    - Only treats `next_start_m < prev_end_m` as midnight wrap-around if `prev_end_m >= 1200` (20:00+) and `next_start_m <= 480` (08:00-).
    - If `next_start_m < prev_end_m` during daytime, clamps the gap to `0`.
  - Applied this to both AFK sleep-pause decomposition and inter-session gap checks.
- **Files Modified**: [core/distillation.py](../core/distillation.py), [tests/test_distillation_games.py](../tests/test_distillation_games.py).

#### 3. Safety Pre-Archive Backup on Boot Recovery
- **Problem**: In [main.py](../main.py), when recovering an un-audited previous day's data after a power cut, if the Gemini API call failed (e.g., computer booted without Wi-Fi), the exception was caught, but `archive_day` was never called. Seconds later, the first tick of today's sensory engine would flush today's blank schema over `temp_today.json`, **permanently destroying yesterday's un-audited activity log**.
- **How It Was Fixed**:
  - In [core/storage.py](../core/storage.py), `check_for_unaudited_previous_day` now immediately writes a safety pre-archive copy to `data/archive/activity_{file_date}_raw.json` as soon as un-audited data is discovered.
  - Even if network or LLM fails, raw activity is guaranteed safe on disk.
- **Files Modified**: [core/storage.py](../core/storage.py), [main.py](../main.py), [tests/test_storage.py](../tests/test_storage.py).

#### 4. Resend Plain-Text Multipart Email Deliverability
- **Problem**: In [core/delivery.py](../core/delivery.py), `send_email` dispatched HTML-only payloads via Resend. Modern spam filters (SpamAssassin, Gmail, Outlook) penalize HTML emails without an alternative plain-text part, causing reports to trigger spam/promotions filters.
- **How It Was Fixed**:
  - Injected `text=result.report_markdown` into both the `resend.Emails.send()` SDK call and the REST API fallback payload.
- **Files Modified**: [core/delivery.py](../core/delivery.py).

#### 5. Focus Guardian Technical Creator Whitelisting
- **Problem**: [core/guardian.py](../core/guardian.py) checked titles for keywords like `"tutorial"`, `"course"`, `"lecture"`. High-value technical creators (e.g. *ThePrimeagen, Fireship, Andrej Karpathy, 3Blue1Brown, Lex Fridman*) often do not include "tutorial" in their video titles, causing false distraction nudges during programming lectures.
- **How It Was Fixed**:
  - Added `whitelisted_channels` to [core/config.py](../core/config.py) and [config.json](../config.json).
  - Updated `FocusGuardian.is_educational_content()` to check both educational keywords and whitelisted creators.
- **Files Modified**: [core/config.py](../core/config.py), [config.json](../config.json), [core/guardian.py](../core/guardian.py), [tests/test_guardian.py](../tests/test_guardian.py).

#### 6. Windows CoreAudio Background Playback Detection (`pycaw`)
- **Problem**: Smart Media Awareness previously only inspected the *foreground* window title. When listening to background audio (Spotify, podcast in a minimized tab, lecture on second monitor) while taking handwritten notes, keyboard/mouse idle exceeded 3 minutes and triggered false AFK flags.
- **How It Was Fixed**:
  - Integrated `pycaw` to query Windows CoreAudio sessions (`session.State == 1`).
  - When keyboard/mouse is idle, `check_active_audio_playback()` verifies whether audio is actively rendering through speakers/headphones.
  - If active audio is detected, the idle threshold automatically relaxes to `audio_idle_threshold_seconds` (default: 30 minutes / 1800s), completely eliminating false AFK tags.
- **Files Modified**: [core/sensory_engine.py](../core/sensory_engine.py), [core/config.py](../core/config.py), [config.json](../config.json), [requirements.txt](requirements.txt), [tests/test_sensory.py](../tests/test_sensory.py).

#### 7. Morning Launchpad (Next-Day Startup Directives)
- **Problem**: Morning startup paralysis—starting work the next day often suffers from not having immediate, concrete next steps on where yesterday's work left off.
- **How It Was Fixed**:
  - In [core/distillation.py](../core/distillation.py), the distillation engine extracts `closing_work_sessions` (the last active, productive files/tasks before day end) and injects them directly into the Gemini prompt under `=== 🚀 CLOSING WORK SESSIONS (MORNING LAUNCHPAD CONTEXT) ===`.
  - Section 9 of the prompt now mandates:
    `- 🚀 Tomorrow Morning Launchpad (3 Concrete Next Steps): Formulate exactly 3 low-friction, immediate first steps to execute tomorrow morning based on where today's work concluded.`
- **Files Modified**: [core/distillation.py](../core/distillation.py), [tests/test_distillation.py](../tests/test_distillation.py).

#### 8. Late-Night Session Continuity Bridge (`--status` & `--yesterday`)
- **Problem**: When working past midnight (e.g. 00:35 AM), `--status` restarted from 00:00, making it look like the ongoing late-night session starting at 22:30 had vanished.
- **How It Was Fixed**:
  - In [core/storage.py](../core/storage.py), added `get_yesterday_data()`.
  - In [main.py](../main.py), when inspecting `--status` in early morning hours ($< 05:00$ AM), the dashboard automatically bridges yesterday's late-evening blocks across midnight into today's timeline:
    `🌙 Continuous Night Sprint: [21:05 - 00:51] │ Active Work Across Midnight: 2h 40m`
    Shows `─── 🌙 Yesterday Late-Night Flow ───` followed by `─── ☀️ Today (00:00 - Present) ───`.
  - Added `--yesterday` flag to inspect yesterday's full 24-hour audit dashboard anytime.
  - Added `--hours <N>` flag to inspect the last $N$ hours spanning midnight.
- **Files Modified**: [core/storage.py](../core/storage.py), [main.py](../main.py), [tests/test_storage.py](../tests/test_storage.py).

#### 9. Custom Title Aliasing & Ignored Titles (`custom_title_masks` & `ignored_titles`)
- **Goal/Problem**: Allow user to ignore any chosen programs or website URLs, or mask sensitive websites/domains with custom aliases (e.g. `"Doing Something Strange"`) so they are tracked without exposing actual URLs, titles, or domains to Gemini, or completely dropped via `ignored_titles`.
- **How It Was Solved**:
  - Added `ignored_titles` and `custom_title_masks` to `PrivacyConfig` in [core/config.py](../core/config.py).
  - Updated `SensoryEngine.get_active_window_info()` in [core/sensory_engine.py](../core/sensory_engine.py) to check `ignored_titles` and substitute `custom_title_masks`.
  - Added user custom masks in [config.json](../config.json) mapping user private domains to `"Doing Something Strange"`.
  - Added comprehensive test in [tests/test_sensory.py](../tests/test_sensory.py).
- **Files Modified**: [core/config.py](../core/config.py), [core/sensory_engine.py](../core/sensory_engine.py), [config.json](../config.json), [tests/test_sensory.py](../tests/test_sensory.py).

#### 10. CoreAudio `pycaw` Background Thread COM Initialization Fix
- **Problem**: `AudioUtilities.GetAllSessions()` failed with `OSError: [WinError -2147221008] CoInitialize has not been called` when executed from the sensory engine's background thread, causing active audio playback detection to silently return `(False, None)` on every background tick.
- **How It Was Fixed**:
  - In [core/sensory_engine.py](../core/sensory_engine.py), wrapped `check_active_audio_playback` with `ctypes.windll.ole32.CoInitialize(None)` and `CoUninitialize()` so it reliably queries CoreAudio sessions on any worker thread.
  - Added unit test in [tests/test_sensory.py](../tests/test_sensory.py) executing audio detection inside a background thread.
- **Files Modified**: [core/sensory_engine.py](../core/sensory_engine.py), [tests/test_sensory.py](../tests/test_sensory.py).

#### 11. Fixed Active Day Tracking Data Wipe on Past Day Archiving
- **Problem**: In [core/storage.py](../core/storage.py), `archive_day` checked `if day_date != today_str: self.current_data = self._default_schema()`. If past day data was archived after today's session began (e.g. boot recovery or on-demand audit), today's accumulated active metrics were completely wiped to 0 seconds.
- **How It Was Fixed**:
  - In [core/storage.py](../core/storage.py), updated `archive_day` to only reset `self.current_data` if `self.current_data.get("date") == day_date`. If `current_data` is already tracking today, today's metrics are strictly preserved.
  - In `retroactive_reassign_last_window_to_afk`, ensured it only deducts from work blocks, never `System` sleep blocks.
  - Fixed gap start timestamp calculation when `timeline_blocks` is initially empty.
- **Files Modified**: [core/storage.py](../core/storage.py), [tests/test_storage.py](../tests/test_storage.py).

#### 12. Fixed Focus Guardian Substring Collision on Cloud Storage (`x.com` vs `dropbox.com`)
- **Problem**: `identify_distraction_platform` checked `kw in target_str`. Because `"x.com"` was matched as a raw substring, browsing `dropbox.com`, `box.com`, `tax.com`, or viewing code files like `index.common.js` falsely triggered Twitter distraction alerts.
- **How It Was Fixed**:
  - In [core/guardian.py](../core/guardian.py), used a domain boundary regex so `"x.com"` only matches standalone domains and URLs.
  - Refined educational keywords in [core/config.py](../core/config.py) and [config.json](../config.json) from bare `"talk"` to `"tech talk"`, `"ted talk"`, `"conference talk"`, preventing general talk shows from being whitelisted as study material.
- **Files Modified**: [core/config.py](../core/config.py), [config.json](../config.json), [core/guardian.py](../core/guardian.py), [tests/test_guardian.py](../tests/test_guardian.py).

### [2026-09-13] — Edge-Case Hardening & Timeline Bug Fixes

#### 6. The "Spotify Trap" (Audio Idle Threshold Isolation)
- **Problem**: When audio played (via `pycaw`), the sensory engine relaxed the idle threshold from 3 minutes to 30 minutes to accommodate meetings/videos. However, if Spotify, Apple Music, or a podcast played in the background while the user walked away or fell asleep, the tracker logged up to 30 minutes of idle time as active work in whatever IDE or editor was left in the foreground.
- **How It Was Fixed**:
  - In [core/sensory_engine.py](../core/sensory_engine.py), distinguished between **foreground audio** (audio process matches foreground window process or media player/browser) and **background audio** (e.g. Spotify playing while IDE is in foreground).
  - When user input is idle $\ge 180$s with background audio playing, the tracker flags AFK, retroactively deducts the initial 180s from the foreground app, and records the interval as `AFK: 🎧 Background Audio ({clean_audio_proc})`. Only active foreground media playback relaxes the idle threshold to 1800s.
- **Files Modified**: [core/sensory_engine.py](../core/sensory_engine.py), [tests/test_sensory.py](../tests/test_sensory.py), [tests/test_fixes_edge_cases.py](../tests/test_fixes_edge_cases.py).

#### 7. IDE Absolute File Path & Username Privacy Leakage Scrubber
- **Problem**: Windows IDE titles (VS Code, JetBrains, Antigravity IDE) often include full absolute paths (e.g. `C:\Projects\ActivityTracker\core\sensory_engine.py - Visual Studio Code` or `C:\Users\Example\...`). This leaked raw system paths and the user's OS username into raw activity JSON files and into the prompt sent to Google Gemini.
- **How It Was Fixed**:
  - Implemented `_scrub_file_paths(title: str)` in [core/sensory_engine.py](../core/sensory_engine.py) and [main.py](../main.py).
  - Systematically scrubs `USERPROFILE` (`C:\Users\Example\`), Windows drive paths (`C:\...\folder\file.ext` $\rightarrow$ `folder\file.ext`), Unix paths, and the raw OS username before window titles enter storage or Gemini prompts.
- **Files Modified**: [core/sensory_engine.py](../core/sensory_engine.py), [main.py](../main.py), [tests/test_fixes_edge_cases.py](../tests/test_fixes_edge_cases.py).

#### 8. The "Biological Day" (04:00 AM Anchor)
- **Problem**: Natural developer work patterns frequently run past midnight. The strict 00:00 calendar cutoff split a single cohesive late-night coding sprint across two separate daily files, skewing flow metrics and generating premature/fragmented audits.
- **How It Was Fixed**:
  - Added `day_boundary_cutoff_hour = 4` to `ScheduleConfig`, `StorageConfig`, and [config.json](../config.json).
  - Implemented `get_logical_date(now, cutoff_hour=4)` in [core/storage.py](../core/storage.py).
  - Updated `_get_today_str()`, `get_yesterday_data()`, and daemon day rollover checks in [core/sensory_engine.py](../core/sensory_engine.py) to rollover at 04:00 AM instead of 00:00 midnight. Late-night sessions from 22:00 to 03:59 stay intact in that night's chronicle.
- **Files Modified**: [core/config.py](../core/config.py), [config.json](../config.json), [core/storage.py](../core/storage.py), [core/sensory_engine.py](../core/sensory_engine.py), [tests/test_fixes_edge_cases.py](../tests/test_fixes_edge_cases.py).

#### 9. Terminal Daily Status Timeline Truncation Bug
- **Problem**: `python main.py --status` displayed aggregate statistics correctly, but in the timeline stream it only printed the last 20–25 minutes of activity because line 362 had a hardcoded slice: `for item in merged_today[-25:]: print_item(item)`. The prior 6 hours of work were completely hidden from view.
- **How It Was Fixed**:
  - Removed the hardcoded `[-25:]` slice from [main.py](../main.py).
  - Added session phase banners (`🌙 Night & Pre-Dawn Hours`, `🌅 Morning Session`, `☀️ Midday & Afternoon Focus`, `🌆 Evening Wind-Down`, `🌙 Late-Night Sprint`) for fast scannability.
  - Added optional `--limit <N>` argument to allow users to cap entries if they desire, defaulting to full 24-hour timeline display.
- **Files Modified**: [main.py](../main.py), [core/config.py](../core/config.py), [config.json](../config.json), [tests/test_guardian.py](../tests/test_guardian.py).

#### 13. Segregated Productive Work from Gaming in Notification Delivery
- **Problem**: Notifications, summary toasts, Discord embeds, and Telegram messages reported `formatted_screen_time` as **"Work Time"**, which included all gaming hours (e.g. Factorio), contradicting the gaming segregation requirement.
- **How It Was Fixed**:
  - In [core/distillation.py](../core/distillation.py), computed and exported `productive_work_seconds` and `formatted_work_time`.
  - In [core/auditor.py](../core/auditor.py), [core/delivery.py](../core/delivery.py), clearly reported `Work: {work_fmt} | Gaming: {gaming_fmt} | AFK: {afk_fmt}` across toast, Discord, and Telegram.
  - Relaxed Focus Score regex in `auditor.py` to allow markdown formatting (`**8.5**/10`).
- **Files Modified**: [core/distillation.py](../core/distillation.py), [core/auditor.py](../core/auditor.py), [core/delivery.py](../core/delivery.py), [tests/test_distillation.py](../tests/test_distillation.py).

#### 14. Fixed Overnight Sleep Gaps for Early Sleepers and Late Risers
- **Problem**: `compute_time_gap_minutes` strictly required `prev_end_m >= 1200` (20:00+) and `next_start_m <= 480` (08:00-). Retiring at 19:30 or waking up at 08:30 clamped the entire sleep gap to 0 minutes.
- **How It Was Fixed**:
  - In [core/distillation.py](../core/distillation.py), updated wrap-around calculation to allow realistic evening-to-morning spans while continuing to prevent 1-15m daytime clock jitter.
  - Pruned bare `"repack"` from `GAME_KEYWORDS` to prevent `git repack` and `rpm repack` from being classified as video games.
- **Files Modified**: [core/distillation.py](../core/distillation.py), [tests/test_distillation_games.py](../tests/test_distillation_games.py).

#### 15. System Tray Auto-Report Schedule & "View Today's Status" Action
- **Problem**: Running with `--tray` blocked on `tray_app.run()`, bypassing the scheduled 21:00 auto-audit loop entirely, and the tray menu had no way to view real-time status.
- **How It Was Fixed**:
  - In [main.py](../main.py), moved scheduled report checking into a background daemon worker thread so it fires whether running in headless or tray mode.
  - Added "View Today's Status" menu action in [core/tray.py](../core/tray.py).
  - In [main.py](../main.py), filtered today's timeline when `--hours` is specified and rendered `⏸️` for System sleep gaps.
- **Files Modified**: [main.py](../main.py), [core/tray.py](../core/tray.py).

#### 16. Context-Thrashing & Attention Fragmentation Index (Vibe Coding Aware)
- **Goal/Problem**: Distinguish high-friction, fragmented distraction (e.g. rapid jumping between social media, YouTube, and IDE) from deep flow states and modern high-speed AI-assisted "vibe coding" (rapid loops between Cursor/VS Code, terminal, AI chatbots like Claude/ChatGPT, and localhost).
- **How It Was Solved**:
  - In [core/distillation.py](../core/distillation.py), implemented `compute_fragmentation_metrics()`:
    - Filters out AFK and System sleep blocks.
    - Counts app-level transitions and in-app window/tab switches.
    - Added `is_dev_ai_activity()` toolchain clustering recognizing modern vibe-coding workflows (`cursor`, `windsurf`, `zed`, `code`, `antigravity`, `terminal`, `warp`, `chatgpt`, `claude`, `localhost`, `github`, etc.).
    - Calculates switching velocity normalized to 10 minutes of active screen time.
    - Divides the timeline into 10-minute active buckets with vibe-aware tolerances:
      - **Deep Flow State 🌊** ($\le 10$ switches / 10m).
      - **Active Vibe Coding Flow ⚡🤖 / Balanced Focus ⚖️** ($10.1 - 35$ switches / 10m, or up to $50$ switches / 10m when $>35\%$ switches are dev/AI tools).
      - **High-Frequency Multitasking 🔀** ($35.1 - 38$ switches / 10m in non-dev apps).
      - **High Context-Thrashing ⚡** ($> 38$ switches / 10m in non-dev apps or $> 50$ in dev).
    - Extracts the longest uninterrupted focus block in a single application.
  - Injected `=== ⚡ COGNITIVE FLOW & ATTENTION FRAGMENTATION ===` telemetry and evaluation instructions into `build_audit_prompt()`.
  - In [main.py](../main.py), enhanced `print_status()` with a live **"⚡ ATTENTION FLOW & COGNITIVE STABILITY"** card displaying the cognitive state badge, switching velocity, flow distribution percentages, and longest flow block.
  - Added comprehensive test suite in [tests/test_fragmentation.py](../tests/test_fragmentation.py) (8 tests covering pure flow, rapid thrashing, AFK exclusion, high-speed vibe coding at 35 switches/10m, and prompt integration).
- **Files Modified**: [core/distillation.py](../core/distillation.py), [main.py](../main.py), [tests/test_fragmentation.py](../tests/test_fragmentation.py).

#### 17. Professional Web Dashboard & Distilled Supabase Cloud Sync
- **Goal/Problem**: Modernize The Silent AI Daily Auditor into a local-first, interactive web ecosystem with real-time SSE streaming and an optional quota-protected cloud sync layer, without freezing FastAPI with blocking Win32 ctypes calls or destroying the Supabase free tier.
- **How It Was Solved**:
  - Implemented thread-safe `SSEBroadcastHub` bridging `SensoryEngine` background worker thread with FastAPI's `asyncio` event loop via `loop.call_soon_threadsafe()`.
  - Built `TimelineService` with Windows `os.replace` lock-contention resilience (handling `PermissionError` and `JSONDecodeError` by falling back to in-memory snapshots).
  - Built pure Vanilla HTML5 + modern CSS custom property tokens + modular ES6 JavaScript frontend (0 node_modules, 0 npm dependencies, zero build steps).
  - Features real-time hero cards, live active foreground banner with pulsing indicator, Cognitive Stability card (Attention Fragmentation Index, Vibe Flow badges, switches/10m velocity, multi-segment flow bar), Category Allocation progress bars, Top Applications breakdown, and chronological session phase stream.
  - Implemented slide-in Executive Audit Report drawer with client-side markdown formatting and one-click markdown copy.
  - Implemented `core/cloud_sync.py` and `web/supabase/schema.sql` syncing ONLY distilled macro-sessions (~20-40 rows/day) and 1 daily chronicle row (< 365 rows/year) with offline-resilient queuing in `data/pending_sync.json`.
  - Added `--web` standalone option, daemon thread web server auto-launch, "Open Web Dashboard" menu item in system tray, and `start_auditor.bat`.
  - Added comprehensive test suite in [tests/test_web_api.py](../tests/test_web_api.py).
#### 18. Timeline Stream UI Overhaul & Mobile 2-Line Row Layout
- **Goal/Problem**: When filtering by categories (e.g. `Utilities & Downloads`), the single-row timeline header squished the dynamic filter badge into an awkward 2-line pill and compressed the "Jump to Now" button so severely that its text fractured into a vertical 3-line column (`Jump \n to \n Now`). On narrow mobile screens (<768px), process titles had only 40% width.
- **How It Was Solved**:
  - Decoupled the header into `.timeline-header-main` (Title, Badges, Density, Jump) and `.timeline-filter-bar` (Category indicator, clear button, reset link) spanning the full width underneath.
  - Added `white-space: nowrap; flex-shrink: 0;` to `.timeline-jump-btn` to prevent text splitting.
  - Implemented mobile 2-line responsive row layout at `max-width: 768px` in `components.css`: Line 1 displays Process Name & category badge at 100% width; Line 2 displays duration badge, timestamp interval, and relative time pill.
  - Added high-specificity `height: auto !important; min-height: 38px;` override for `.density-compact` on mobile.
- **Files Modified**: `web/static/js/components/timeline_stream.js`, `web/static/css/components.css`, `FEATURE_EXPLAINER_AND_LEARNINGS.md`.

#### 19. Python Function-Level Name Binding Fix & Daemon Auto-Tracking
- **Goal/Problem**: The tracker daemon failed to boot with `UnboundLocalError: cannot access local variable 'threading' where it is not associated with a value` at line 622 because a late `import threading` was placed inside `main()`. Furthermore, running `python main.py --web` only launched the web server and failed to boot the background sensory engine if it wasn't already running.
- **How It Was Solved**:
  - Hoisted `import threading` to the top-level module imports in `main.py`, fixing Python's compile-time function-level name binding trap (Bug Clue 12).
  - In `main.py`, enhanced `--web` to automatically spawn the sensory engine daemon in a daemon thread if no active PID lock is detected, guaranteeing tracking runs out-of-the-box.
- **Files Modified**: [main.py](../main.py), `FEATURE_EXPLAINER_AND_LEARNINGS.md`.

#### 20. CLI Live Watch Mode & ActivityStorage Dynamic Reload (`storage.reload()`)
- **Goal/Problem**: `status.bat` was static. Adding a live watch loop (`--status --watch`) caused the terminal to clear (`cls`) and immediately exit to `Press any key to continue . . .` with a completely black/empty screen because `ActivityStorage` lacked a public `_load_or_init()` or `reload()` method, throwing `AttributeError`.
- **How It Was Solved**:
  - In [core/storage.py](../core/storage.py), implemented thread-safe `reload()` and alias `_load_or_init()` that re-reads `data/temp_today.json` under `self._lock` and updates `self.current_data`.
  - In [main.py](../main.py), wrapped the watch loop in a defensive `try / except Exception as e:` block with `traceback.print_exc()` to ensure crashes never vanish behind `cls`.
  - Added calendar yesterday fallback in `storage.get_yesterday_data()` so unit tests and midnight queries seamlessly locate archives across the 04:00 AM biological boundary.
  - Documented in Bug Clue 13 in `FEATURE_EXPLAINER_AND_LEARNINGS.md`.
- **Files Modified**: [core/storage.py](../core/storage.py), [main.py](../main.py), [status.bat](status.bat), all documentation files.

---

## Verification and current limits

| Feature | Release verification | Limit |
| --- | --- | --- |
| Capture, UTC, AFK and excluded continuity | Python regression fixtures | Actual presence is not measured; legacy minute data approximate |
| Current session and history | Cross-day/power fixtures, live hero/history browser checks | Actual shutdown/sleep not forced; not uptime/screen-on/sitting |
| Windows listener | Passive lifecycle and notification mapping tests | Physical-device validation remains separate |
| Corrections, rules and goals | API/persistence/precedence/atomic duplicate tests, goal browser checks | Full rule UI and goal alerts pending |
| Ribbon, shared scope and layout | API clipping tests, desktop and 390px synthetic interaction checks | Trends, separate lanes and treemap pending |
| Audit preview/checkpoint | Mocked snapshot/expiry/concurrent capture tests | Scheduled/CLI flows separate; no real provider/delivery validation |
| LAN access and privacy | Authentication/origin/masking tests; targeted 40-commit scan | HTTP unencrypted; scan is bounded, not exhaustive |
| Python / JavaScript | 106 Python tests passed on 2026-10-15; prior frontend syntax checks passed | Rerun after future changes; count is a dated result |
| Startup / recovery integrity | Overnight reload, stale checkpoint, background recovery, schedule, busy-port and atomic lock regression tests | Restart required; no external process supervisor or physical boot test |

## Known operational details

- Defaults: five-second sampling, 180-second idle, 1800-second foreground-audio/call relaxation, 30-second audit noise filter, 04:00 logical cutoff and scheduled audit. Installed config can differ.
- Restart tracker/web after backend/config updates; refresh browser tabs for frontend changes.
- Current session remains live while browsing earlier dates and freezes when capture stops. Gaming is a subset of Active Time.
- Capture remains JSON plus SQLite mirror. Preserve archives and back up private rules as well as databases.
- Future rules start on newly starting intervals; history backfill is explicit. Corrections may leave previously saved reports stale.
- Resend sender identity must satisfy the provider's configuration. Optional integrations need real account setup and are mocked in release tests.

## Future milestones

Use [ROADMAP.md](ROADMAP.md): finish rule management and metric/storage parity, then session trends/heatmaps, goal alerts/intents, projects/reviews, and optional privacy/mobile/integration features.

## 📝 Protocol for Future Changes (MANDATORY)

Whenever modifying code or adding features in any Antigravity session:
1. **Never commit breaking changes without running unit tests**:
   ```powershell
   python -m unittest discover -s tests -p "test_*.py"
   ```
2. **Append a new dated entry to this file**:
   - State the **Problem/Goal**.
   - State **How It Was Solved**.
   - List all **Files Modified**.
   - Update the **Verification & What Works** table.
3. **Keep documentation synchronized**: If modifying config schemas, update both `config.json` and `core/config.py`.
