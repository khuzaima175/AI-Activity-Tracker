# 🚀 AI Activity Tracker: In-Depth Project Showcase & Architectural Summary

> **A silent, privacy-first Windows telemetry engine and AI executive coach.**  
> Continuously measures active computer usage, intelligently filters false presence, models modern developer workflows, and turns raw daily telemetry into actionable executive chronicles powered by Google Gemini.

---

## 🌟 Executive Summary: What Makes This Project Special?

Most productivity and screen-time trackers suffer from two fatal flaws:
1. **They are invasive spyware:** Taking random webcam snapshots, capturing screen recordings, or logging keystrokes.
2. **They are fundamentally naive:** 
   - They count a 10-minute coffee break as "productive work" just because your editor was left open.
   - They misclassify modern **AI-assisted development ("Vibe Coding")**—where developers rapidly cycle between IDEs, terminal, localhost, and AI models—as "frantic distraction" or "context thrashing."
   - They break late-night coding sessions in half at midnight (00:00).
   - They guess computer uptime from Windows boot timestamps, which Fast Startup distorts into weeks of false uptime.

**AI Activity Tracker** rethinks desktop tracking from the ground up:
- **Zero Spyware:** Never takes screenshots, never records video, never logs keystrokes.
- **Micro-Precision Win32 Engine:** Gathers foreground window titles, idle states, audio feeds, and hardware power events with a microscopic **~0.03% CPU footprint** (<1ms per tick).
- **Retroactive AFK Subtraction:** When you step away for 3 minutes, those 3 minutes are retroactively stripped from the active work clock.
- **Process-Matched Audio & Meeting Awareness:** Sound from background music won't fake your presence, but watching a tutorial in the foreground or speaking in a Zoom/Teams call keeps you active.
- **Vibe-Coding Aware Focus Index:** Formulates an Attention Fragmentation Index specifically calibrated for rapid AI development toolchains, bridging micro-intervals up to 90 seconds.
- **Executive AI Chronicles:** Leverages Google Gemini to deliver structured daily narrative audits, focus scores, and time breakdowns to your desktop, email, Discord, or Telegram.
- **Zero-Build Local Web Dashboard:** A fast, responsive, vanilla JavaScript/CSS dashboard featuring live session timers, 24-hour interactive ribbons, timeline corrections, daily goals, and authenticated mobile LAN pairing.

---

## 🏆 Strong Points & Key Competitive Advantages

| Feature Pillar | How AI Activity Tracker Solves It | Traditional Trackers |
| :--- | :--- | :--- |
| **Privacy & Security** | 3-tier local masking (exclusions, aliases, whole-word masks); sensitive data never leaves disk; local `.env` and `privacy.json` overrides. | Uploads unmasked window titles to cloud servers; some take screenshots or keylogs. |
| **Idle & Presence Detection** | Retroactive 180s AFK deduction; process-matched foreground audio detection; meeting title heuristics. | Simple timers that count open windows as active work, or count background Spotify as "user presence". |
| **Hardware Session Lifecycles** | Native Win32 power listener (`WM_POWERBROADCAST`, `WM_ENDSESSION`) records confirmed sleep, wake, shutdown, and sign-outs. | Inaccurate guesses based on OS uptime (`psutil.boot_time`), broken by Windows Fast Startup. |
| **Late Night Workflows** | 04:00 AM biological boundary (`now - 4 hours`); continuous sessions cross midnight seamlessly without splitting. | Hard midnight (00:00) cutoffs that slice late-night coding sessions into two separate days. |
| **Developer / AI Toolchains** | Continuous Dev/AI arc grouping; bridges micro-switches ($\le 90\text{s}$) between IDE, terminal, AI chatbots, and browser localhost. | Flags rapid tool-switching as severe context thrashing and poor productivity. |
| **Dashboard Architecture** | Zero-build, pure vanilla ES modules and modern CSS; instantaneous loading with zero Node.js/npm dependencies. | Heavy Electron shells or complex React/Vite builds requiring gigabytes of dependencies. |
| **Cognitive AI Synthesis** | Gemini-powered structured daily audit, focus score, chronological sequence, and coaching recommendations. | Generic static bar charts and uninformative percentage pie graphs. |
| **Mobile Access** | Secure LAN pairing (`/pair`) protected by 24+ char token, issuing `HttpOnly`, `SameSite=Strict` cookies. | Requires third-party cloud synchronization or exposes unauthenticated LAN ports. |

---

## 🛠️ Deep Dive: Core Features & How They Work

```mermaid
flowchart TD
    subgraph WindowsOS["Windows 10 / 11 OS"]
        Win32["Win32 Polling\n(Foreground Window & LastInputInfo)"]
        Audio["PyCaw Audio Sessions\n(Foreground Audio Matching)"]
        Power["Power Message Window\n(WM_POWERBROADCAST & WM_ENDSESSION)"]
    end

    subgraph SensoryLayer["Core Sensory Engine"]
        Engine["core/sensory_engine.py\n(1s - 3s Ticks, ~0.03% CPU)"]
        AFK["Retroactive AFK Deduction\n(180s Threshold Rewind)"]
        PowerEv["core/power_events.py\n(Sleep / Wake / Shutdown)"]
    end

    subgraph PrivacyShield["Privacy & Masking Engine"]
        Privacy["core/privacy.py\n(3-Tier Masking & Exclusions)"]
        LocalRules["data/privacy.json\n(Git-Ignored Local Overrides)"]
    end

    subgraph StorageLayer["Dual-Layer Storage Engine"]
        Buffer["data/temp_today.json\n(Atomic Pointer Swap)"]
        SQLite["data/history.sqlite3\n(Relational Index & Mirror)"]
        Archive["data/archive/ & daily_logs/\n(04:00 AM Biological Boundary)"]
    end

    subgraph AnalyticsAI["Analytics & AI Auditor"]
        Distill["core/distillation.py\n(Attention Fragmentation Index & Dev Arcs)"]
        Guardian["core/guardian.py\n(Real-Time Rabbit Hole Nudges)"]
        Auditor["core/auditor.py\n(Gemini 3.5/3.8 Flash Fallback Engine)"]
    end

    subgraph Presentation["User Interfaces & Delivery"]
        FastAPI["FastAPI Backend & SSE Stream\n(Port 8420 / LAN Pairing)"]
        WebUI["Zero-Build Vanilla Dashboard\n(Live Hero, Ribbon, Goals, Corrections)"]
        Dispatch["Multi-Channel Dispatch\n(Toasts, Email, Discord, Telegram)"]
    end

    Win32 --> Engine
    Audio --> Engine
    Power --> PowerEv

    Engine --> AFK
    AFK --> Privacy
    PowerEv --> Privacy
    LocalRules --> Privacy

    Privacy --> Buffer
    Buffer --> SQLite
    Buffer --> Archive

    SQLite --> Distill
    SQLite --> FastAPI
    Distill --> Auditor
    Engine --> Guardian

    Auditor --> Dispatch
    Guardian --> Dispatch
    FastAPI --> WebUI
```

---

### 1. The Win32 Sensory Engine & Hardware Lifecycle

The tracker runs as a silent, background daemon with zero impact on gaming or compile performance.
- **Ultra-Lightweight Polling:** Uses direct `ctypes` bindings to Win32 APIs (`GetForegroundWindow`, `GetWindowTextW`, `GetWindowThreadProcessId`, `GetLastInputInfo`) every 1 to 3 seconds. Execution takes under **1 millisecond per tick**.
- **Retroactive AFK Deduction:** If you leave your desk, Windows registers idle time. When idle crosses the 180-second threshold, the engine doesn't just start logging AFK from that moment—it **retroactively rewinds** the active work window by 180 seconds, ensuring inactive pauses never inflate your productivity statistics.
- **Process-Matched Audio Detection:** Using Windows Core Audio APIs via `pycaw`, the engine checks whether sound is actively playing. Crucially, audio only extends the idle limit (up to 30 minutes) **if the sound originates from the exact foreground process**. Background Spotify or YouTube music in a minimized tab will not fool the tracker into thinking you are sitting at your desk.
- **Native Meeting Awareness:** Detects running processes (`zoom.exe`, `teams.exe`, `slack.exe`, `webex.exe`) and active window keywords (`Google Meet`, `Huddle`, `Zoom Meeting`) to gracefully accommodate conferences and calls without requiring keyboard input.
- **Hardware Power Message Window:** Instead of calculating sessions from operating system uptime, a hidden Win32 message window intercepts `WM_POWERBROADCAST` (`PBT_APMSUSPEND`, `PBT_APMRESUMEAUTOMATIC`) and `WM_ENDSESSION`. It records verified hardware sleep, wake, shutdown, and restart boundaries.

---

### 2. Multi-Tier Privacy Shield

The tracker is engineered with a strict privacy-first architecture, ensuring personal and confidential data is thoroughly protected:
1. **Tier 1 — Anonymous Continuity Exclusions:** Apps such as password managers (`1Password.exe`, `Bitwarden.exe`, `KeePass.exe`), lock screens, and task managers have their titles and process names completely expunged. Instead of creating false "computer sleep" gaps, they are logged as anonymous continuity blocks—preserving accurate active session spans without exposing private activity.
2. **Tier 2 — Custom Renaming & Aliases:** Allows mapping specific internal tools or clients to sanitized generic labels.
3. **Tier 3 — Case-Insensitive Whole-Word Masking:** Words like `"Bank"`, `"PayPal"`, or `"Incognito"` are scrubbed using word-boundary matching. Searching for `"Bank"` masks banking sessions while leaving words like `"Embankment"` completely untouched.
4. **Git-Ignored Local Configuration:** Custom machine privacy rules reside in `data/privacy.json`, ensuring sensitive client names or private tabs are never accidentally committed to version control.
5. **Pre-Egress Scrubbing:** Before any activity data is formatted into an AI prompt for Google Gemini, it is re-sanitized and scrubbed of local file system paths and usernames.

---

### 3. Attention Fragmentation & "Vibe Coding" Intelligence

Traditional trackers count any window switch as an interruption. In the modern era of software engineering, an engineer writing code with an LLM naturally cycles between:
- Code Editor (VS Code / Cursor / JetBrains)
- Integrated Terminal / PowerShell
- AI Chat / Web Workbench (ChatGPT / Claude / Gemini / Google AI Studio)
- Localhost Web Preview / Documentation

AI Activity Tracker introduces **Vibe-Coding Aware Distillation**:
- **Continuous Dev/AI Arc Detection:** Detects toolchain transitions within the development and AI ecosystem. Micro-interruptions up to 90 seconds are automatically bridged into a cohesive development arc.
- **Attention Fragmentation Index:** Normalizes window switches into a standard 10-minute micro-slice velocity:
  $$\text{Normalized Switches} = \text{Raw Switches} \times \left(\frac{600}{\text{Active Seconds}}\right)$$
- **Context-Aware Classifications:**
  - **Deep Flow State ($\le 10$ switches / 10m):** Immersed, uninterrupted focus on a single task.
  - **Balanced / Vibe Coding ($10.1 - 35$ switches / 10m, up to $50$ for Dev loops):** Fast-paced AI prompting, rapid compilation, terminal testing, and iterative coding.
  - **High-Frequency Multitasking ($35.1 - 50$ switches / 10m):** Frequent multi-app hopping outside development.
  - **Context-Thrashing ($> 50$ switches / 10m):** Frantic distraction and fragmented attention.

---

### 4. Focus Guardian: Real-Time Rabbit Hole Protection

`core/guardian.py` acts as an unobtrusive desktop supervisor during configured working hours (e.g., 09:00 to 18:00):
- **Distraction Streak Monitoring:** Tracks consecutive minutes spent on entertainment and social platforms (YouTube, Netflix, Reddit, Instagram, X/Twitter, TikTok, Twitch).
- **Intelligent Educational Whitelist:** Automatically avoids false alarms! If you are watching educational content, the Guardian inspects the window title for keywords (`"tutorial"`, `"course"`, `"lecture"`, `"documentation"`, `"deep dive"`) or whitelisted creators (e.g., *Andrej Karpathy*, *3Blue1Brown*, *ThePrimeagen*, *Fireship*, *Lex Fridman*, *Veritasium*).
- **Gentle Windows Toasts:** When an entertainment streak exceeds your threshold (default 45 minutes), it fires an encouraging native Windows toast notification to help you regain focus, backed by a configurable cooldown timer.

---

### 5. Google Gemini AI Daily Executive Chronicles

At the end of the logical day (or on demand), the system packages your distilled daily activity into an executive prompt for Google Gemini:
- **Resilient Multi-Tier Fallback:** Built with high availability in mind, prioritizing fast and cost-effective models while gracefully cascading if an API quota is reached:
  1. `gemini-3.5-flash-lite` (Primary)
  2. `gemini-3.8-flash` (Secondary)
  3. `gemini-3.7-flash` & `gemini-3.6-flash` (Tertiary fallbacks)
- **Comprehensive Executive Chronicle Structure:**
  - **Narrative Day Story:** An engaging, humanized overview of your day's rhythms, accomplishments, and focus phases.
  - **Focus & Energy Score (1–10):** An objective evaluation based on flow ratio, context thrashing, and active work vs. entertainment.
  - **Holistic Routine Breakdown Table:** Precise categorized totals (Deep Work, Gaming, Learning, Leisure, Offline).
  - **Chronological Sequence:** Full timeline sequence with status emojis, formatted 12-hour timestamps (`02:35 PM`), and duration badges.
  - **Actionable Focus Coaching:** Strategic, constructive advice on how to optimize tomorrow's workflow.
- **Multi-Channel Dispatch:**
  - Saves formatted Markdown chronicles to `daily_logs/report_YYYY-MM-DD.md`.
  - Fires interactive Windows desktop toast notifications.
  - Sends full HTML reports via **Resend Email**.
  - Dispatches rich embed notifications to **Discord Webhooks**.
  - Pushes executive summaries directly to **Telegram** bots.
  - Optionally syncs macro sessions with **Supabase**.

---

### 6. Zero-Build Interactive Web Dashboard

The local web interface (`http://127.0.0.1:8420`) is designed with pure web standards: native ES modules, vanilla CSS tokens, and self-hosted fonts. There is **no npm build step, no webpack, and no Vite overhead**.

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│ ⚡ AI ACTIVITY TRACKER            [Live: 03h 42m 15s]   [Audit Now] [Ctrl+K] │
├─────────────────────────────────────────────────────────────────────────────┤
│  CURRENT SESSION HERO               DAILY METRICS                           │
│  ⏱️ 03h 42m (Since 09:15 AM)         ⚡ Active Time: 5h 20m                  │
│  🟢 88.4% Active Ratio              🎯 Work Time: 4h 10m                    │
│                                     🎮 Gaming: 0h 45m | Longest Focus: 54m  │
├─────────────────────────────────────────────────────────────────────────────┤
│  24-HOUR DAY RIBBON (04:00 AM -> 04:00 AM)                                  │
│  [░░░░░░░░░░░██████████████░░░░░░░░░░████████████░░░░░░░░░░░░░░░░░░░░░░░░░░] │
│   4 AM    8 AM    12 PM    4 PM    8 PM    12 AM    4 AM                     │
├──────────────────────────────────────┬──────────────────────────────────────┤
│  TIMELINE & CORRECTIONS              │  TOP APPS & CATEGORIES               │
│  • [09:15 AM - 10:09 AM] Code.exe    │  1. VS Code          2h 45m  (51%)   │
│    Unreal Engine Plugin Work (54m)   │  2. Google Chrome    1h 30m  (28%)   │
│  • [10:09 AM - 10:15 AM] AFK (6m)    │  3. Windows Terminal 0h 45m  (14%)   │
│  • [10:15 AM - 11:20 AM] Chrome.exe  │  4. Discord          0h 20m  (7%)    │
│    AI Benchmark Research (1h 05m)    │                                      │
├──────────────────────────────────────┴──────────────────────────────────────┤
│  DAILY GOALS & BUDGETS                                                      │
│  🎯 Work Time: [██████████████████░░░░] 4h 10m / 5h 00m (83%)               │
│  🔥 Deep Work Blocks (>=25m): [████████████████████] 3 / 3 (100%)            │
│  🛡️ Gaming Budget Cap: [████████░░░░░░░░░░░░] 45m / 90m (Under Cap)          │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### Key Dashboard Capabilities:
- **Live Current Session Hero:** Displays a live ticking seconds clock, session start time, and active percentage via Server-Sent Events (SSE), isolated with CSS `contain: strict` and deduplicated DOM writes so ticking seconds never trigger card reflows. It continues ticking when reviewing previous dates and pauses if tracker updates stop.
- **Dedicated Sessions & Reports Tabs:** The sidebar stays streamlined (`Today`, `Timeline`, `Sessions`, `Reports`), while **Settings** lives in a subtle top-right gear icon (`#settingsTopBtn`). **Sessions** explores computer sessions across dates; **Reports** provides a full-page editorial chronicle view with date switching, focus score badge, Copy Markdown, Download `.md`, and on-demand Audit triggering.
- **Interactive 24-Hour Day Ribbon:** Visualizes your entire day at a glance with a GPU-efficient `Now` marker (zero `box-shadow` repaint loops). Supports drag-to-select range exploration, custom time inputs, and synchronized tooltips that filter KPIs, category distributions, and top applications.
- **Non-Destructive Corrections & Future Rules:**
  - Need to fix a categorization? Change an interval's category or work intent with instant **Undo** capability.
  - **Category and Work Intent are decoupled:** A YouTube tutorial can be classified as *Media & Streaming* while still counting toward *Work Time*, without counting all YouTube videos as work.
  - Save rules that automatically apply to future matching intervals.
- **Daily Goals & Gaming Budgets:** Set whole-day targets for total work time, deep work blocks ($\ge 25$ minutes), or set strict gaming budget caps with duplicate prevention.
- **3-Minute Single-Use Audit Preview:** Clicking **Audit Now** generates an expiring, masked snapshot preview showing you exactly what prompt and destinations will be used before any data is transmitted to Gemini.
- **Command Palette (`Ctrl+K` / `Cmd+K`):** Quickly switch dates, toggle filters, open Reports/Sessions/Settings, or trigger audits using keyboard shortcuts.
- **Curated Theme & Scene Presets:** Five cohesive presets (**Alpine Indigo**, **Obsidian Amber**, **Cedar Emerald**, **Arctic Blue**, **Clean Studio**) pair tailored dark palettes and accents with `< 14 KB` `1280×720` static WebP backdrops (single-texture memory retention, zero `backdrop-filter` blur, `Still` 0-frame default with optional auto-pausing `Ambient` drift, plus Light and System modes).
- **Zero-Work Background Tabs:** Closing SSE `EventSource` after a `2s` hidden grace period (`document.hidden`) and clearing JS `setInterval` timers cuts background-tab renderer CPU to **`0.01%`** with `0` layouts, `0` style recalcs, and `0` SSE frames.

---

### 7. Secure Mobile & LAN Pairing

Want to check your PC's activity or current session from your phone or tablet on the local network?
- **Zero Cloud Relay Required:** Runs directly from your local network.
- **Pairing Handshake (`/pair`):** Set `web.host: "0.0.0.0"` and define a secure `TRACKER_WEB_TOKEN` (24+ characters) in `.env`.
- **Hardened Security:** Visiting `/pair` on your mobile browser issues an `HttpOnly`, `SameSite=Strict`, HMAC-SHA256 session cookie valid for 12 hours.
- **Anti-Brute Force:** Rate-limited to 5 pairing attempts per minute. URL-based token leaks and CSRF mutations are blocked.

---

### 8. Rock-Solid Dual-Layer Persistence

Data integrity is protected against power loss, blue screens, and unexpected reboots:
- **Atomic Buffer Swapping:** Real-time ticks are appended to `data/temp_today.json` using atomic temporary pointer swaps (`.tmp` file creation + `os.replace`), eliminating partial-write file corruption.
- **SQLite History Mirror:** High-speed relational storage in `data/history.sqlite3` indexes every interval, timeline correction, custom rule, daily goal, and power event journal.
- **The 04:00 AM Biological Boundary:** Human days don't end at 00:00 midnight. The tracker uses a configurable 04:00 AM day boundary cutoff (`now - 4 hours`), keeping late-night coding sessions unified under the same logical day.
- **Seamless Overnight Session Bridging:** Sessions that start before midnight and extend into the early morning retain a single coherent session identity across date files.
- **Self-Rotating Diagnostics:** Windowless background executions record health checks to `data/runtime.log` (capped at 2MB with automatic rotation).

---

## ⚡ Technical Specifications & Performance

- **Supported OS:** Windows 10, Windows 11 (x64)
- **Runtime:** Python 3.10+ (Fully validated on Python 3.13)
- **Backend / Engine Footprint:** `~0.15%` CPU and `~44.7 MB` Private RAM (`~59 MB` Working Set); steady-window caching cuts `get_active_window_info()` latency by **5.4x** (`0.019 ms` per tick) and `@functools.lru_cache` speeds up `_clean_title()` by **48.7x** (see [PERFORMANCE_OPTIMIZATION.md](docs/PERFORMANCE_OPTIMIZATION.md))
- **Frontend Dashboard Footprint (Chrome CDP Verified):**
  - **Foreground (`Still` default):** **`0.39%`** tab renderer CPU, `1.21 MB` JS heap (`vs 0.60 MB` for `about:blank`), `17` style recalcs / 10s (down 97% from `628`)
  - **Background Tab (`document.hidden`):** **`0.01%`** tab renderer CPU, `0` SSE messages (auto-disconnects after 2s), `0` layouts, `0` style recalcs, `0.00 ms` script time
- **Test Suite Status:** **121 / 121 automated tests passing** across the full unit & integration test suite (storage, sensory, power events, distillation, API security, and dashboard integrity)
- **Frontend Stack:** Vanilla ES6+ Modules, CSS Custom Properties, SVG Sprites, `< 14 KB` WebP Backdrops (0 external dependencies, 0 build tools)
- **Backend Stack:** FastAPI, Starlette SSE (5s identical-window throttle), Uvicorn, SQLite3, Win32 ctypes, PyCaw, Google GenAI SDK

---

## 🚀 Quick Start Guide

### 1. Installation
Clone the repository and install the lightweight dependencies:
```powershell
git clone https://github.com/khuzaima175/AI-Activity-Tracker.git
cd AI-Activity-Tracker
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

### 2. Configure Credentials (`.env`)
Open `.env` and add your keys (only Gemini is required for AI audits):
```ini
# Google Gemini API Key (Required for AI Audits)
GEMINI_API_KEY=your_gemini_api_key_here

# Optional: Notifications
RESEND_API_KEY=re_123456789
REPORT_EMAIL_TO=you@example.com
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/...
TELEGRAM_BOT_TOKEN=123456:ABC-DEF...
TELEGRAM_CHAT_ID=12345678

# Optional: LAN & Mobile Pairing Password (min 24 chars)
TRACKER_WEB_TOKEN=change_this_to_a_long_random_secure_secret_token
```

### 3. Launching the System
Launch the interactive web dashboard and background tracker in one command:
```powershell
python main.py --web
```
Open **`http://127.0.0.1:8420`** in your browser to view your live activity!

---

## 💻 CLI & Background Execution Modes

| Command | Purpose |
| :--- | :--- |
| `python main.py --web` | Starts the background sensory tracker and launches the FastAPI web dashboard. |
| `python main.py --daemon` | Runs the sensory tracker silently in the background (single-instance locked). |
| `python main.py --tray` | Starts the tracker with a native Windows System Tray icon for quick control. |
| `python main.py --status` | Prints a clean terminal summary of today's active time, current session, and top apps. |
| `python main.py --status --watch` | Launches a live, self-refreshing terminal dashboard of active usage. |
| `python main.py --status --hours 3` | Displays a detailed terminal timeline of the last 3 hours of activity. |
| `python main.py --yesterday` | Prints yesterday's activity metrics and session totals. |
| `python main.py --audit-now` | Triggers an immediate Gemini AI audit and dispatches daily reports. |
| `python main.py --test-delivery` | Validates your notification delivery pipelines (Toasts, Email, Discord, Telegram). |

### Silent Windows Startup (Auto-Run on Boot)
Run `python setup_autostart.py` or double-click `setup_autostart.bat`. This configures a silent `launch_tracker.vbs` script in your Windows Startup directory, running the daemon windowlessly via `pythonw.exe` without opening a terminal window.

---

## ⚙️ Configuration Reference (`config.json`)

Key system settings can be customized in `config.json`:

```json
{
  "tracker": {
    "tick_interval_seconds": 3,
    "idle_threshold_seconds": 180,
    "min_duration_seconds": 30,
    "audio_idle_threshold_seconds": 1800,
    "meeting_idle_threshold_seconds": 1800,
    "session_gap_minutes": 15
  },
  "privacy": {
    "ignored_apps": ["1Password.exe", "Bitwarden.exe", "LockApp.exe"],
    "mask_titles": ["Bank", "PayPal", "Incognito", "Private Browsing"]
  },
  "guardian": {
    "enabled": true,
    "focus_hours_start": "09:00",
    "focus_hours_end": "18:00",
    "nudge_threshold_minutes": 45,
    "cooldown_minutes": 30,
    "distraction_keywords": ["youtube", "netflix", "instagram", "reddit", "x.com", "tiktok"],
    "educational_keywords": ["tutorial", "course", "how to", "lecture", "documentation", "deep dive"],
    "whitelisted_channels": ["theprimeagen", "fireship", "andrej karpathy", "3blue1brown", "lex fridman"]
  },
  "schedule": {
    "auto_report_time": "04:00",
    "day_boundary_cutoff_hour": 4
  }
}
```

---

## 🎯 Verification & Automated Test Suite

Every architectural invariant in the system is verified by a comprehensive automated test suite:
```powershell
python -m unittest discover -s tests -p "test_*.py"
```
**Results:** **121 / 121 tests passed in ~3.3s**, plus Chrome CDP performance benchmarks (`active-still`, `active-ambient`, `background-hidden`) and desktop/mobile UI contract checks with `0` runtime errors, verifying:
- Retroactive idle subtraction and process-matched audio detection
- Hardware sleep/wake power boundary detection without executing system shutdowns
- Cross-midnight session stitching and 04:00 AM cutoff handling
- Attention Fragmentation Index math and dev/AI arc smoothing
- 3-tier privacy masking, keyword boundaries, and path scrubbing
- Atomic storage swapping, SQLite mirroring, and stale checkpoint protection
- Web security origin checks, LAN pairing cookies, and rate-limiting
- Timeline corrections, rule precedence, and duplicate-proof daily goals

---

## 🏁 Summary: Why You'll Love Using This Tracker

**AI Activity Tracker** bridges the gap between passive computer telemetry and meaningful self-improvement. It respects your privacy, consumes virtually zero system resources, understands how modern developers actually work, and provides thoughtful, objective AI coaching every single day.
