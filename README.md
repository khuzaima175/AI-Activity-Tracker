# 🎯 The Silent AI Daily Auditor & Life Chronicle

> A zero-maintenance, privacy-first, 3-tier daily productivity tracker, life chronicler, and executive AI coach for Windows.

Tracks your active focus, application usage, and idle periods 100% offline with **0% CPU usage** and **zero screen capturing**. At the end of each day (or on demand), it distills your day's work and calls **Google Gemini** once to produce a comprehensive, deeply personal **Executive Daily Focus Audit & Media Journal** delivered straight to your inbox and local disk.

<p align="center">
  <img src="assets/AI Activity.png" alt="Silent AI Daily Auditor - Executive Web Dashboard" width="100%" />
</p>

---

## 🌟 Key Features

- 🔕 **0% CPU Sensory Engine**: Ultra-lightweight Windows API polling every 5 seconds. Consumes virtually no battery or processing power.
- 🔒 **100% Privacy-First & Offline Storage**: No screenshots, no video recordings, no third-party cloud analytics. Everything is stored locally in `data/temp_today.json` until the end-of-day distillation.
- ⏸️ **System Sleep & Offline Gap Tracking (DST & Monotonic Immune)**: Automatically detects when the machine is shut down, suspended, or asleep. Built with `time.monotonic()` tick intervals and UTC-anchored gap math (`last_updated_utc`), eliminating clock drift and phantom gaps across Daylight Saving Time (DST) changes. Gaps $\ge 5$ minutes are cleanly logged as `[⏸️ System Sleep / Offline Gap]`, eliminating hallucinated browsing across reboots.
- 🎮 **Dedicated Video Game Recognition & Journal**: Games (Factorio, Steam, Mortal Kombat, repacks, emulators) are automatically segregated from software engineering tasks and cataloged in a dedicated gaming journal.
- 🕒 **Exact Timestamp Tracking (12-Hour Executive Watch)**: Tracks and reports exact time intervals (`[07:35 PM – 07:42 PM]`, `[06:32 AM – 06:34 AM]`) for all activities, videos, gaming sessions, and focus blocks.
- ⏱️ **Retroactive AFK Attribution**: Retroactively reassigns the initial 3-minute idle interval to AFK upon inactivity, completely eliminating the "ghost work" bug.
- 🔊 **Windows Audio Playback Awareness (`pycaw`)**: Inspects Windows CoreAudio sessions in real time. If a tutorial, conference call, or video is actively rendering sound, the idle threshold relaxes to 30 minutes, preventing false "Away from desk" flags even with zero mouse movement.
- 🎥 **Silent Screen-Share & Meeting Recognition**: Solves the "silent meeting trap" during muted Zoom, Teams, Webex, Google Meet (`meet.google.com`), or Slack Huddles. Automatically relaxes the AFK threshold to 30 minutes when a meeting process/window is active even with zero audio playback and zero mouse movement, with title confirmation for chat apps (`TITLE_CONFIRMED_PROCESSES`).
- 🎭 **Custom Title Aliasing & Granular Privacy**:
  - **Block Applications (`ignored_apps`)**: Completely drop any `.exe` from tracking (0s logged, zero data sent to Gemini).
  - **Block Any Websites & URLs (`ignored_titles`)**: Completely drop matching browser tabs, domains, or website URLs with zero logging.
  - **Mask Sensitive Titles (`mask_titles`)**: Redacts banking and password managers to `[Protected <Keyword> Content]`.
  - **Custom Aliases (`custom_title_masks`)**: Map private websites, personal domains, or internal projects to custom labels (e.g. `"Doing Something Strange"`, `"Private Research"`), keeping real URLs, domains, and page titles 100% hidden from Gemini.
- ⚡ **Context-Thrashing & Attention Fragmentation Index (AI Velocity Aware)**: Calculates window/tab transition velocity normalized to 10-minute active blocks. Intelligently differentiates chaotic social media distraction from high-speed **AI-Native Velocity & Rapid Iteration Flow** (rapid iterations between Cursor/Antigravity IDE, terminal, AI reasoning models like Claude/ChatGPT, and localhost previews).
- 🧬 **Unified AI Dev Arc & 30-Minute Macro-Session Smoothing**: Combines multi-tool engineering workflows into unbroken focus arcs and smooths out short testing/bug-hunting spikes across a 30-minute macro window.
- 🧘 **Focus Guardian & Anti-Nuisance Filter**: Proactively monitors continuous distraction time on entertainment/social media during your core focus hours (e.g. 09:00 - 18:00) with automatic whitelisting for programming tutorials and technical creators (ThePrimeagen, Fireship, Karpathy, 3Blue1Brown).
- 🚀 **Morning Launchpad (Next-Day Directives)**: Automatically extracts unfinished work files and end-of-day sessions to generate 3 low-friction startup directives for the following morning.
- 🌉 **Late-Night Session Continuity Bridge**: Stitches sprints across midnight so `python main.py --status` (and `--hours <N>`) provides seamless continuity without resetting your session progress at 00:00.
- 🤖 **Executive AI Coach (Gemini 3.5 Flash Lite)**: Distills the entire day's flow into a rich 9-part narrative chronicle:
  1. 🌅 Narrative Day Story
  2. 📊 Focus & Energy Score (1–10)
  3. ⏱️ Holistic Time Split (Deep Work, Gaming, Skill Acquisition, Leisure, Communication, Sleep/Offline)
  4. 🕒 Chronological Daily Routine with exact, step-by-step phase sequence
  5. 🎬 Media & Video Journal (every YouTube video classified as Educational vs Leisure)
  6. 🎮 Gaming & Interactive Play Deep Dive (exact timestamps and session achievements)
  7. 💻 Software Engineering & Code Deep Dive (files edited, terminal tasks)
  8. 📚 Research & Concept Exploration
  9. 🧭 Coach's Reflections & Morning Launchpad (Wins, Attention Leaks, and 3 Next-Day Directives)
- 📬 **Bulletproof Email Dispatch**: Renders high-compatibility XHTML tables with dynamic inline CSS, ensuring perfect readability on Gmail Desktop, Gmail Mobile, Outlook, and Apple Mail with zero invisible text.
- 🛡️ **Next-Boot Crash Recovery**: If your PC shuts down abruptly or loses power, the tracker flushes locally in <10ms. On next boot, it automatically audits yesterday's un-audited activity, sends your report, and archives the day cleanly.
- 🌐 **Linear-Grade Web Dashboard & Mobile Platform**: Complete local & cloud web interface inspired by Linear, Vercel, and Raycast (`http://localhost:8420` via `python main.py --web`).
  - **The "Alive Layer"**: 48px Biological Day Activity Ribbon with live "Now" hairline, 120° Radial Focus & Cognitive Stability Gauge, 7-day trend sparklines, and interactive Category Allocation bar.
  - **40-Row Virtualized Timeline**: IntersectionObserver chunking, density toggles (Comfortable vs Compact), uncompressed header with dedicated active filter sub-bar, responsive 2-line mobile row layout, and "Jump to Now" smooth navigation.
  - **Mobile-First Responsive UX ($\le 640\text{px}$)**: 48px header with "Silent Auditor" compact brand, slide-up bottom-sheet date picker, and 56px fixed native app bottom navigation bar.
  - **Zero-Latency Live Stream**: Server-Sent Events (SSE) active window stream with debounced rAF batching.
  - **Cloud-Ready Deployment**: Preconfigured `vercel.json` for zero-build static edge hosting, paired with a dual `local`/`cloud` `TransportAdapter` in `web/static/js/api.js` ready for Supabase sync.
- 🪟 **Windowless Background Daemon**: Starts invisibly on Windows boot with 0 flashing console windows via `launch_tracker.vbs`.

---

## 🏗️ 4-Tier Full-Stack Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  TIER 1: The Local Sensory Engine (Runs on your PC)         │
│  - Samples foreground active window every 5 seconds         │
│  - Tracks keyboard/mouse idle time via Windows ctypes API   │
│  - Detects system sleep, shutdowns & overnight power-offs   │
│  - Retroactive AFK deduction (0 ghost work)                 │
│  - Smart Media Awareness (prevents false AFK on YouTube)    │
│  - Focus Guardian distraction nudges with tutorial filter   │
│  - Crash-safe atomic persistence to data/temp_today.json    │
│  - Resource cost: 0% CPU | Privacy cost: 0%                 │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼ End of your day (e.g. 21:00)
┌─────────────────────────────────────────────────────────────┐
│  TIER 2: The Data Distillation Engine                       │
│  - Attention Fragmentation & Switching Velocity Calculation │
│  - AI-Native Toolchain clustering (IDE, AI models, terminal)│
│  - 30-Minute Macro-Session Arc smoothing & Unified Dev Arc  │
│  - Identifies wall-clock gaps (>= 5m) & logs sleep pauses   │
│  - Classifies games (Factorio, Steam, Mortal Kombat)        │
│  - Purges momentary micro-switches (< 15s accidental clicks)│
│  - Compresses contiguous timeline blocks into sessions      │
│  - Bundles into a compact, high-density 9-section prompt    │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│  TIER 3: Gemini Cognitive Synthesis & Dispatch              │
│  - Interprets your full day semantically in 1 single call   │
│  - Primary model: gemini-3.5-flash-lite (fast & robust)     │
│  - Evaluates Focus Score & categorizes work vs recreation   │
│  - Catalogs media, gaming, code & research with timestamps  │
│  - Dispatches to Email (Resend), Windows Toast, Markdown    │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼ Live & On-Demand (`--web`)
┌─────────────────────────────────────────────────────────────┐
│  TIER 4: The Reactive Web Platform & Mobile Experience      │
│  - FastAPI Local Server with Server-Sent Events (SSE)       │
│  - "Alive Layer" Visualizations: Day Ribbon, Gauge, Spark   │
│  - Virtualized 40-row chronological stream with filtering   │
│  - Mobile Web Shell with bottom sheet & native tab bar      │
│  - Zero-build Vercel edge deployment & Supabase Transport   │
└─────────────────────────────────────────────────────────────┘
```

> 📖 **Deep Dive Documentation**: For detailed core algorithms, gap calculations, and debugging notes, see [CORE_ARCHITECTURE_AND_FEATURES.md](CORE_ARCHITECTURE_AND_FEATURES.md).

---

## 📁 Repository Structure

```text
├── core/
│   ├── sensory_engine.py       # Windows foreground & idle tracker (ctypes API)
│   ├── storage.py              # Atomic JSON persistence, gap logging & recovery
│   ├── distillation.py         # Noise filtering, gaming detection, fragmentation & prompt builder
│   ├── auditor.py              # Gemini AI client with automatic model fallbacks
│   ├── delivery.py             # Multi-channel dispatcher (inline CSS email, Toast)
│   ├── guardian.py             # Focus Guardian anti-distraction monitor
│   ├── tray.py                 # Optional Windows system tray icon (pystray)
│   └── config.py               # Strongly typed configuration loader
├── web/                        # Tier 4: Reactive Web Dashboard & Services
│   ├── server.py               # FastAPI backend with SSE streaming (/api/v1/stream)
│   ├── services/
│   │   └── timeline_service.py # Phase classification, session deduplication & gap analysis
│   └── static/                 # Zero-build pure vanilla ES6 web client
│       ├── index.html          # Semantic HTML5 dashboard shell
│       ├── icons.svg           # Scalable Lucide icon sprite
│       ├── css/
│       │   ├── tokens.css      # Design tokens (colors, dark scrollbars, shadows)
│       │   ├── layout.css      # Balanced 2-row layout, mobile media queries (<=640px)
│       │   └── components.css  # Day Ribbon, Radial Gauge, Cards, Bottom Sheet
│       ├── js/
│       │   ├── app.js          # App orchestrator, SSE subscription & rAF batching
│       │   ├── api.js          # Dual local/cloud TransportAdapter
│       │   ├── state.js        # Pub/sub reactive store
│       │   ├── icons.js        # Zero-dependency Lucide SVG icon engine
│       │   └── components/     # Day ribbon, metrics, timeline, nav, settings
│       └── fonts/              # Self-hosted Inter variable font files
├── tests/                      # Full test suite (66 unit & static contract tests, 100% pass)
│   ├── test_web_static.py      # Contract tests for design tokens, components & a11y
│   └── ...                     # Sensory, distillation, storage, recovery, and meeting tests
├── data/                       # Local activity database (excluded from git)
│   ├── temp_today.json         # Active day's live metrics
│   ├── tracker.pid             # Daemon single-instance lock file
│   └── archive/                # Archived past days
├── daily_logs/                 # Generated daily Markdown reports (report_YYYY-MM-DD.md)
├── main.py                     # Central CLI controller, daemon & web runner (--web)
├── vercel.json                 # Vercel zero-build static edge configuration
├── setup_autostart.py          # Configures silent boot shortcut in shell:startup
├── create_desktop_shortcuts.py # Generates handy one-click desktop shortcuts
├── launch_tracker.vbs          # Invisible background launcher (0 console windows)
├── start_web.bat                # One-click web dashboard launcher & auto-opens browser
├── start_tracker.bat           # Quick launcher script
├── stop_tracker.bat            # Quick stop script
├── status.bat                  # One-click terminal status check
├── audit_now.bat               # One-click immediate Gemini audit & email dispatch
├── config.json                 # User-configurable settings
├── CORE_ARCHITECTURE_AND_FEATURES.md # In-depth technical & implementation guide
├── FEATURE_EXPLAINER_AND_LEARNINGS.md # Human-friendly feature explainers & bug memory clues
├── AGENT_HANDOVER_AND_CHANGELOG.md # Master developer handover & 16-item bug changelog
├── .env.example                # Example environment variables template
└── requirements.txt            # Python dependencies
```

---

## 🚀 Quick Start Guide

### 1. Clone & Install Dependencies
```bash
git clone https://github.com/khuzaima175/AI-Activity-Tracker.git
cd AI-Activity-Tracker
pip install -r requirements.txt
```

### 2. Configure API Keys
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Open `.env` and fill in your keys:
```env
# Google Gemini API Key (Get a free key at https://aistudio.google.com/)
GEMINI_API_KEY=your_gemini_api_key_here
GOOGLE_API_KEY=your_gemini_api_key_here

# Resend API Key for Daily Email Delivery (Get a free key at https://resend.com)
RESEND_API_KEY=your_resend_api_key_here

# Your email where the daily audit report should be delivered
REPORT_EMAIL_TO=your_email@gmail.com
```

### 3. Customize Preferences (`config.json`)
You can tailor tracker behavior, schedule, and privacy controls directly in `config.json`:

```json
{
  "tracker": {
    "tick_interval_seconds": 5,
    "idle_threshold_seconds": 180,
    "audio_idle_threshold_seconds": 1800,
    "meeting_idle_threshold_seconds": 1800,
    "meeting_processes": [
      "zoom.exe",
      "teams.exe",
      "webex.exe",
      "slack.exe"
    ],
    "meeting_keywords": [
      "zoom meeting",
      "microsoft teams",
      "webex",
      "meet.google.com",
      "huddle"
    ]
  },
  "privacy": {
    "ignored_apps": [
      "1Password.exe",
      "Bitwarden.exe",
      "Telegram.exe",
      "Spotify.exe"
    ],
    "ignored_titles": [
      "reddit.com",
      "example-news.com"
    ],
    "mask_titles": [
      "Bank",
      "PayPal",
      "Incognito"
    ],
    "custom_title_masks": {
      "secret-project": "Project Alpha Research",
      "personal-portal": "Doing Something Strange"
    }
  },
  "schedule": {
    "auto_report_time": "21:00",
    "auto_audit_yesterday_on_startup": true
  }
}
```

#### 🔒 Privacy & Blocking Controls (Ignore Any Programs or Website URLs)
You have full flexibility to choose which programs, websites, or URLs get tracked, masked, or completely blocked from reaching Gemini:
- **`ignored_apps` (Block Any Program)**: Completely drops any application (`.exe`) listed here (e.g. password managers, chat apps, games). Zero seconds are logged, zero entries are recorded to the database, and zero data is sent to Gemini.
- **`ignored_titles` (Block Any Websites or URLs)**: Completely ignores browser tabs or windows whose title contains any of these domains, URLs, or keywords (e.g. `"reddit.com"`, `"example-site.com"`, or any URL you prefer). The sampling tick is dropped on the spot with zero logging.
- **`mask_titles` (Scrub Sensitive Words)**: Replaces sensitive window titles with `[Protected <Word> Content]` (e.g. `"Bank"`, `"PayPal"`). Keeps the duration logged for daily metrics while hiding personal account details and URLs from Gemini.
- **`custom_title_masks` (Private Custom Aliasing)**: Map any website URL, domain, or window title keyword to a custom label you recognize (e.g. `"personal-portal": "Doing Something Strange"` or `"internal-site": "Project Alpha"`). The session duration is tracked under your custom label, keeping real URLs, domains, and page titles 100% hidden from the AI.
---

## 🖥️ Running & Managing the Tracker

### One-Click Desktop Shortcuts
To place convenient shortcuts directly on your Windows Desktop, run:
```bash
python create_desktop_shortcuts.py
```
- **`Web Dashboard`**: Instantly starts the web server and pops open your interactive dashboard in your default browser.
- **`Daily Tracker Status`**: Instantly pops open your real-time stats and chronological timeline in terminal.
- **`Send Daily Audit to Email`**: Forces an immediate Gemini audit, generates the Markdown report, and sends the HTML email.

### Enable Silent Autostart on Boot
To have the tracker run silently in the background every time Windows logs in:
```bash
python setup_autostart.py
```
*(You can disable it anytime by deleting the shortcut from `shell:startup` or running `stop_tracker.bat`)*

### CLI Commands
```bash
# Launch the Linear-grade web dashboard & SSE live stream (auto-boots tracker daemon)
python main.py --web

# Check today's logged metrics and chronological timeline in terminal (snapshot)
python main.py --status

# Live Watch Mode: dynamic terminal monitor refreshing every 5s (used by status.bat)
python main.py --status --watch
# or with custom refresh interval (e.g. every 2 seconds):
python main.py --status --watch --interval 2

# Inspect yesterday's metrics or filter by recent hours
python main.py --status --yesterday
python main.py --status --hours 4
# Query historical date status via Web API: GET /api/v1/status?date=YYYY-MM-DD

# Force an immediate Gemini audit and send to email
python main.py --audit-now

# Test notification channels (Windows Toast, Email)
python main.py --test-delivery

# Run with interactive System Tray icon
python main.py --tray

# Run standard background daemon (silent)
python main.py --daemon
```

---

## 🌐 Linear-Grade Web Dashboard & Mobile Platform

The system includes a production-grade, local-first web application designed with the restrained surface discipline of **Linear**, **Vercel**, and **Raycast**, paired with a dynamic **"Alive Layer"** of data-driven visualizations.

### 🖥️ 1. Launching Locally
To start the web server alongside the background tracker:
```bash
python main.py --web
```
Open your browser to: **`http://localhost:8420`** (or `http://127.0.0.1:8420`).

### 📱 2. Viewing Live on Mobile (Local Wi-Fi)
You can view your real-time dashboard on your phone right now without deploying anything:
1. Find your PC's local IP address (`ipconfig` in PowerShell, e.g. `192.168.1.15`).
2. Open Safari or Chrome on your phone: `http://192.168.1.15:8420`.
3. The dashboard connects via Server-Sent Events (SSE) with live `● Live` status updates every second.
4. Tap **"Add to Home Screen"** on your mobile browser to run it as a full-screen, native-feeling mobile app.

### 🎨 3. The "Alive Layer" Visualizations

<p align="center">
  <img src="assets/AI Activity.png" alt="Silent AI Daily Auditor - Alive Layer & Metric Visualizations" width="100%" />
</p>

- **48px Biological Day Activity Ribbon**: A continuous 24-hour horizontal track (04:00 AM $\to$ 04:00 AM) rendering every active block, hatched offline gaps, a live pulsating "Now" marker with an axis hairline, and a ~2% lighter future region. Clicking or focusing any segment smoothly scrolls to the matching session in the timeline.
- **120° Radial Focus & Cognitive Stability Gauge**: Real-time attention stability score paired with a switching velocity meter (switches / 10 min) and tinted Lucide status chips (`Balanced Focus`, `Deep Flow`, `Thrashing`).
- **7-Day Trend Sparklines**: SVG trendlines plotted dynamically across all 4 top KPI cards.
- **Interactive Category Allocation Bar**: Stacked proportional bar chart and category breakdown with keyboard accessibility and click-to-filter timeline drilldown.
- **40-Row Virtualized Timeline**: Linear-density stream with phase dividers, Comfortable vs Compact density toggles, popover app inspect menus, and smooth "Jump to Now" scroll anchoring.

<p align="center">
  <img src="assets/dashboard_timeline.png" alt="Silent AI Daily Auditor - Virtualized Timeline & Top Applications" width="100%" />
</p>

### ☁️ 4. Cloud Deployment (Vercel & Supabase)
- **Vercel Static Edge**: The web frontend lives in `web/static/` and is 100% vanilla ES6/CSS/HTML with self-hosted fonts and inline SVG icons—requiring zero build step and zero Node dependencies. Deploy instantly using the preconfigured [vercel.json](file:///g:/Important%20Projects/AI%20activity%20Tracker/vercel.json).
- **Supabase Cloud Sync**: The local engine acts as the data producer (tracking Win32 foreground windows locally) and can push distilled session snapshots to Supabase Postgres. The web client's built-in `TransportAdapter` in [api.js](file:///g:/Important%20Projects/AI%20activity%20Tracker/web/static/js/api.js) automatically switches between `local` REST/SSE and `cloud` Supabase queries depending on the hostname.

---

## 📊 Sample Real-Time Terminal View (`--status`)

```text
====================================================================
📊 SILENT AUDITOR — REAL-TIME FOCUS STATUS (2026-09-13)
====================================================================
🕒 Total Span: 5h 54m   │  💻 Active: 5h 34m (94%)   │  ☕ AFK: 20m (6%)

--------------------------------------------------------------------
⚡ ATTENTION FLOW & COGNITIVE STABILITY:
--------------------------------------------------------------------
  • Cognitive State:     Deep Flow State 🌊 (10.0 switches / 10m active)
  • Context Transitions: 336 total switches (171 app switches, 165 tab glances)
  • Flow Distribution:   66.1% Deep Flow 🌊 │ 30.0% Balanced ⚖️ │ 3.9% Thrashing ⚡
  • Longest Flow Block:  55m in chrome (Home - NetMirror)
  • Unified AI Dev Arc:  48m continuous AI & Engineering sprint [12:21 AM - 01:09 AM]

--------------------------------------------------------------------
📈 REAL-TIME TIME ALLOCATION:
--------------------------------------------------------------------
  [██████░░░░░░░░░░] 35.2%  Gaming                  (2h 5m)
  [████░░░░░░░░░░░░] 27.9%  Media & Streaming       (1h 38m)
  [████░░░░░░░░░░░░] 22.1%  Code & Engineering      (1h 18m)
  [█░░░░░░░░░░░░░░░]  7.2%  Browsing & Research     (25m)
  [█░░░░░░░░░░░░░░░]  5.7%  Offline / Rest          (20m)
  [░░░░░░░░░░░░░░░░]  1.0%  Other / Apps            (3m)
  [░░░░░░░░░░░░░░░░]  1.0%  Utilities & Downloads   (3m)

--------------------------------------------------------------------
📱 TOP APPLICATIONS & NOTABLE SESSIONS:
--------------------------------------------------------------------

  • factorio (2h 2m total)
      └─ 2h 2m: Factorio: Space Age 2.0.7

  • chrome (1h 45m total)
      ├─  57m: Home - NetMirror
      ├─   7m: HOW I DESTROY EVERY SYLAS WITH IRELIA (100% WINRATE) | YouTube
      ├─   5m: YouTube
      ├─   4m: 📔 Daily Life Chronicle & Focus Audit — 2026-09-13 (7.2/10) - khuzaima...
      ├─   2m: 📔 Daily Life Chronicle & Focus Audit — 2026-09-12 (7.6/10) - khuzaima...
      ├─   1m: knowledge pronunciation - Google Search
      ├─   1m: LLM Leaderboard - Best Text & Chat AI Models Compared
      └─  + 53 quick glance tabs (< 1m each, 25m total)

  • Antigravity IDE (1h 17m total)
      ├─  11m: AI activity Tracker - Antigravity IDE - FEATURE_EXPLAINER_AND_LEARNIN...
      ├─  10m: AI activity Tracker - Antigravity IDE - AGENT_HANDOVER_AND_CHANGELOG.md
      ├─   9m: AI activity Tracker
      ├─   7m: AI activity Tracker - Antigravity IDE - sensory_engine.py
      ├─   7m: AI activity Tracker - Antigravity IDE - Walkthrough
      ├─   7m: AI activity Tracker - Antigravity IDE - Implementation Plan
      ├─   4m: AI activity Tracker - Antigravity IDE - CORE_ARCHITECTURE_AND_FEATURE...
      └─  + 18 quick glance tabs (< 1m each, 18m total)

--------------------------------------------------------------------
🕒 CHRONOLOGICAL TIMELINE (Clean Flow with Exact Times):
--------------------------------------------------------------------
  ─── ☀️ Morning Session (06:00 AM - 12:00 PM) ───
  [11:41 AM - 11:42 AM] ( 45s)  💻  Antigravity IDE: AI activity Tracker - distillation.py
  [11:42 AM - 11:42 AM] ( 40s)  💻  Antigravity IDE: AI activity Tracker - test_fragmentation.py
  [11:43 AM - 11:43 AM] ( 55s)  💻  Antigravity IDE: AI activity Tracker - CORE_ARCHITECTURE_AND_...
  [11:44 AM - 11:45 AM] ( 55s)  📺  chrome: Coke Studio Season 8| Tajdar-e-Haram| Atif Aslam | YouTube
  [11:48 AM - 11:49 AM] (  3m)  ☕  Away From Desk / Rest Break
  [11:49 AM - 11:51 AM] (  2m)  💻  Antigravity IDE: AI activity Tracker - Walkthrough
  [11:52 AM - 12:01 PM] (  8m)  💻  Antigravity IDE: AI activity Tracker - FEATURE_EXPLAINER_AND_...
  [12:04 PM - 12:05 PM] ( 30s)  🌐  chrome: LLM Leaderboard - Best Text & Chat AI Models Compared
  [12:12 PM - 12:12 PM] ( 20s)  🌐  Peace: Peter's Equalizer APO Configuration Extension (Peace) 1.6...
  [12:17 PM - 12:18 PM] (  1m)  🔒  chrome: [Protected Bank Content]
  [12:18 PM - 12:22 PM] (  3m)  💻  Antigravity IDE: AI activity Tracker - CORE_ARCHITECTURE_AND_...
====================================================================
```

---

## 🔒 Privacy Guarantees

1. **No Screen Capture**: The engine only reads the title text of the currently active foreground window using standard Windows APIs.
2. **Local-First**: Window titles and time tallies stay strictly on your local disk (`data/temp_today.json`).
3. **Password Masking**: Keywords such as `Bank`, `PayPal`, `Incognito`, `1Password`, and `Bitwarden` are automatically scrubbed and replaced with `[Protected Content]`.
4. **Single Daily LLM Call**: Your data is only sent to Google Gemini once at the end of the day to generate the structured audit, minimizing network exposure.

---

## 🧪 Running Tests

To run the automated unit and end-to-end test suite (66 offline unit tests passing in ~0.50s):
```bash
python -m unittest discover -s tests -p "test_*.py"
```

---

## 📄 License
MIT License. Feel free to use, customize, and build upon it!
