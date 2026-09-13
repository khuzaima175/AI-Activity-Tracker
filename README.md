# 🎯 The Silent AI Daily Auditor & Life Chronicle

> A zero-maintenance, privacy-first, 3-tier daily productivity tracker, life chronicler, and executive AI coach for Windows.

Tracks your active focus, application usage, and idle periods 100% offline with **0% CPU usage** and **zero screen capturing**. At the end of each day (or on demand), it distills your day's work and calls **Google Gemini** once to produce a comprehensive, deeply personal **Executive Daily Focus Audit & Media Journal** delivered straight to your inbox and local disk.

---

## 🌟 Key Features

- 🔕 **0% CPU Sensory Engine**: Ultra-lightweight Windows API polling every 5 seconds. Consumes virtually no battery or processing power.
- 🔒 **100% Privacy-First & Offline Storage**: No screenshots, no video recordings, no third-party cloud analytics. Everything is stored locally in `data/temp_today.json` until the end-of-day distillation.
- ⏸️ **System Sleep & Offline Gap Tracking**: Automatically detects when the machine is shut down, suspended, or asleep. Gaps $\ge 5$ minutes are cleanly logged as `[⏸️ System Sleep / Offline Gap]`, eliminating hallucinated browsing across reboots.
- 🎮 **Dedicated Video Game Recognition & Journal**: Games (Factorio, Steam, Mortal Kombat, repacks, emulators) are automatically segregated from software engineering tasks and cataloged in a dedicated gaming journal.
- 🕒 **Exact Timestamp Tracking**: Tracks and reports exact time intervals (`[19:35 - 19:42]`) for all activities, videos, gaming sessions, and focus blocks.
- ⏱️ **Retroactive AFK Attribution**: Retroactively reassigns the initial 3-minute idle interval to AFK upon inactivity, completely eliminating the "ghost work" bug.
- 🔊 **Windows Audio Playback Awareness (`pycaw`)**: Inspects Windows CoreAudio sessions in real time. If a tutorial, conference call, or video is actively rendering sound, the idle threshold relaxes to 30 minutes, preventing false "Away from desk" flags even with zero mouse movement.
- 🎭 **Custom Title Aliasing & Granular Privacy**:
  - **Block Applications (`ignored_apps`)**: Completely drop any `.exe` from tracking (0s logged, zero data sent to Gemini).
  - **Block Any Websites & URLs (`ignored_titles`)**: Completely drop matching browser tabs, domains, or website URLs with zero logging.
  - **Mask Sensitive Titles (`mask_titles`)**: Redacts banking and password managers to `[Protected <Keyword> Content]`.
  - **Custom Aliases (`custom_title_masks`)**: Map private websites, personal domains, or internal projects to custom labels (e.g. `"Doing Something Strange"`, `"Private Research"`), keeping real URLs, domains, and page titles 100% hidden from Gemini.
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
- 🪟 **Windowless Background Daemon**: Starts invisibly on Windows boot with 0 flashing console windows via `launch_tracker.vbs`.

---

## 🏗️ 3-Tier Architecture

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
│  - Identifies wall-clock gaps (>= 5m) & logs sleep pauses   │
│  - Classifies games (Factorio, Steam, Mortal Kombat)        │
│  - Purges momentary micro-switches (< 15s accidental clicks)│
│  - Compresses contiguous timeline blocks into sessions      │
│  - Bundles into a compact, high-density 9-section prompt    │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│  TIER 3: Gemini Cognitive Synthesis (The Daily Coach)       │
│  - Interprets your full day semantically in 1 single call   │
│  - Primary model: gemini-3.5-flash-lite (fast & robust)     │
│  - Evaluates Focus Score & categorizes work vs recreation   │
│  - Catalogs media, gaming, code & research with timestamps  │
│  - Dispatches to Email (Resend), Windows Toast, Markdown    │
└─────────────────────────────────────────────────────────────┘
```

> 📖 **Deep Dive Documentation**: For detailed core algorithms, gap calculations, and debugging notes, see [CORE_ARCHITECTURE_AND_FEATURES.md](CORE_ARCHITECTURE_AND_FEATURES.md).

---

## 📁 Repository Structure

```text
├── core/
│   ├── sensory_engine.py       # Windows foreground & idle tracker (ctypes API)
│   ├── storage.py              # Atomic JSON persistence, gap logging & recovery
│   ├── distillation.py         # Noise filtering, gaming detection & prompt builder
│   ├── auditor.py              # Gemini AI client with automatic model fallbacks
│   ├── delivery.py             # Multi-channel dispatcher (inline CSS email, Toast)
│   ├── guardian.py             # Focus Guardian anti-distraction monitor
│   ├── tray.py                 # Optional Windows system tray icon (pystray)
│   └── config.py               # Strongly typed configuration loader
├── tests/                      # Full test suite (29 unit & lifecycle tests)
├── data/                       # Local activity database (excluded from git)
│   ├── temp_today.json         # Active day's live metrics
│   ├── tracker.pid             # Daemon single-instance lock file
│   └── archive/                # Archived past days
├── daily_logs/                 # Generated daily Markdown reports (report_YYYY-MM-DD.md)
├── main.py                     # Central CLI controller & executive dashboard
├── setup_autostart.py          # Configures silent boot shortcut in shell:startup
├── create_desktop_shortcuts.py # Generates handy one-click desktop shortcuts
├── launch_tracker.vbs          # Invisible background launcher (0 console windows)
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
    "audio_idle_threshold_seconds": 1800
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
This gives you:
- **`Daily Tracker Status`**: Instantly pops open your real-time stats and chronological timeline.
- **`Send Daily Audit to Email`**: Forces an immediate Gemini audit, generates the Markdown report, and sends the HTML email.

### Enable Silent Autostart on Boot
To have the tracker run silently in the background every time Windows logs in:
```bash
python setup_autostart.py
```
*(You can disable it anytime by deleting the shortcut from `shell:startup` or running `stop_tracker.bat`)*

### CLI Commands
```bash
# Check today's logged metrics and exact chronological timeline
python main.py --status

# Force an immediate Gemini audit and send to email
python main.py --audit-now

# Test notification channels (Windows Toast, Email)
python main.py --test-delivery

# Run with interactive System Tray icon
python main.py --tray

# Run standard background daemon
python main.py --daemon
```

---

## 📊 Sample Real-Time Terminal View (`--status`)

```text
====================================================================
📊 SILENT AUDITOR — REAL-TIME FOCUS STATUS (2026-09-12)
====================================================================
🕒 Total Span: 2h 9m   │  💻 Active: 1h 59m (92%)   │  ☕ AFK: 9m (8%)

--------------------------------------------------------------------
📈 REAL-TIME TIME ALLOCATION:
--------------------------------------------------------------------
  [█████░░░░░░░░░░░] 31.4%  Browsing & Research     (40m)
  [████░░░░░░░░░░░░] 25.7%  Media & Streaming       (33m)
  [███░░░░░░░░░░░░░] 17.6%  Gaming                  (22m)
  [██░░░░░░░░░░░░░░] 14.1%  Code & Engineering      (18m)
  [█░░░░░░░░░░░░░░░]  7.6%  Offline / Rest          (9m)
  [█░░░░░░░░░░░░░░░]  3.3%  Utilities & Downloads   (4m)

--------------------------------------------------------------------
📱 TOP APPLICATIONS & NOTABLE SESSIONS:
--------------------------------------------------------------------

  • chrome (1h 19m total)
      ├─  16m: ChatGPT: Chat, Work, Create & Code with AI
      ├─  11m: I Put GPT-6 Astra Through the Ultimate Test (Unexpected!) | YouTube
      ├─   9m: Home - NetMirror
      ├─   6m: Australian cricket team in England in 1948 - Wikipedia
      ├─   4m: Sohail Afridi Reached Islamabad, Rare Scenes After The Landing...
      └─  + 65 quick glance tabs (< 1m each, 24m total)

  • factorio (16m total)
      └─  16m: Factorio: Space Age 2.0.7

  • Antigravity IDE (15m total)
      ├─   4m: AI activity Tracker - Antigravity IDE - main.py
      ├─   4m: AI activity Tracker - Antigravity IDE - delivery.py
      └─  + 5 quick glance tabs (< 1m each, 3m total)

--------------------------------------------------------------------
🕒 CHRONOLOGICAL TIMELINE (Clean Flow with Exact Times):
--------------------------------------------------------------------
  [11:18 - 11:22] (  3m)  🌐  chrome: List of sports figures considered the greatest - Wikipedia
  [11:22 - 11:28] (  6m)  🌐  chrome: Australian cricket team in England in 1948 - Wikipedia
  [11:28 - 11:29] (  1m)  📺  chrome: Home - NetMirror
  [12:33 - 12:35] (  2m)  ⚙️  fdm: Free Download Manager
  [12:35 - 12:36] (  1m)  ⚙️  ApplicationFrameHost: Settings
  [12:38 - 12:38] ( 20s)  🎮  chrome: pShare - Download Mortal Kombat [DODI Repack] torrent
  [12:39 - 12:50] ( 11m)  📺  chrome: I Put GPT-6 Astra Through the Ultimate Test | YouTube
  [12:51 - 12:52] (  1m)  💻  Antigravity IDE: AI activity Tracker - delivery.py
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

To run the automated unit and end-to-end test suite:
```bash
python -m unittest discover -s tests -p "test_*.py"
```

---

## 📄 License
MIT License. Feel free to use, customize, and build upon it!
