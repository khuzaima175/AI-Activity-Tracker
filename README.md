# AI Activity Tracker

A Windows foreground-activity tracker with a local dashboard, computer-session history, and optional Gemini reports. It samples window titles and idle state; it does not record screens or keystrokes.

Updated **2026-12-14**. See [implementation notes](docs/IMPLEMENTATION_NOTES.md) for shipped behavior, [architecture](docs/ARCHITECTURE.md) for internals, [performance optimization](docs/PERFORMANCE_OPTIMIZATION.md) for CPU/RAM benchmarks, and [roadmap](docs/ROADMAP.md) for remaining features.

**Platform:** Windows only (uses Win32 foreground-window, idle, and power APIs). Python 3.10+. Licensed under [MIT](LICENSE).

![AI Activity Tracker Dashboard](assets/dashboard_preview.png)

## Try it without tracking (demo mode)

```powershell
python -m pip install -r requirements.txt
python main.py --demo
```

Open `http://127.0.0.1:8421`. Demo mode generates a week of **synthetic** activity and sample reports in `data/demo/` (git-ignored). It never starts tracking, never touches your real `data/` or `daily_logs/`, and disables Gemini, email, Discord, Telegram, and Supabase. The **Audit now** button needs a Gemini key and does nothing useful here; the pre-written sample reports show what audits look like.

## Dashboard

- A live **Current session** clock shows observed computer-use span, start time, and active percentage (with CSS-contained second updates that avoid card reflows). It continues while you review earlier dates and pauses when tracker updates stop.
- The **Sessions** tab lists saved sessions across dates, with active/away/gaming details, top app, and timeline links. Recorded sleep and confirmed shutdown/sign-out end a session; closing the dashboard does not.
- A dedicated full-page **Reports** tab displays the daily Markdown executive chronicle with date switching, focus score badge, Copy Markdown, Download `.md`, and on-demand Audit triggering.
- **Settings** lives in a clean topbar gear icon (`#settingsTopBtn`) rather than the sidebar, keeping navigation focused on Today, Timeline, Sessions, and Reports.
- **Active Time** includes gaming. Work intent is separate; longest focus defaults to work with an Any focus option. The gauge and coaching text use measured activity instead of sample scores or trends.
- Ribbon tooltips, drag range selection, explicit time inputs, proportional category/app micro-bars, and visible category/app filters synchronize daily metrics, timeline, categories, and top apps.
- Timeline corrections support undo and optional future rules. A tutorial can stay Media & Streaming while counting as work.
- Whole-day work targets, targets for work blocks of at least 25 minutes, and gaming caps support presets, creation, editing, and removal.
- Ctrl+K/Cmd+K opens navigation, filters, Reports, Sessions, Settings, and audit preview.
- **Theme & Scene** presets (**Alpine Indigo**, **Obsidian Amber**, **Cedar Emerald**, **Arctic Blue**, **Clean Studio**) pair curated palettes and accents with `< 14 KB` `1280×720` static WebP backdrops (single-texture memory retention, zero `backdrop-filter` blur, `Still` 0-frame default with optional auto-pausing `Ambient` drift, and Dark/Light/System modes).
- Responsive controls and the desktop timeline/top-app split keep the dashboard easy to scan.

## Setup

Requires Windows and Python 3.10 or newer. The dashboard uses plain JavaScript and CSS with no frontend build step.

```powershell
git clone https://github.com/khuzaima175/AI-Activity-Tracker.git
cd AI-Activity-Tracker
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python main.py --web
```

Open `http://127.0.0.1:8420`. The web command starts tracking if an instance is not already running. Restart the process after updating Python/configuration and refresh browser tabs for updated assets.

Configure optional providers and delivery credentials in `.env`, using `.env.example` as the reference. Gemini uses `GEMINI_API_KEY` or the supported Google key; email uses `RESEND_API_KEY` and `REPORT_EMAIL_TO`. Discord, Telegram, and Supabase credentials also load from environment variables. Configure model identifiers supported by your provider account in `config.json`.

```powershell
python main.py --daemon
python main.py --tray
python main.py --status
python main.py --status --watch
python main.py --yesterday
python main.py --status --hours 3
```

`--audit-now` directly runs an audit; `--test-delivery` sends test notifications. These can contact configured services. The dashboard preview flow is separate.

## Configuration and storage

Public settings live in `config.json`. Machine-specific privacy rules live in ignored `data/privacy.json`, merged over public privacy settings. For example:

```json
{
  "ignored_titles": ["private.example"],
  "custom_title_masks": {"confidential-project": "Private project"}
}
```

Capture/recovery use `data/temp_today.json`; archives use `data/archive/`. SQLite at `data/history.sqlite3` mirrors history and stores corrections, rules, goals, and power events. This is a staged migration, not SQLite-only capture. Back up JSON, SQLite, and private settings together while tracking is stopped. Local reports use `daily_logs/`.

The default logical day starts at 04:00. Sessions can cross midnight and that cutoff without splitting. New intervals have UTC endpoints; legacy minute-only logs have approximate boundaries.

## Privacy and reports

Exclusions remove app/title identity while recording anonymous continuity. Aliases run before protected whole-word masks, which inspect both original titles and aliases. Historic audit inputs are remasked before sending.

Dashboard **Audit now** previews the masked prompt, provider, and destinations. The single-use preview expires after three minutes; generation uses exactly that snapshot. Scheduled and CLI audits follow separate configured workflows. Optional Gemini, delivery, and Supabase synchronization send data externally when enabled. Local JSON and SQLite are not application-encrypted.

Secrets, private rules, databases, generated activity reports, and test profiles are Git ignored. See the [targeted security review](docs/SECURITY_REVIEW.md) for audit scope and limitations.

## Phone and LAN access

1. Set `web.host` to `0.0.0.0` and set a random `TRACKER_WEB_TOKEN` of at least 24 characters in `.env`.
2. Configure the required LAN origin in `web.cors_origins`, restart, and allow the port through your firewall for the intended network.
3. Open `http://<PC_IP>:8420/pair` on the phone and enter the token. Pairing creates an HttpOnly, SameSite=Strict cookie for private APIs/SSE, valid for 12 hours.

Default access remains loopback. HTTP does not encrypt data or pairing credentials: use a trusted LAN or configure HTTPS for untrusted networks. Never put tokens in URLs. Changing the token invalidates paired sessions. LAN access does not provide PWA installation or track phone activity.

## Startup and missing-activity diagnostics

Windows startup uses `launch_tracker.vbs`; `start_tracker.bat` uses the same launcher. Recovery audits run after sampling starts. Older-day capture is archived even if an earlier report already exists; older audit checkpoints cannot replace newer observations. The scheduler waits for its next clock occurrence instead of auditing immediately on every morning boot.

Windowless launches write private rotating diagnostics to `data/runtime.log`, including startup and minute-level tracker health. Check this file if capture stops; a startup shortcut alone is not evidence of successful capture. Restart the tracker to activate these fixes. Missing records cannot be reconstructed from uptime or shutdown timestamps.

## Performance and resource efficiency

Measured over 10-second steady-state windows via Chrome DevTools Protocol (`SystemInfo.getProcessInfo`, `Performance.getMetrics`) and OS process counters (see [PERFORMANCE_OPTIMIZATION.md](docs/PERFORMANCE_OPTIMIZATION.md)):

- **Foreground dashboard (`Still` default)**: **`0.39%`** tab renderer CPU, `1.21 MB` JS heap (`vs 0.60 MB` for `about:blank`), `17` style recalcs / 10s (down from `628`), and `21.13 ms` main-thread task time / 10s (down from `458.93 ms`).
- **Background tab (`document.hidden`)**: **`0.01%`** tab renderer CPU, **`0`** SSE messages (EventSource closes after a 2s grace window and reconnects automatically on tab focus), **`0`** layouts, **`0`** style recalcs, **`0.00 ms`** script time, and cleared `setInterval` timers.
- **Python backend & sensory engine**: `~0.15%` CPU and `~44.7 MB` Private RAM (`~59 MB` Working Set). Steady-window `(hwnd, pid, title)` and PID caching make `get_active_window_info()` **5.4x faster** (`0.019 ms` per tick), `@functools.lru_cache` makes title cleaning **48.7x faster**, and identical-window SSE broadcasts are throttled to once every 5s.

## Verification and limits

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

Latest validation: **123 Python tests**, headless Chrome CDP performance benchmarks (`active-still`, `active-ambient`, `background-hidden`), and synthetic desktop/mobile UI verification checks passed with `0` runtime errors. Power-event mapping and the passive listener lifecycle were tested without sleeping/shutting down the active PC. No real audit was sent during validation.

Sessions measure observed use, not uptime, screen-on time, or physical sitting. Audio and call-title heuristics can still overcount presence. Trends, heatmaps, a full rule editor, goal alerts, intent sessions, PWA, and local models remain in the roadmap.


### Known limitations

- Windows only; physical sleep/reboot/lock behavior is not yet validated on real hardware.
- Capture uses JSON for recovery with a SQLite mirror; the SQLite-only migration is unfinished. Data is not encrypted at rest.
- Goal alerts, streaks, and a full correction-rule editor are planned (see [roadmap](docs/ROADMAP.md)).
- Gemini reports need `GEMINI_API_KEY`; they send masked activity summaries to Google when enabled.

