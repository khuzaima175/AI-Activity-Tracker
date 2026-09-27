# System Architecture & Technical Specification

> Comprehensive deep-dive architectural specification, system designs, data flows, core algorithms, and component reference for **The Silent AI Daily Auditor & Activity Tracker**.

---

## 1. System Overview & Philosophy

The **AI Activity Tracker** is an offline-first, local telemetry system and end-of-day narrative synthesizer designed for Windows. It provides comprehensive visibility into daily workflows, software engineering sessions, deep focus blocks, media consumption, and gaming sessions without compromising user privacy.

### Core Architectural Principles
1. **Local-First & Zero Telemetry**: Raw activity metrics, window titles, and time tallies reside strictly on local disk (`data/temp_today.json`). No third-party tracking, keystroke logging, or screen recording is ever employed.
2. **Low-Overhead Sensory Polling**: Native Win32 APIs are queried via `ctypes` at a 5-second interval, resulting in near-zero CPU and battery utilization.
3. **Single Daily LLM Synthesis**: Instead of streaming continuous telemetry over the network, local logs are distilled and compressed at day's end into a single prompt payload for Google Gemini (using `gemini-3.5-flash-lite`).
4. **Resilience to Environmental Edge Cases**: Built with UTC-anchored monotonic timers to eliminate clock skew across Daylight Saving Time (DST) shifts, system suspensions, unexpected power-offs, and late-night midnight rollovers.
5. **Zero-Build Reactive Web Client**: The accompanying web interface is delivered using pure vanilla ES6 JavaScript, HTML5, and CSS custom properties without requiring Node.js, Webpack, or external bundlers.

---

## 2. End-to-End 4-Tier Pipeline Architecture

```mermaid
flowchart TD
    subgraph TIER_1["TIER 1: Local Sensory Engine (core/sensory_engine.py)"]
        A1[Win32 GetForegroundWindow] -->|Poll 5s| B1[Sensory Engine Tick]
        A2[Win32 GetLastInputInfo] -->|Idle Check| B1
        A3[CoreAudio pycaw Audio Sessions] -->|Audio Stream Check| B1
        A4[Process & Window Matcher] -->|Meeting Detection| B1
        B1 -->|Active Foreground| C1[Activity Storage Record]
        B1 -->|Inactivity >= 3m| C2[Retroactive AFK Deduction]
        B1 -->|Distraction >= 45m| C3[Focus Guardian Nudge]
        C2 --> C1
    end

    subgraph STORAGE["Storage & Persistence Layer (core/storage.py)"]
        C1 -->|Atomic os.replace| D1[(data/temp_today.json)]
        D1 -->|PID Lock & Fast Flush| D2[data/tracker.pid]
        D1 -->|Day Rollover / Backup| D3[(data/archive/activity_YYYY-MM-DD.json)]
    end

    subgraph TIER_2["TIER 2: Data Distillation Engine (core/distillation.py)"]
        D1 -->|Schedule 21:00 or --audit-now| E1[Distillation & Noise Filter]
        E1 --> E2[Filter Micro-Switches < 15s]
        E1 --> E3[Toolchain Clustering & Macro-Sessions]
        E1 --> E4[Video Game & Media Segregation]
        E1 --> E5[Sleep & Offline Gap Detection >= 5m]
        E1 --> E6[Attention Velocity & Fragmentation Index]
        E2 & E3 & E4 & E5 & E6 --> E7[Structured Prompt Payload]
    end

    subgraph TIER_3["TIER 3: Gemini Synthesis & Dispatch (core/auditor.py, delivery.py)"]
        E7 --> F1[Google Gemini 3.5 Flash Lite API]
        F1 -->|Model Fallback Ladder| F2[Structured Markdown Report]
        F2 --> G1[Delivery Dispatcher]
        G1 -->|Inline CSS XHTML Email| H1[Resend API: Gmail / Outlook]
        G1 -->|Native Toast| H2[Windows Desktop Toast]
        G1 -->|Markdown File| H3[daily_logs/report_YYYY-MM-DD.md]
        G1 -->|Archive Concluded Day| D3
    end

    subgraph TIER_4["TIER 4: Web Platform & CLI (web/server.py, web/static/)"]
        D1 -->|Local REST & SSE Stream /api/v1/stream| I1[FastAPI Web Server :8420]
        I1 -->|Reactive Pub/Sub| J1[Web UI: 24h Ribbon, Gauge, Virtualized Timeline]
        D1 -->|Terminal CLI Query| J2[main.py --status / --watch]
        F2 -.->|Optional Cloud Sync| K1[(Supabase Postgres Database)]
        K1 -.->|TransportAdapter| J1
    end
```

---

## 3. Deep Component Specifications

### 3.1. Tier 1: Local Sensory Engine (`core/sensory_engine.py`)

The sensory engine runs in a continuous daemon thread, sampling the system every $N$ seconds (default: 5s).

#### Win32 Foreground & Inactivity Interrogation
- **Foreground Window**: Calls `user32.GetForegroundWindow()` to retrieve the `HWND`. Obtains window title text with `user32.GetWindowTextW()` and process ID via `user32.GetWindowThreadProcessId()`. Uses `psutil.Process(pid).name()` to identify the executable.
- **User Inactivity**: Interrogates `user32.GetLastInputInfo()` to extract the `dwTime` tick count of the most recent user input (keyboard or mouse).
- **Idle Delta Calculation**:
  $$\text{idle\_seconds} = \frac{\text{GetTickCount}() - \text{last\_input.dwTime}}{1000.0}$$

#### Retroactive AFK Attribution Algorithm
When a user steps away from their desk, standard threshold checking would falsely attribute the first 3 minutes of idle time to the last active application. The sensory engine solves this with retroactive attribution:
1. When `idle_seconds >= idle_threshold_seconds` (default: 180s) and the tracker was previously active:
2. The engine pauses active window logging and reallocates the initial 180s from the foreground application to `Away From Desk / Idle`.
3. Subsequent idle ticks increment AFK time directly until the user returns.

```python
# Conceptual Retroactive AFK Attribution
if idle_seconds >= self.idle_threshold:
    if not self.is_afk:
        self.is_afk = True
        # Deduct initial idle window from active application
        self.storage.retroactively_reassign_afk(self.idle_threshold)
    self.storage.record_afk_tick(tick_interval)
else:
    if self.is_afk:
        self.is_afk = False  # User returned
    self.storage.record_activity(app_name, window_title, tick_interval)
```

#### CoreAudio Inspection & Dynamic Idle Extension (`pycaw`)
To prevent false idle tagging during long video tutorials, lectures, or calls without mouse interaction:
- The engine uses `pycaw.pycaw.AudioUtilities.GetAllSessions()` to inspect active Windows audio endpoints.
- If an active audio stream is actively rendering sound with state `AudioSessionStateActive` ($state = 1$) and non-zero volume, the idle threshold is dynamically expanded from 3 minutes (`180s`) to 30 minutes (`1800s`).

#### Meeting Recognition (Screen-Share & Call Immunity)
Processes matching `meeting_processes` (e.g. `zoom.exe`, `teams.exe`, `webex.exe`, `slack.exe`) or window titles matching `meeting_keywords` (e.g. `"Google Meet"`, `"Zoom Meeting"`, `"Huddle"`) automatically inherit the 30-minute idle threshold, preventing false AFK status during meetings.

#### Focus Guardian & Anti-Distraction Engine (`core/guardian.py`)
- Evaluates active window titles during configured focus hours (default: `09:00` - `18:00`).
- Matches titles against distraction keywords (e.g., `youtube`, `reddit`, `netflix`, `twitch`, `twitter`).
- **Educational Whitelisting**: Suppresses nudges if title contains educational tokens (e.g., `tutorial`, `course`, `tech talk`, `documentation`, `explained`) or verified educational creators (e.g., `theprimeagen`, `fireship`, `andrej karpathy`, `3blue1brown`).
- Dispatches a subtle Windows desktop toast nudge if distraction exceeds `nudge_threshold_minutes` (default: 45m) with a 30-minute cooldown.

---

### 3.2. Storage & Persistence Layer (`core/storage.py`)

#### Atomic File Writes (`os.replace`)
To prevent corruption from sudden shutdowns or concurrent reads, all state persistence to `data/temp_today.json` utilizes atomic write replacement:
1. Data is serialized to a temporary swap file: `data/temp_today.json.tmp`.
2. Flushed and synced to disk via `flush()` and `os.fsync()`.
3. Atomically renamed to `data/temp_today.json` via `os.replace()`, guaranteeing ACID file updates.

#### Sleep Gap & System Shutdown Detection (DST & Monotonic Safe)
When the computer sleeps, suspends, or powers off, the delta between the current tick and the last logged timestamp exceeds normal tick intervals.
- The storage layer stores both local time and UTC timestamp: `last_updated_utc` (e.g., `2026-09-26T17:45:00.000000+00:00`).
- On every tick, the gap is evaluated:
  $$\Delta t_{\text{gap}} = t_{\text{now, UTC}} - t_{\text{last\_updated, UTC}}$$
- If $\Delta t_{\text{gap}} \ge 300\text{s}$ (5 minutes):
  - A discrete timeline item `[⏸️ System Sleep / Offline Gap]` is created with exact `start_time` and `end_time`.
  - Negative values (due to local clock adjustments) are clamped to zero.
  - Eliminates phantom 1-hour gaps across Daylight Saving Time (DST) changes.

#### Biological Day Rollover & Boundary Cutoff
A configurable cutoff hour (default: `04:00 AM`) defines the day boundary:
- A session running between `11:00 PM` and `02:30 AM` belongs to the current biological day rather than splitting abruptly at midnight.
- When the 04:00 AM threshold passes, the concluding day's JSON is automatically archived to `data/archive/activity_YYYY-MM-DD.json`, and `data/temp_today.json` is initialized for the new day.

#### Next-Boot Recovery Pattern
If a sudden power failure or forced shutdown occurs before the scheduled audit:
1. On next initialization, `storage.check_for_unaudited_previous_day()` scans `data/archive/` and `data/temp_today.json`.
2. If un-audited historical logs are found with $\ge 30\text{s}$ tracked activity, the system triggers the Gemini auditor immediately and dispatches the missing daily email before starting the new day's daemon.

---

### 3.3. Tier 2: Data Distillation Engine (`core/distillation.py`)

Raw tick logs contain thousands of micro-events. The distillation engine filters noise and structures the timeline before passing it to the AI prompt.

```text
Raw Ticks (5s intervals)
  │
  ├── 1. Debounce Micro-Switches (< 15s accidental clicks dropped)
  ├── 2. Video Game Classification (Segregates game processes into gaming journal)
  ├── 3. Toolchain Clustering (Merges IDE + Terminal + Localhost into Dev Sprints)
  ├── 4. Macro-Session Smoothing (Combines adjacent context over 30m windows)
  ├── 5. Attention Velocity Calculation (Context transitions / 10m active block)
  │
  └── Clean Structured Prompt Payload (Passed to Tier 3)
```

#### Context Switching Velocity & Attention Fragmentation Index
Quantifies cognitive stability and attention thrashing:
- Measures total window/app transitions normalized across 10-minute active blocks:
  $$\text{Velocity} = \frac{\text{Total Transitions}}{\text{Active Minutes} / 10}$$
- Classifies session flow state:
  - **Deep Flow State**: $< 12$ switches per 10 min
  - **Balanced Focus**: $12 - 25$ switches per 10 min
  - **High Switching / Thrashing**: $> 25$ switches per 10 min

#### Macro-Session Smoothing & Toolchain Clustering
Software engineering involves constant switching between code editors (Antigravity IDE, VS Code), terminal shells (PowerShell, bash), browsers (localhost previews), and documentation.
- The distillation engine clusters related toolchain apps into a unified **Software Engineering & Code Sprint**.
- Brief glances to reference documentation or terminal executions are preserved as part of the broader focus session rather than fragmenting the timeline.

#### Video Game Segregation
Processes recognized as games (e.g. `factorio.exe`, `steam.exe`, `cyberpunk2077.exe`, emulators) are segregated from engineering and productivity metrics and cataloged in a dedicated Gaming Journal with timestamps, duration, and session context.

---

### 3.4. Tier 3: LLM Synthesis & Dispatch (`core/auditor.py`, `core/delivery.py`)

#### Gemini Model Fallback Ladder
The auditor connects to the Google Gemini API with automatic fallback resilience:
1. `gemini-3.5-flash-lite` (Primary high-efficiency model)
2. `gemini-3.8-flash` (Secondary fallback)
3. `gemini-3.7-flash` (Tertiary fallback)
4. `gemini-3.6-flash` (Final fallback)

#### 9-Section Structured Daily Narrative
The system prompts Gemini to return a structured Markdown report conforming to a 9-part taxonomy:
1. **Narrative Day Summary**: Holistic human-readable overview of the day's accomplishments and flow.
2. **Focus & Energy Score**: Calibrated 1–10 score reflecting flow stability, deep work ratio, and distraction control.
3. **Time Allocation Breakdown**: Tabular summary across Deep Work, Skill Acquisition, Gaming, Media/Leisure, Communication, and Rest.
4. **Chronological Daily Routine**: Granular phase breakdown with exact 12-hour intervals (`[09:15 AM – 11:30 AM]`).
5. **Media & Video Journal**: Categorized table of watched YouTube videos, lectures, and streams.
6. **Gaming & Interactive Sessions**: Duration, game titles, and session timing.
7. **Software Engineering & Code Sessions**: Specific files edited, repositories worked on, and terminal tasks.
8. **Research & Concept Exploration**: Topics researched, documentation reviewed, and search trajectories.
9. **Focus Reflection & Next-Day Directives**: Key accomplishments, attention leaks, and 3 recommended startup tasks for the next morning.

#### Delivery Channels (`core/delivery.py`)
- **Email via Resend**: Formats the Markdown report into email-client-compatible XHTML using inline CSS table layouts tested for Gmail, Apple Mail, and Outlook.
- **Windows Desktop Toast**: Uses `win10toast` or native PowerShell toast commands to display instant notification of audit completion and focus score.
- **Local Markdown Archive**: Stores reports permanently under `daily_logs/report_YYYY-MM-DD.md`.
- **Discord & Telegram (Optional)**: Webhook support for mobile chat delivery.

---

### 3.5. Tier 4: Reactive Web Dashboard (`web/`)

#### Server-Sent Events (SSE) Live Pipeline
- `web/server.py` exposes a high-throughput `/api/v1/stream` endpoint built on FastAPI.
- Emits batched activity deltas and real-time focus metrics every 2–5 seconds.
- The web client uses `EventSource` with `requestAnimationFrame` batching to eliminate DOM thrashing.

#### Web Interface Components (`web/static/`)
- **24-Hour Day Activity Ribbon**: Continuous 24-hour horizontal bar mapping active sessions, breaks, and sleep gaps.
- **120° Radial Focus Gauge**: Visualizes real-time focus score and switching velocity.
- **Virtualized Timeline**: 40-row virtualized list rendering chronological sessions with Comfortable/Compact density toggles.
- **Mobile Responsive Layout**: Features mobile-optimized cards, bottom navigation, and a date picker bottom sheet.
- **Cloud Transport (`TransportAdapter`)**: Allows switching between local FastAPI backend and Supabase Postgres for remote hosting on Vercel.

---

## 4. Complete Configuration Reference (`config.json`)

```json
{
  "tracker": {
    "tick_interval_seconds": 5,
    "idle_threshold_seconds": 180,
    "min_duration_seconds": 30,
    "audio_idle_threshold_seconds": 1800,
    "meeting_idle_threshold_seconds": 1800,
    "meeting_processes": [
      "zoom.exe",
      "teams.exe",
      "ms-teams.exe",
      "webexmta.exe",
      "webex.exe",
      "slack.exe"
    ],
    "meeting_keywords": [
      "zoom meeting",
      "google meet",
      "microsoft teams",
      "webex",
      "huddle",
      "meet.google.com"
    ]
  },
  "privacy": {
    "ignored_apps": [
      "1Password.exe",
      "Bitwarden.exe",
      "LockApp.exe",
      "explorer.exe",
      "SearchHost.exe",
      "ShellExperienceHost.exe",
      "Taskmgr.exe"
    ],
    "ignored_titles": [],
    "mask_titles": [
      "Bank",
      "PayPal",
      "Incognito",
      "Private Browsing",
      "1Password",
      "Bitwarden",
      "KeePass"
    ],
    "custom_title_masks": {
      "internal-repo": "Project Alpha Development",
      "client-portal": "Client Work"
    }
  },
  "storage": {
    "temp_file_path": "./data/temp_today.json",
    "reports_folder": "./daily_logs",
    "archive_folder": "./data/archive"
  },
  "delivery": {
    "output_mode": "all",
    "discord_webhook_url": "",
    "telegram_bot_token": "",
    "telegram_chat_id": "",
    "enable_desktop_toast": true,
    "email_to": "",
    "email_from": "Daily Chronicle <onboarding@resend.dev>"
  },
  "schedule": {
    "auto_report_time": "21:00",
    "auto_audit_yesterday_on_startup": true,
    "day_boundary_cutoff_hour": 4
  },
  "ai": {
    "model": "gemini-3.5-flash-lite",
    "fallback_model": "gemini-3.8-flash",
    "additional_fallbacks": [
      "gemini-3.7-flash",
      "gemini-3.6-flash"
    ]
  },
  "guardian": {
    "enabled": true,
    "user_name": "User",
    "focus_hours_start": "09:00",
    "focus_hours_end": "18:00",
    "nudge_threshold_minutes": 45,
    "cooldown_minutes": 30,
    "distraction_keywords": [
      "youtube",
      "netflix",
      "instagram",
      "facebook",
      "twitter",
      "x.com",
      "tiktok",
      "reddit",
      "twitch"
    ],
    "educational_keywords": [
      "tutorial",
      "course",
      "how to",
      "guide",
      "lecture",
      "documentation",
      "learn",
      "crash course",
      "deep dive"
    ],
    "whitelisted_channels": [
      "theprimeagen",
      "fireship",
      "andrej karpathy",
      "3blue1brown",
      "lex fridman",
      "freecodecamp"
    ]
  },
  "web": {
    "enabled": true,
    "host": "127.0.0.1",
    "port": 8420,
    "auto_open_browser": false,
    "cors_origins": [
      "http://127.0.0.1:8420",
      "http://localhost:8420"
    ]
  },
  "supabase": {
    "enabled": false,
    "url": "",
    "key": "",
    "sync_macro_sessions": true,
    "sync_on_audit": true
  }
}
```

---

## 5. Process Lifecycle & Execution Modes

### Single-Instance PID Locking & Fast Shutdown
- Single-instance enforcement uses a PID lock file at `data/tracker.pid`.
- On startup, `acquire_pid_lock()` validates if any existing process with that PID is active. Stale locks from crashed processes are automatically reclaimed.
- **Fast Windows Shutdown Handler**: Registers `SetConsoleCtrlHandler` on Windows to capture `CTRL_CLOSE_EVENT`, `CTRL_LOGOFF_EVENT`, and `CTRL_SHUTDOWN_EVENT`, triggering an immediate sub-10ms disk sync of `data/temp_today.json`.

### Background Daemon Execution
- Silent launch without console window is handled via `launch_tracker.vbs` which invokes `pythonw.exe main.py --daemon`.
- Windows boot registration is managed by `setup_autostart.py`, creating a shortcut in `shell:startup`.

---

## 6. Testing & Quality Assurance

The test suite contains 67 comprehensive offline unit tests covering sensory tracking, atomic storage, distillation clustering, sleep gap calculations, meeting detection, and static web contract tests:

```bash
python -m unittest discover -s tests -p "test_*.py"
```

All tests execute entirely offline with mock fixtures in $< 1.0\text{s}$.
