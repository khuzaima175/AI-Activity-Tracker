# 🎯 The Silent AI Daily Auditor & Life Chronicle

> A zero-maintenance, privacy-first, 3-tier daily productivity tracker, life chronicler, and executive AI coach for Windows.

Tracks your active focus, application usage, and idle periods 100% offline with **0% CPU usage** and **zero screen capturing**. At the end of each day (or on demand), it distills your day's work and calls **Google Gemini** once to produce a comprehensive, deeply personal **Executive Daily Focus Audit & Media Journal** delivered straight to your inbox and local disk.

---

## 🌟 Key Features

- 🔕 **0% CPU Sensory Engine**: Ultra-lightweight Windows API polling every 5 seconds. Consumes virtually no battery or processing power.
- 🔒 **100% Privacy-First & Offline Storage**: No screenshots, no video recordings, no third-party cloud analytics. Everything is stored locally in `data/temp_today.json` until the end-of-day distillation.
- 🕒 **Exact Timestamp Tracking**: Tracks and reports exact time intervals (`[19:35 - 19:42]`) for all activities, videos, and focus blocks.
- 🎬 **Smart Media Awareness**: Intelligently relaxes the idle threshold to 20 minutes when watching YouTube, Netflix, or media players, preventing false "Away from desk" flags while watching educational or entertainment content.
- 🧘 **Focus Guardian & Rabbit Hole Nudge**: Proactively monitors continuous distraction time on entertainment/social media during your core focus hours (e.g. 09:00 - 18:00) and displays a friendly Windows Toast when you exceed 45 continuous minutes on YouTube/social feeds.
- 🤖 **Executive AI Coach (Gemini 3.5 Flash Lite)**: Distills the entire day's flow into an 8-part narrative chronicle:
  1. 🌅 Narrative Day Story
  2. 📊 Focus & Energy Score (1–10)
  3. ⏱️ Holistic Time Split (Deep Work, Skill Acquisition, Leisure, AFK)
  4. 🕒 Chronological Daily Routine with exact time ranges
  5. 🎬 Media & Video Journal (every YouTube video classified as Educational vs Leisure)
  6. 💻 Projects & Code Deep Dive (files edited, terminal tasks)
  7. 📚 Research & Concept Exploration
  8. 🧭 Coach's Reflections (Wins, Attention Leaks, and Tomorrow's Actionable Idea)
- 📬 **Multi-Channel Dispatch**: Delivers beautifully styled HTML emails via **Resend**, native **Windows Toast** notifications, and local Markdown logs (`daily_logs/report_YYYY-MM-DD.md`).
- 🛡️ **Next-Boot Crash Recovery**: If your PC shuts down abruptly or loses power, the tracker flushes locally in <10ms. On next boot, it automatically audits yesterday's un-audited activity, sends your report, and archives the day cleanly.
- 🪟 **Windowless Background Daemon**: Starts invisibly on Windows boot with 0 flashing console windows via `launch_tracker.vbs`.

---

## 🏗️ 3-Tier Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  TIER 1: The Local Sensory Engine (Runs on your PC)         │
│  - Samples foreground active window every 5 seconds         │
│  - Tracks keyboard/mouse idle time via Windows ctypes API   │
│  - Detects system sleep & overnight hibernation gaps        │
│  - Smart Media Awareness (prevents false AFK on YouTube)    │
│  - Masks sensitive keywords & ignores password managers     │
│  - Crash-safe atomic persistence to data/temp_today.json    │
│  - Resource cost: 0% CPU | Privacy cost: 0%                 │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼ End of your day (e.g. 21:00)
┌─────────────────────────────────────────────────────────────┐
│  TIER 2: The Data Distillation (The Handoff)                │
│  - Purges momentary micro-switches (< 15s accidental clicks)│
│  - Groups and tallies total duration per app & window title │
│  - Compresses contiguous timeline blocks into sessions      │
│  - Bundles into a compact, high-density structured prompt   │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│  TIER 3: Gemini Cognitive Synthesis (The Daily Coach)       │
│  - Interprets your full day semantically in 1 single call   │
│  - Primary model: gemini-3.5-flash-lite (fast & robust)     │
│  - Evaluates Focus Score & categorizes work vs entertainment│
│  - Catalogs every streaming video with exact timestamps     │
│  - Dispatches to Email (Resend), Windows Toast, Markdown    │
└─────────────────────────────────────────────────────────────┘
```

---

## 📁 Repository Structure

```text
├── core/
│   ├── sensory_engine.py       # Windows foreground & idle tracker (ctypes API)
│   ├── storage.py              # Atomic JSON persistence & Next-Boot Recovery
│   ├── distillation.py         # Noise filtering & high-density prompt builder
│   ├── auditor.py              # Gemini AI client with automatic model fallbacks
│   ├── delivery.py             # Multi-channel dispatcher (Resend HTML email, Toast)
│   ├── tray.py                 # Optional Windows system tray icon (pystray)
│   └── config.py               # Strongly typed configuration loader
├── tests/                      # Full unit and end-to-end test suite
├── data/                       # Local activity database (excluded from git)
│   ├── temp_today.json         # Active day's live metrics
│   └── archive/                # Archived past days
├── daily_logs/                 # Generated daily Markdown reports (report_YYYY-MM-DD.md)
├── main.py                     # Central CLI controller & daemon loop
├── setup_autostart.py          # Configures silent boot shortcut in shell:startup
├── create_desktop_shortcuts.py # Generates handy one-click desktop shortcuts
├── launch_tracker.vbs          # Invisible background launcher (0 console windows)
├── start_tracker.bat           # Quick launcher script
├── stop_tracker.bat            # Quick stop script
├── status.bat                  # One-click terminal status check
├── audit_now.bat               # One-click immediate Gemini audit & email dispatch
├── config.json                 # User-configurable settings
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
You can adjust preferences in `config.json`:
- `auto_report_time`: Time of day to automatically audit and send your email (e.g. `"21:00"`).
- `idle_threshold_seconds`: Seconds of keyboard/mouse inactivity before being marked AFK (default: `180` = 3 mins).
- `ignored_apps`: Executables to ignore entirely (e.g. password managers).
- `mask_titles`: Keywords to scrub from window titles before logging.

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
=================================================================
📈 SILENT AUDITOR — REAL-TIME STATUS (2026-09-11)
=================================================================
Total Tracked Time: 1h 34m
Active Screen Time: 1h 24m
AFK / Rest Time:    9m
-----------------------------------------------------------------
Application & Activity Breakdown:
  • Antigravity IDE.exe (14m)
      - 4m: report_2026-09-11.md
      - 3m: temp_today.json
      - 2m: create_desktop_shortcuts.py
  • chrome.exe (58m)
      - 10m: DASTAN E SOCIAL MEDIA 2020 | Comedy Sketch | Karachi Vynz
      - 7m: A TSUNAMI in the Himalayas | How Nepal's Worst Disaster Happened?
      - 6m: LIFE AFTER WHATSAPP | Comedy Skit | Karachi Vynz Official
      - 6m: DASTAN E SOCIAL MEDIA 2025 - Karachi Vynz

-----------------------------------------------------------------
🕒 EXACT TIMELINE LOG (What you did at each time today):
-----------------------------------------------------------------
  [19:28 - 19:34] (4m) chrome.exe: A TSUNAMI in the Himalayas | Dhruv Rathee
  [19:35 - 19:42] (7m) chrome.exe: (7) A TSUNAMI in the Himalayas | Dhruv Rathee
  [19:42 - 19:45] (2m) ☕ Away From Desk / Rest
  [19:45 - 19:51] (5m) chrome.exe: (7) WAAH BHAE FULL BHAE (Revenge Edition)
  [19:51 - 19:58] (7m) chrome.exe: (7) LIFE AFTER WHATSAPP | Karachi Vynz
  [19:58 - 20:07] (8m) chrome.exe: DASTAN E SOCIAL MEDIA 2025 - Karachi Vynz
  [20:07 - 20:17] (10m) chrome.exe: (8) DASTAN E SOCIAL MEDIA 2020 | Karachi Vynz
=================================================================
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
