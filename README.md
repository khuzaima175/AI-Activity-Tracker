# AI Activity Tracker (Silent Daily Auditor)

A lightweight, privacy-first Windows activity tracker that runs quietly in the background, logs your workflow locally, and uses Google Gemini to generate a clean daily focus summary delivered to your inbox.

No screen recording. No keylogging. No telemetry. It polls active window titles and idle state via native Windows APIs, stores everything locally, and runs a single LLM summary at the end of the day.

<p align="center">
  <img src="assets/AI Activity.png" alt="Silent Daily Auditor Web Dashboard" width="100%" />
</p>

---

## Features

### Passive, Low-Overhead Tracking
- **Native Windows API polling**: Checks foreground window title and idle state every 5 seconds via `ctypes` (~0% CPU / battery overhead).
- **Smart idle & retroactive AFK**: Reassigns the initial idle threshold to AFK once inactivity is confirmed to avoid inflating active work time.
- **Audio playback awareness**: Inspects Windows CoreAudio (`pycaw`). Active audio (tutorials, videos, calls) extends the idle threshold to 30 minutes to prevent false AFK tags while watching content.
- **Meeting detection**: Automatically extends idle thresholds during active calls in Zoom, Teams, Webex, Google Meet, or Slack Huddles.
- **Sleep & shutdown tracking**: Accurately logs system sleep and power-offs without clock drift or Daylight Saving Time glitches. Gaps $\ge$ 5 minutes are cataloged as offline rest.

### Privacy-First by Design
- **100% local storage**: Raw logs stay in `data/temp_today.json`. Data is only processed on your machine.
- **Application & URL exclusion**: Completely drop tracking for designated `.exe` files (`ignored_apps`) or browser domains (`ignored_titles`).
- **Sensitive title masking**: Replaces banking, password manager, and private browsing titles with `[Protected Content]`.
- **Custom aliases**: Map confidential project titles or internal URLs to custom names (`custom_title_masks`) before logs reach the AI prompt.

### Daily Gemini Audits & Dispatch
- **Structured daily breakdown**: Evaluates your day into a focus score (1–10), category allocation, chronological phase log, game journal, media/tutorials watched, code sessions, and next-day startup tasks.
- **Multi-channel delivery**: Sends an HTML report via Resend, writes a local Markdown log to `daily_logs/`, and triggers native Windows toast notifications.
- **Crash & power cut recovery**: If your machine shuts down before the scheduled audit time, un-audited logs are automatically summarized on next boot.
- **Focus Guardian**: Optional gentle desktop nudges when browsing distracting sites (e.g. YouTube, Reddit, Twitter) during work hours, with automatic whitelisting for programming channels and tutorials.

### Web Dashboard & CLI
- **Local web interface**: Fast local dashboard (`http://localhost:8420`) with a 24-hour activity ribbon, radial focus gauge, sparkline trends, and a virtualized timeline.
- **Live updates**: Real-time event streaming via Server-Sent Events (SSE).
- **Mobile-friendly**: Responsive layout accessible from your phone on the same local network.
- **Terminal monitor**: Rich CLI status viewer (`--status`, `--status --watch`) with attention flow metrics and chronological history.

> 📖 **Deep Technical Architecture**: For detailed algorithms, state diagrams, data structures, and edge-case handling, see [ARCHITECTURE.md](ARCHITECTURE.md).

---

## Quick Start

### 1. Clone & Install
Requires Python 3.10+ on Windows.

```bash
git clone https://github.com/khuzaima175/AI-Activity-Tracker.git
cd AI-Activity-Tracker
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Set your API keys in `.env`:

```env
# Gemini API Key (https://aistudio.google.com/)
GEMINI_API_KEY=your_gemini_api_key_here

# Resend API Key for email reports (https://resend.com)
RESEND_API_KEY=your_resend_api_key_here

# Recipient email address
REPORT_EMAIL_TO=your_email@gmail.com
```

### 3. Start the Tracker
To launch both the tracker and the web dashboard:

```bash
python main.py --web
```

Or start the background tracker only:

```bash
python main.py --daemon
```

---

## Configuration & Privacy Controls

All tracker settings and privacy rules live in `config.json`:

```json
{
  "tracker": {
    "tick_interval_seconds": 5,
    "idle_threshold_seconds": 180,
    "audio_idle_threshold_seconds": 1800,
    "meeting_idle_threshold_seconds": 1800,
    "meeting_processes": ["zoom.exe", "teams.exe", "webex.exe", "slack.exe"],
    "meeting_keywords": ["zoom meeting", "google meet", "microsoft teams", "webex", "huddle"]
  },
  "privacy": {
    "ignored_apps": [
      "1Password.exe",
      "Bitwarden.exe",
      "LockApp.exe",
      "explorer.exe",
      "Taskmgr.exe"
    ],
    "ignored_titles": [
      "secret-domain.com",
      "internal-dashboard"
    ],
    "mask_titles": [
      "Bank",
      "PayPal",
      "Incognito",
      "Private Browsing"
    ],
    "custom_title_masks": {
      "internal-repo": "Project Alpha Development",
      "client-portal": "Client Work"
    }
  },
  "schedule": {
    "auto_report_time": "21:00",
    "auto_audit_yesterday_on_startup": true
  }
}
```

### Privacy Options Explained
- **`ignored_apps`**: Completely drops listed executables. Zero seconds logged, zero entries recorded, zero data sent to Gemini.
- **`ignored_titles`**: Completely ignores browser tabs or windows matching these strings.
- **`mask_titles`**: Scrubs sensitive terms and replaces them with `[Protected <Term> Content]`. Keeps the time duration tracked while protecting account numbers and credentials.
- **`custom_title_masks`**: Maps specific keywords or domains to custom labels (e.g. replacing internal client URLs with a generic project label).

---

## CLI & Usage

### Common Commands

| Command | Description |
| :--- | :--- |
| `python main.py --web` | Starts background tracking and launches the local web dashboard (`http://localhost:8420`). |
| `python main.py --status` | Prints today's tracked metrics and timeline to the terminal. |
| `python main.py --status --watch` | Live terminal monitor that auto-refreshes every 5 seconds. |
| `python main.py --status --yesterday` | Inspects yesterday's activity metrics. |
| `python main.py --status --hours 4` | Filters timeline to the last 4 hours (handles midnight rollovers). |
| `python main.py --audit-now` | Forces an immediate Gemini summary and sends the email report. |
| `python main.py --test-delivery` | Tests email and desktop toast notification channels. |
| `python main.py --tray` | Runs the tracker with a Windows system tray icon. |
| `python main.py --daemon` | Runs the tracker as a headless background process. |

### Helper Scripts
The repository includes convenience scripts for common Windows tasks:
- `start_web.bat` / `start_tracker.bat`: One-click startup scripts.
- `status.bat`: Opens the live terminal monitor.
- `audit_now.bat`: Runs an immediate audit.
- `stop_tracker.bat`: Gracefully stops the running daemon.
- `setup_autostart.py`: Sets up a silent startup shortcut in Windows `shell:startup`.
- `create_desktop_shortcuts.py`: Generates desktop shortcuts for Dashboard, Status, and Audit.

---

## Web Dashboard

The local web interface is built with vanilla HTML, CSS, and modern ES6 JavaScript (served via FastAPI). It requires no build step or node runtime.

- **URL**: `http://localhost:8420`
- **Mobile Access**: Open `http://<YOUR_PC_LOCAL_IP>:8420` from any device on your local Wi-Fi.

<p align="center">
  <img src="assets/dashboard_timeline.png" alt="Silent Daily Auditor Virtualized Timeline" width="100%" />
</p>

### Dashboard Features
- **24-Hour Activity Ribbon**: Visual timeline of your entire day showing active work, gaming, breaks, and sleep gaps.
- **Radial Focus Gauge**: Real-time focus score paired with context-switch velocity (transitions / 10 min).
- **Virtualized Timeline**: Efficient chronological event log with density options (Comfortable vs Compact) and search/category filters.
- **Cloud Sync (Optional)**: Can sync distilled macro-sessions to Supabase Postgres when configured in `config.json`.

---

## Terminal Status Preview (`--status`)

```text
====================================================================
📊 SILENT AUDITOR — REAL-TIME FOCUS STATUS (2026-09-13)
====================================================================
🕒 Total Span: 5h 54m   │  💻 Active: 5h 34m (94%)   │  ☕ AFK: 20m (6%)

--------------------------------------------------------------------
⚡ ATTENTION FLOW & COGNITIVE STABILITY:
--------------------------------------------------------------------
  • Cognitive State:     Deep Flow State (10.0 switches / 10m active)
  • Context Transitions: 336 total switches (171 app switches, 165 tab glances)
  • Flow Distribution:   66.1% Deep Flow │ 30.0% Balanced │ 3.9% High Switching
  • Longest Flow Block:  55m in chrome (Home - NetMirror)
  • Unified Dev Sprint:  48m continuous engineering session [12:21 AM - 01:09 AM]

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
      ├─   7m: Video Title | YouTube
      ├─   5m: YouTube
      └─  + 53 quick glance tabs (< 1m each, 25m total)

  • Antigravity IDE (1h 17m total)
      ├─  11m: AI activity Tracker - FEATURE_EXPLAINER.md
      ├─  10m: AI activity Tracker - sensory_engine.py
      └─  + 18 quick glance tabs (< 1m each, 18m total)

--------------------------------------------------------------------
🕒 CHRONOLOGICAL TIMELINE:
--------------------------------------------------------------------
  ─── ☀️ Morning Session (06:00 AM - 12:00 PM) ───
  [11:41 AM - 11:42 AM] ( 45s)  💻  Antigravity IDE: AI activity Tracker - distillation.py
  [11:42 AM - 11:42 AM] ( 40s)  💻  Antigravity IDE: AI activity Tracker - test_fragmentation.py
  [11:44 AM - 11:45 AM] ( 55s)  📺  chrome: Coke Studio Season 8 | YouTube
  [11:48 AM - 11:49 AM] (  3m)  ☕  Away From Desk / Rest Break
  [11:52 AM - 12:01 PM] (  8m)  💻  Antigravity IDE: AI activity Tracker - core/
  [12:17 PM - 12:18 PM] (  1m)  🔒  chrome: [Protected Bank Content]
====================================================================
```

---

## Running Tests

Run the full offline test suite:

```bash
python -m unittest discover -s tests -p "test_*.py"
```

---

## License

MIT License. Free for personal and commercial use.
