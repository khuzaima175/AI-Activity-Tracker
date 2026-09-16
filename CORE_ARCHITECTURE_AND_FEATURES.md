# 🧠 Core Architecture & Feature Implementation Guide

> Complete technical documentation of all core systems, newly implemented features, algorithms, data flows, and debugging playbooks for **The Silent AI Daily Auditor & Life Chronicle**.

---

## 📑 Table of Contents

1. [Architectural Overview](#-architectural-overview)
2. [Feature 1: Offline Gap Tracking & System Sleep Detection (DST & Monotonic Immune)](#-feature-1-offline-gap-tracking--system-sleep-detection-dst--monotonic-immune)
3. [Feature 2: Video Game Recognition & Dedicated Gaming Journal](#-feature-2-video-game-recognition--dedicated-gaming-journal)
4. [Feature 3: 9-Section Structured Narrative & Granular Chronology](#-feature-3-9-section-structured-narrative--granular-chronology)
5. [Feature 4: Email Client Compatibility & Bulletproof CSS Inlining](#-feature-4-email-client-compatibility--bulletproof-css-inlining)
6. [Feature 5: Retroactive AFK Attribution & Ghost Work Prevention](#-feature-5-retroactive-afk-attribution--ghost-work-prevention)
7. [Feature 6: Focus Guardian & Educational Whitelisting](#-feature-6-focus-guardian--educational-whitelisting)
8. [Feature 7: Executive CLI Dashboard (`--status`)](#-feature-7-executive-cli-dashboard---status)
9. [Feature 8: Robust Single-Instance PID Locking & Fast Shutdown](#-feature-8-robust-single-instance-pid-locking--fast-shutdown)
10. [Feature 9: "Context-Thrashing" & Attention Fragmentation Index](#-feature-9-context-thrashing--attention-fragmentation-index)
11. [Feature 10: Reactive Local-First Web Platform, "Alive Layer" & Mobile UX](#-feature-10-reactive-local-first-web-platform-alive-layer--mobile-ux)
12. [Feature 11: Silent Screen-Share & Video Conference Recognition (Meeting Immunity)](#-feature-11-silent-screen-share--video-conference-recognition-meeting-immunity)
13. [Feature 12: Daylight Saving Time (DST) & Monotonic Time Math](#-feature-12-daylight-saving-time-dst--monotonic-time-math)
14. [Feature 13: Historical Status Inspection & Biological Day Rollover Race Hardening](#-feature-13-historical-status-inspection--biological-day-rollover-race-hardening)
15. [Feature 14: 12-Hour Executive Watch & Virtualized Single-Line Timeline](#-feature-14-12-hour-executive-watch--virtualized-single-line-timeline)
16. [Debugging, Testing & Verification Playbook](#-debugging-testing--verification-playbook)

---

## 🏛️ Architectural Overview

The application follows an offline-first **4-Tier Pipeline**:

```mermaid
flowchart TD
    subgraph TIER 1: Sensory Engine [Local Windows Sensory Engine]
        A[Win32 API GetForegroundWindow] -->|Every 5s| B[SensoryEngine.tick]
        C[ctypes GetLastInputInfo] -->|Idle Check| B
        B -->|Active App/Window| D[ActivityStorage.record_activity]
        B -->|Idle >= 3m| E[Retroactive AFK Deduction]
        E --> D
        B -->|Continuous Distraction| F[FocusGuardian Toast Nudge]
    end

    subgraph STORAGE: Atomic Persistence
        D -->|Atomic os.replace| G[data/temp_today.json]
        D -->|System Sleep / Shutdown| H[data/tracker.pid Lock]
    end

    subgraph TIER 2: Data Distillation Engine
        G -->|End of Day or --audit-now| I[distill_activity_data]
        I --> J[Gap Detection & Offline Split]
        I --> K[Game Detection & Gaming Split]
        I --> L[build_audit_prompt: 9-Section Payload]
    end

    subgraph TIER 3: LLM Synthesis & Dispatch
        L --> M[Google Gemini 3.5 Flash Lite API]
        M -->|Markdown Report| N[DeliveryDispatcher]
        N -->|Inline Styled XHTML| O[Email Client: Gmail/Outlook via Resend]
        N -->|Windows Toast| P[Desktop Toast Notification]
        N -->|Saved Markdown| Q[daily_logs/report_YYYY-MM-DD.md]
        N -->|Archive Day Data| R[data/archive/activity_YYYY-MM-DD.json]
    end

    subgraph TIER 4: Reactive Web Platform & Mobile Experience
        D -->|SSE Push /api/v1/stream| S[FastAPI Backend: web/server.py]
        S -->|Live rAF EventSource| T[web/static: Alive Layer & Virtualized Timeline]
        T -->|Zero-Build Static Edge| U[Vercel Deployment: vercel.json]
        D -.->|Distilled Snapshot Sync| V[(Supabase Cloud Postgres)]
        V -.->|Cloud TransportAdapter| T
    end
```

---

## 🔌 Feature 1: Offline Gap Tracking & System Sleep Detection (DST & Monotonic Immune)

### Problem It Solves
When a computer is powered off, put to sleep, or the tracker is restarted hours later, applications open before sleep (e.g. Chrome with Wikipedia or a media tab) retained their window handle. Previously, the engine merged activities with identical process and title across time jumps. This caused **hallucinated multi-hour browsing sessions** (e.g., falsely reporting that the user read Wikipedia for 80 continuous minutes across a 62-minute system shutdown). Furthermore, naive local timestamp subtractions during Daylight Saving Time (DST) shifts could produce phantom 1-hour gaps or negative jumps.

### Implementation in Core

#### 1. In-Storage Gap Logging ([core/storage.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/core/storage.py))
`ActivityStorage.record_activity` computes the gap delta using UTC-anchored timestamps (`last_updated_utc`), falls back gracefully to legacy local `last_updated`, and clamps negative intervals to zero:

```python
# core/storage.py
now_utc = datetime.now(timezone.utc)
now_local = datetime.now()

last_up_utc = self.current_data.get("last_updated_utc")
last_up = self.current_data.get("last_updated")
is_gap = False

if last_up_utc:
    try:
        prev_dt = datetime.fromisoformat(last_up_utc)
        gap_seconds = (now_utc - prev_dt).total_seconds()
        if gap_seconds < 0:
            gap_seconds = 0.0  # Clamp negative clock skews
        if gap_seconds >= 300:  # 5+ minute jump = machine was off or sleeping
            is_gap = True
            blocks = self.current_data.setdefault("timeline_blocks", [])
            if blocks:
                gap_start = blocks[-1]["end"]
                gap_end = now_local.strftime("%H:%M")
                if gap_start != gap_end:
                    blocks.append({
                        "start": gap_start,
                        "end": gap_end,
                        "process": "System",
                        "title": "System Sleep / Offline Gap",
                        "duration_seconds": int(gap_seconds),
                    })
    except Exception:
        pass
```
- When `is_gap == True`, the engine **prohibits** merging with `blocks[-1]`, preventing contamination across power cuts.
- Custom AFK labels (e.g., `"System Sleep / Hibernation"`) are preserved rather than overwritten with generic idle text.
- `last_updated_utc` is recorded alongside `last_updated` on every flush for unambiguous cross-timezone durability.

#### 2. Distillation Gap Insertion & AFK Decomposition ([core/distillation.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/core/distillation.py))
In `distill_activity_data()`:
- **Adjacent Session Gap Check**: Computes minutes between `current_session["end"]` and `next_block["start"]`. If $\Delta t \ge 5\text{ mins}$, flushes the current session and inserts an explicit `[⏸️ System Sleep / Offline Gap]` block.
- **AFK Decomposition**: If an AFK block spans a large time range (e.g. `09:41 - 11:03`, 82m) but only recorded a small idle tick duration (e.g. 586s / ~10m), it splits the block into:
  1. Active screen-free pause: `[09:41 - 09:50] (10m) AFK: Away From Keyboard / Idle Pause`
  2. Offline / sleep interval: `[09:50 - 11:03] (1h 12m) System: ⏸️ System Sleep / Offline Gap`

---

## 🎮 Feature 2: Video Game Recognition & Dedicated Gaming Journal

### Problem It Solves
Complex games (such as *Factorio: Space Age*, simulation games, and modded RPGs) frequently reference engineering terms ("automation", "logistics", "bots"). Because previous prompts lacked a dedicated gaming category, Gemini misclassified Factorio as **Deep Work / Software Engineering**, burying gaming time inside code task tallies.

### Implementation in Core

#### 1. Gaming Classification Heuristic ([core/distillation.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/core/distillation.py))
```python
GAME_PROCESSES = {
    "factorio.exe", "steam.exe", "steamwebhelper.exe", "epicgameslauncher.exe",
    "gta5.exe", "cyberpunk2077.exe", "witcher3.exe", "eldenring.exe",
    "minecraft.exe", "javaw.exe", "csgo.exe", "cs2.exe", "dota2.exe",
    "valorant.exe", "r5apex.exe", "overwatch.exe", "leagueclient.exe",
    "genshinimpact.exe", "starrail.exe", "rpcs3.exe", "yuzu.exe", "ryujinx.exe",
    "cemu.exe", "retroarch.exe", "dolphin.exe",
}

GAME_KEYWORDS = (
    "factorio", "mortal kombat", "dodi repack", "fitgirl repack",
    "repack", "gameplay", "playstation", "steam community", "nexusmods", "speedrun",
)

def is_game_activity(process_name: str, window_title: str) -> bool:
    proc = process_name.lower()
    title = window_title.lower()
    if proc in GAME_PROCESSES:
        return True
    return any(kw in proc or kw in title for kw in GAME_KEYWORDS)
```

#### 2. Isolation from Deep Work
- In `distill_activity_data()`, games are aggregated into `gaming_apps` and `gaming_totals`.
- Gaming sessions are tagged with `[🎮 Game]` badges in the chronological timeline.
- Prompt explicitly injects:
  ```text
  === 🎮 DETECTED GAMING & RECREATIONAL ACTIVITY (MANDATORY GAMING LOG) ===
  IMPORTANT: These are VIDEO GAMES. Do NOT classify them as Deep Work or Software Engineering!
  ```
- Generates a dedicated **`## 6. 🎮 Gaming, Interactive Play & Virtual Worlds`** section in the final markdown report.

---

## 📜 Feature 3: 9-Section Structured Narrative & Granular Chronology

### Problem It Solves
The previous prompt asked Gemini to compress the entire day into 3 macro bullets (`Morning Session`, `Midday Focus`, `Evening Wind-Down`). This resulted in an over-compressed summary where 12 hours of diverse activities were smeared into 3 short paragraphs.

### Implementation in Core ([core/distillation.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/core/distillation.py))

The report structure was expanded to 9 distinct, non-overlapping sections:

| # | Section Title | Purpose |
|---|---|---|
| **1** | `🌅 Day Story & Narrative Overview` | 2-3 paragraph overarching narrative of the day's flow. |
| **2** | `📊 Focus & Energy Score: X/10` | Objective evaluation of discipline and cognitive throughput. |
| **3** | `⏱️ Holistic Routine & Time Breakdown` | 6-category table: Deep Work & Code, Gaming & Interactive Play, Skill Acquisition, Leisure & Media, Communication, Offline Life & Sleep. |
| **4** | `🕒 Chronological Daily Routine & Flow` | **Step-by-step phase sequence** with exact timestamps `[HH:MM - HH:MM]`, duration, category badges, and rich context. |
| **5** | `🎬 Media & Video Journal` | Table of all streaming/YouTube videos, timestamps, durations, and takeaways. |
| **6** | `🎮 Gaming, Interactive Play & Virtual Worlds` | Dedicated log of games played (e.g. Factorio, Mortal Kombat setups), exact durations, and in-game achievements. |
| **7** | `💻 Software Engineering, Code & Professional Projects` | Granular breakdown of repositories, IDE files (`delivery.py`, `main.py`), and terminal commands. |
| **8** | `📚 Research, Ideas & Knowledge Exploration` | AI leaderboards, technical documentation, and Wikipedia deep dives. |
| **9** | `🧭 The Coach & Biographer's Daily Reflections` | Daily Wins, Attention Leaks, and 1 Actionable Idea for Tomorrow. |

---

## 📧 Feature 4: Email Client Compatibility & Bulletproof CSS Inlining

### Problem It Solves
Desktop web clients (especially Gmail Web and Outlook Desktop) aggressively strip `<head>`, `<style>`, and `body` CSS tags. This caused dark-mode reports to render as **invisible light text on default white canvas**, readable only when highlighted with a mouse cursor.

### Implementation in Core ([core/delivery.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/core/delivery.py))

#### 1. Regex Inline Style Injector (`_inline_email_styles`)
Instead of relying on external stylesheets, `DeliveryDispatcher._inline_email_styles()` dynamically injects explicit inline `style="..."` attributes directly into HTML tags parsed from Markdown:

```python
# core/delivery.py
replacements = [
    (r"<h1\b[^>]*>", '<h1 style="color: #F8FAFC !important; font-size: 22px; font-weight: 700; border-bottom: 2px solid #38BDF8; ...">'),
    (r"<h2\b[^>]*>", '<h2 style="color: #38BDF8 !important; font-size: 17px; font-weight: 600; border-bottom: 1px solid #334155; ...">'),
    (r"<p\b[^>]*>", '<p style="color: #E2E8F0 !important; font-size: 14px; line-height: 1.65; margin: 12px 0; ...">'),
    (r"<table\b[^>]*>", '<table width="100%" border="0" cellspacing="0" cellpadding="0" style="..." bgcolor="#162032">'),
    (r"<th\b[^>]*>", '<th bgcolor="#0F172A" style="background-color: #0F172A; color: #38BDF8 !important; ...">'),
    (r"<td\b[^>]*>", '<td style="color: #E2E8F0 !important; border: 1px solid #334155; padding: 10px 12px; ...">'),
    (r"<li\b[^>]*>", '<li style="color: #E2E8F0 !important; margin-bottom: 6px; font-size: 14px; ...">'),
]
```

#### 2. XHTML 1.0 Strict Wrapper
Wraps content in an XHTML Transitional table container with inline `bgcolor="#0F172A"` attributes on parent `<table>` and `<td>` tags, guaranteeing that even if a client strips CSS entirely, the dark background and readable light fonts remain intact.

---

## ⏱️ Feature 5: Retroactive AFK Attribution & Ghost Work Prevention

### Problem It Solves
When a user steps away from their desk, the system cannot classify the time as AFK until the idle threshold (default: 3 minutes) elapses. Previously, those initial 3 minutes were erroneously credited to the open foreground application as "active work" (the *ghost work* bug).

### Implementation in Core ([core/sensory_engine.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/core/sensory_engine.py) & [core/storage.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/core/storage.py))

When `get_idle_time_seconds() >= effective_idle_threshold`:
1. The engine checks if this is the first tick transitioning to AFK (`not self._was_afk`).
2. Calls `storage.retroactive_reassign_last_window_to_afk(int(idle_seconds))`.
3. `storage.py` searches backwards for the last non-AFK block, deducts up to `idle_seconds` from that application's duration, and credits it directly to `AFK`.

---

## 🛡️ Feature 6: Focus Guardian & Educational Whitelisting

### Problem It Solves
Users watching programming courses or technical walkthroughs on YouTube were receiving distracting focus nudges intended only for entertainment rabbit holes.

### Implementation in Core ([core/guardian.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/core/guardian.py))

`FocusGuardian.is_educational_content()` checks window titles against educational keywords:
```python
# core/guardian.py
def is_educational_content(self, title: str) -> bool:
    title_lower = title.lower()
    return any(keyword in title_lower for keyword in self.config.educational_keywords)
```
- If a user is on YouTube watching *"Factorio Logistic Bots Explained"* or *"Python Concurrency Deep Dive"*, the title matches educational keywords and the distraction timer does **not** accumulate.
- Distraction nudges only trigger when entertainment/social media runs continuously without educational keywords during focus hours (09:00 - 18:00).

---

## 📊 Feature 7: Executive CLI Dashboard (`--status` & `--status --watch`)

### Problem It Solves
1. **Noisy Terminal Dumps**: The raw status dump previously printed 50+ lines of raw 5-second window titles, making it noisy and unreadable in terminal windows.
2. **Static Snapshots vs Live Monitoring**: Previously, checking progress required repeatedly re-running `python main.py --status` or clicking `status.bat` every few minutes, interrupting focus.
3. **In-Memory Cache vs Disk Staleness**: When watching in a continuous terminal loop, a naive process reading from an in-memory `ActivityStorage` instance would repeatedly display stale cached data unless explicitly told to reload latest metrics written to `data/temp_today.json` by the background sensory daemon.

### Implementation in Core ([main.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/main.py) & [core/storage.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/core/storage.py))

- **ASCII Progress Bars**: `_render_ascii_bar(pct, width=16)` visualizes time allocation across high-level categories (Browsing, Media, Gaming, Code & Engineering, Offline/Rest).
- **Tab Noise Collapsing**: Any window title with $<1\text{ minute}$ of total duration is collapsed into:
  `└─ + N quick glance tabs (< 1m each, Xm total)`
- **Contiguous Timeline Fusion**: Contiguous timeline events are consolidated and Badged with category icons (`💻 Code`, `🎮 Gaming`, `📺 Media`, `🌐 Browsing`, `🔒 Protected`).
- **Live Watch Mode (`--watch` / `-w`, `--interval <N>`)**:
  - `status.bat` launches `python main.py --status --watch` by default.
  - On every interval tick (default: 5 seconds), it calls `storage.reload()` which re-reads `data/temp_today.json` under `self._lock` and updates `self.current_data` in memory.
  - Clears console via `cls` (Windows) or `clear` (Unix), and re-renders the live executive dashboard with active durations, fragmentation index, and chronological timeline.
  - Wrapped in defensive `try / except Exception as e:` with `traceback.print_exc()` to prevent unhandled exceptions from erasing the console buffer into an empty screen.
- **Dual-Date Yesterday Fallback**: `storage.get_yesterday_data()` checks both logical yesterday (offset by the 04:00 AM biological cutoff) and calendar yesterday (`date.today() - timedelta(days=1)`) ensuring continuous status checks across midnight and test runs.

---

## 🔒 Feature 8: Robust Single-Instance PID Locking & Fast Shutdown

### Problem It Solves
Background daemon duplicates could corrupt JSON files or contend for Windows API hooks. Furthermore, inspecting processes via `psutil` previously flagged commands like `powershell -Command "python main.py ..."` as running daemons because `main.py` appeared in the PowerShell process's command-line string.

### Implementation in Core ([main.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/main.py))

```python
# main.py
if check_process_table:
    for p in psutil.process_iter(["pid", "name", "cmdline"]):
        if p.info["pid"] != current_pid and p.info["cmdline"]:
            p_name = (p.info["name"] or "").lower()
            if not p_name.startswith("python"):
                continue  # Skip powershell.exe, cmd.exe, wscript.exe
            cmdline_str = " ".join(p.info["cmdline"])
            if "main.py" in cmdline_str and not any(flag in cmdline_str for flag in ("--status", "--test-delivery", "--audit-now")):
                return False
```
- Fast shutdown hooks (`atexit`, `SIGINT`, `SIGTERM`) ensure that if Windows shuts down, atomic flush completes in `< 10ms` with zero network blocking.

---

## ⚡ Feature 9: "Context-Thrashing" & Attention Fragmentation Index (Vibe Coding Aware)

### Problem It Solves
Two hours logged inside an IDE with 50 frantic browser tab switches is fundamentally different from two hours spent uninterrupted on a single architectural file. Raw duration metrics failed to capture cognitive continuity, task switching friction, and attention fragmentation. Furthermore, in the era of AI-assisted development ("vibe coding"), developers naturally and rapidly iterate between editors, terminals, AI models, and localhost previews. The tracker must recognize this productive toolchain loop without falsely penalizing it as distraction.

### Implementation in Core ([core/distillation.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/core/distillation.py) & [main.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/main.py))

#### 1. Context-Switching & Fragmentation Algorithm
`compute_fragmentation_metrics(raw_blocks, total_screen_time_sec)`:
- Excludes AFK pauses and system sleep gaps.
- Tracks transitions between adjacent active blocks (process switches and in-app window/tab switches).
- Integrates `is_dev_ai_activity()` toolchain clustering (`cursor`, `windsurf`, `zed`, `code`, `antigravity`, `terminal`, `warp`, `chatgpt`, `claude`, `localhost`, `github`, etc.).
- Normalizes transitions to 10-minute active intervals:
  $$\text{Switching Velocity} = \frac{\text{Total Switches}}{\text{Total Screen Seconds} / 600}$$
- Classifies 10-minute active intervals with vibe-coding aware thresholds:
  - **Deep Flow State 🌊**: $\le 10$ switches per 10 minutes.
  - **Active Vibe Coding Flow ⚡🤖 / Balanced Focus ⚖️**: $10.1 - 35$ switches per 10 minutes (or up to $50$ switches / 10m when $>35\%$ switches are inside dev/AI toolchains).
  - **High-Frequency Multitasking 🔀**: $35.1 - 38$ switches per 10 minutes in non-dev tools.
  - **High Context-Thrashing ⚡**: $> 38$ switches per 10 minutes in non-dev tools (or $> 50$ in dev).
- Extracts the user's **Longest Unbroken Flow Block** in a single application.

#### 2. LLM Prompt Integration & Cognitive Guidance
Injects the telemetry into `build_audit_prompt()` under `=== ⚡ COGNITIVE FLOW & ATTENTION FRAGMENTATION ===`:
- Mandates in Rule 5 that Gemini explicitly evaluate cognitive continuity in Section 2 (Focus & Energy Score) and Section 9 (Attention Leaks).

#### 3. Real-Time Terminal Card (`--status` and `--yesterday`)
Renders a live card in the CLI dashboard:
```text
--------------------------------------------------------------------
⚡ ATTENTION FLOW & COGNITIVE STABILITY:
--------------------------------------------------------------------
  • Cognitive State:     Deep Flow State 🌊 (9.3 switches / 10m active)
  • Context Transitions: 300 total switches (148 app switches, 152 tab glances)
  • Flow Distribution:   68.3% Deep Flow 🌊 │ 31.0% Balanced ⚖️ │ 0.7% Thrashing ⚡
  • Longest Flow Block:  55m in chrome (Home - NetMirror)
```

---

## 🌐 Feature 10: Reactive Local-First Web Platform, "Alive Layer" & Mobile UX

### Problem It Solves
Command-line tools (`--status`, `--audit-now`) are robust for terminal power-users, but they lack visual spatialization. An executive cannot intuitively glance at a terminal and perceive:
1. When during the 24-hour biological cycle their attention was fragmented vs continuous.
2. How application durations relate proportionally across categories.
3. The exact timeline of sessions without massive scrolling.
Furthermore, traditional web dashboards built with bloated frameworks (Next.js/React, Tailwind) introduce build friction, heavy NPM dependency trees, and generic "AI-generated" aesthetics (translucent glassmorphism, rainbow gradient accent strips, and stark white scrollbars).

### Technical Implementation

#### 1. FastAPI Async Server & SSE Live Streaming ([web/server.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/web/server.py))
The local daemon exposes a high-performance, non-blocking ASGI web server at `http://127.0.0.1:8420`:
- **Server-Sent Events (`GET /api/v1/stream`)**: Broadcasts a live JSON payload every second containing the foreground application, sanitized window title, AFK state, and timestamp:
  ```json
  {"type": "tick", "process": "Code.exe", "title": "metrics_card.js - Activity Tracker", "is_afk": false}
  ```
- **REST Endpoints**:
  - `GET /api/v1/status`: Comprehensive daily aggregates, category breakdown, top apps, and cognitive stability.
  - `GET /api/v1/status/dates`: Fast directory index of available historical archive dates.
  - `GET /api/v1/timeline/{date}`: Hierarchical chronological session stream grouped into biological day phases.
  - `GET /api/v1/audit/{date}`: Rendered Markdown executive audit and focus score.
  - `POST /api/v1/audit/trigger`: Asynchronous execution of Gemini distillation and multi-channel dispatch.

#### 2. The "Alive Layer" Mathematical Visualizations

<p align="center">
  <img src="assets/dashboard_overview.png" alt="Feature 10 - The Alive Layer Mathematical Visualizations" width="100%" />
</p>

- **48px Biological Day Activity Ribbon ([day_ribbon.js](file:///g:/Important%20Projects/AI%20activity%20Tracker/web/static/js/components/day_ribbon.js))**:
  - Operates on a 24-hour biological window starting at $04:00\text{ AM}$ ($14,400\text{s}$) to avoid unnatural midnight splits.
  - Coordinates computed strictly via relative seconds:
    $$\text{left}\% = \frac{\text{startSec} - 14400}{86400} \times 100\%$$
    $$\text{width}\% = \max\left(\frac{\text{durationSec}}{86400} \times 100\%, 0.25\%\right)$$
  - **Hatched Gaps**: Offline periods ($\ge 5\text{m}$) and system sleep render with diagonal striped CSS patterns.
  - **Now Marker Affordance**: Displays the exact current minute with a pulsing glow, hover tooltip, 1px vertical hairline traversing down through the axis, and an unrecorded future region (`.day-ribbon-future`) tinted ~2% lighter (`rgba(255, 255, 255, 0.02)`) to distinguish unrecorded time from offline gaps.
  - **Mobile 3-Tick Axis**: Drops intermediate ticks (`08:00`, `16:00`, etc.) below $480\text{px}$, maintaining clean milestone ticks (`04:00`, `12:00`, `04:00`).

- **120° Radial Focus Stability Gauge ([metrics_card.js](file:///g:/Important%20Projects/AI%20activity%20Tracker/web/static/js/components/metrics_card.js))**:
  - Implements SVG circle stroke geometry:
    $$\text{Circumference } C = 2\pi r = 2\pi(36) \approx 226.19\text{px}$$
    $$\text{Arc Length } L = \frac{120^\circ}{360^\circ} \times C \approx 75.40\text{px}$$
    $$\text{stroke-dashoffset} = L \times (1 - \text{scoreRatio})$$
  - Renders alongside a switching velocity counter and tinted Lucide status chips (`scale` for Balanced Focus, `activity` for Flow, `zap-off` for Thrashing).

- **7-Day Dynamic Trend Sparklines ([metrics_card.js](file:///g:/Important%20Projects/AI%20activity%20Tracker/web/static/js/components/metrics_card.js))**:
  - Normalizes 7-point numeric arrays into coordinate pairs bounded by a $60\text{px} \times 20\text{px}$ SVG viewBox with $2\text{px}$ padding.

#### 3. Virtualized 40-Row Chronological Stream ([timeline_stream.js](file:///g:/Important%20Projects/AI%20activity%20Tracker/web/static/js/components/timeline_stream.js))

<p align="center">
  <img src="assets/dashboard_timeline.png" alt="Feature 10 - Virtualized 40-Row Chronological Stream & Top Applications" width="100%" />
</p>

- Employs an `IntersectionObserver` sentinel to paginate large days (180+ sessions) in 40-row increments.
- **Uncompressed Header & Dedicated Filter Sub-Bar**: Decoupled the timeline header into `.timeline-header-main` (Title, Session Badge, Density Toggle, and a strictly single-line `.timeline-jump-btn` with `white-space: nowrap`) and a dedicated, full-width `.timeline-filter-bar` (Category Color Dot, Filter Name, `✕` Clear Button, and "Show all" link). Prevents control collision and vertical text fracturing.
- **Responsive 2-Line Row Layout ($\le 768\text{px}$)**: Overrides compact/comfortable fixed row heights with `height: auto !important; min-height: 38px;` to give process titles 100% width on line 1, with timestamps, duration, and process name cleanly aligned on line 2.
- **Bidirectional Filter Reset**: Users can clear active category filters directly from the timeline filter bar or via the interactive `.cat-filter-clear-badge` in the Category Allocation header.
- **Scroll Retention & Jump to Now**: Retains exact scroll coordinates across state changes and locks smooth scrolling to `wrapper.scrollHeight` without mid-flight cancellation from background SSE ticks.
- **Density Toggles**: Instant CSS class switching between `comfortable` (34px rows) and `compact` (26px rows).

#### 4. Mobile First Responsive Shell ([layout.css](file:///g:/Important%20Projects/AI%20activity%20Tracker/web/static/css/layout.css))
- **48px Compact Topbar**: Automatically shortens brand title to `"Silent Auditor"` on $\le 640\text{px}$ viewports.
- **Slide-Up Bottom-Sheet Date Picker**: Replaces truncated native select dropdowns with a touch-friendly bottom sheet.
- **56px Fixed Bottom Navigation**: Desktop footer statusbar collapses into an app-style bottom navigation bar (Today, Timeline, Reports, Settings) with safe-area inset support and scroll clearance.
- **Full Keyboard Accessibility (A11y)**: Ribbon segments and category rows provide `tabindex="0"`, `role="button"`, `aria-label`, `aria-pressed`, and `2px` accent focus rings (`:focus-visible`).

#### 5. Local-First Cloud Bridge ([api.js](file:///g:/Important%20Projects/AI%20activity%20Tracker/web/static/js/api.js) & [vercel.json](file:///g:/Important%20Projects/AI%20activity%20Tracker/vercel.json))
- The frontend operates with zero build steps (Vanilla HTML5, CSS3, ES6 modules, self-hosted Inter fonts, and Lucide SVG sprite).
- `vercel.json` provides clean path rewrites for static edge hosting.
- `TransportAdapter` detects `localhost` vs remote hostnames, querying local FastAPI endpoints on desktop or Supabase Postgres in cloud environments.

---

## 🎥 Feature 11: Silent Screen-Share & Video Conference Recognition (Meeting Immunity)

### Problem It Solves
The "Spotify Trap" was successfully resolved using `pycaw` audio session inspection—relaxing idle thresholds to 30 minutes when headphones render sound. However, a major edge case remained: **silent or muted conference calls**.
Consider an engineer attending a 90-minute architecture review in Zoom, Teams, Webex, Google Meet, or a Slack Huddle where they are muted, listening to intermittent remarks, or watching a colleague screen-share code. During silent pauses or when audio output drops, the standard 3-minute idle threshold would fire, wrongly logging the engineer as "Away from desk" (`AFK`).

### Implementation in Core ([core/sensory_engine.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/core/sensory_engine.py) & [core/config.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/core/config.py))

1. **Configurable Thresholds & Matching Targets**:
   - `meeting_idle_threshold_seconds`: Defaults to `1800` (30 minutes).
   - `meeting_processes`: `["zoom.exe", "teams.exe", "webex.exe", "slack.exe"]`.
   - `meeting_keywords`: `["zoom meeting", "microsoft teams", "webex", "meet.google.com", "huddle"]`.

2. **Multi-Modal Meeting Recognition Algorithm**:
   ```python
   # core/sensory_engine.py
   TITLE_CONFIRMED_PROCESSES = {"slack.exe", "slack"}

   def is_meeting_active(self, process_name: str, window_title: str) -> bool:
       proc_lower = process_name.lower()
       title_lower = window_title.lower()

       # For multi-purpose messaging apps (Slack), process alone is insufficient;
       # window title must confirm active call/huddle:
       if proc_lower in TITLE_CONFIRMED_PROCESSES:
           return any(kw in title_lower for kw in self.config.meeting_keywords)

       # Dedicated meeting apps match by executable process name:
       if any(m_proc in proc_lower for m_proc in self.config.meeting_processes):
           return True

       # Browser-based calls match by scoped domain or keyword:
       return any(kw in title_lower for kw in self.config.meeting_keywords)
   ```
   - **Chat App False Positive Protection**: Slack is used for typing text chat all day. If `slack.exe` alone relaxed the threshold to 30m, an employee who walked away from Slack would never be marked AFK. By enforcing `TITLE_CONFIRMED_PROCESSES = {"slack.exe", "slack"}`, Slack *only* relaxes the threshold when the title confirms an active `"huddle"`.
   - **Scoped Domain Matching**: Using `"meet.google.com"` rather than `"meet "` ensures general browsing (e.g., searching for "meetups" or "meet requirements") does not trigger meeting immunity.

3. **Runtime Relaxation in `SensoryEngine.tick()`**:
   ```python
   # core/sensory_engine.py
   is_meeting = self.is_meeting_active(process_name, window_title)
   if is_meeting:
       effective_idle_threshold = max(effective_idle_threshold, self.config.meeting_idle_threshold_seconds)
   ```

---

## 🌐 Feature 12: Daylight Saving Time (DST) & Monotonic Time Math

### Problem It Solves
In systems relying purely on wall-clock local time (`datetime.now()`), Daylight Saving Time transitions (clocks jumping forward 1 hour in spring or backward 1 hour in autumn) cause catastrophic timeline math errors:
- **Spring Forward (+1h jump at 02:00 $\to$ 03:00)**: Subtraction between ticks yields 3605 seconds instead of 5 seconds, falsely creating a 1-hour `[⏸️ System Sleep / Offline Gap]`.
- **Fall Back (-1h jump at 02:00 $\to$ 01:00)**: Subtraction yields negative values ($-3595\text{s}$), causing negative session durations or timeline order inversions.

### Implementation in Core ([core/sensory_engine.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/core/sensory_engine.py) & [core/storage.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/core/storage.py))

1. **Monotonic Tick Intervals**:
   `SensoryEngine.tick()` calculates interval duration using `time.monotonic()` instead of wall-clock time:
   ```python
   now_mono = time.monotonic()
   delta_seconds = now_mono - self._last_tick_monotonic
   self._last_tick_monotonic = now_mono
   ```
   Monotonic clocks are guaranteed to never jump forward or backward, regardless of NTP adjustments or DST transitions.

2. **UTC Timestamp Persistence & Negative Clamping**:
   - `last_updated_utc` is stored as an ISO 8601 UTC string (`datetime.now(timezone.utc).isoformat()`).
   - Gap detection calculates difference between UTC timestamps, which continuously advance without seasonal discontinuity.
   - Any residual negative clock skews are defensively clamped:
     ```python
     if gap_seconds < 0:
         gap_seconds = 0.0
     ```

---

## 📅 Feature 13: Historical Status Inspection & Biological Day Rollover Race Hardening

### Problem It Solves
1. **04:00 AM Biological Day Rollover Race Condition**:
   At 04:00 AM local time, when the biological day transitions, `record_activity` detects that the active date has changed. If the background daemon or audit callback called `storage.get_data()`, it risked reading the freshly initialized empty schema for the new day rather than the completed data of the day just concluded.
2. **Historical Status Navigation**:
   The web dashboard and CLI previously lacked an unambiguous endpoint to query status metrics for past days stored in `data/archive/activity_YYYY-MM-DD.json`.

### Implementation in Core ([core/storage.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/core/storage.py), [web/server.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/web/server.py) & [main.py](file:///g:/Important%20Projects/AI%20activity%20Tracker/main.py))

1. **Explicit Historical Day Query (`storage.get_data_for_date`)**:
   ```python
   # core/storage.py
   def get_data_for_date(self, target_date: str) -> Optional[Dict[str, Any]]:
       """Thread-safe retrieval of data for an explicit date.
       Returns live in-memory data if target_date matches current_data,
       otherwise attempts to load from data/archive/activity_{target_date}.json.
       """
       with self._lock:
           if self.current_data and self.current_data.get("date") == target_date:
               return copy.deepcopy(self.current_data)
           archive_file = self.archive_dir / f"activity_{target_date}.json"
           if archive_file.exists():
               try:
                   with open(archive_file, "r", encoding="utf-8") as f:
                       return json.load(f)
               except Exception:
                   return None
           return None
   ```
2. **Race-Free Rollover Callback in `main.py`**:
   ```python
   # main.py
   def on_day_change(yesterday_str: str) -> None:
       yesterday_data = storage.get_data_for_date(yesterday_str) or storage.get_yesterday_data()
       if yesterday_data:
           run_daily_audit(yesterday_data, date_str=yesterday_str)
   ```
3. **Web API Endpoint `GET /api/v1/status?date=YYYY-MM-DD`**:
   `web/server.py` and `TimelineService.get_status_summary()` accept an optional `date` query parameter. If provided, the endpoint extracts metrics for that historical date from `storage.get_data_for_date(date)` with full category breakdowns, top apps, and focus scores.

---

## 🕒 Feature 14: 12-Hour Executive Watch & Virtualized Single-Line Timeline

### The Challenge
Internal timestamps throughout the system are recorded in `HH:MM` 24-hour military format to simplify minute-offset math, sorting, and gap detection. However, displaying 24-hour timestamps (`14:35`, `21:00`) in the web UI and CLI produced a rigid technical feel rather than an intuitive, executive daily chronicle. Furthermore, introducing `AM` / `PM` strings caused timeline intervals (`[06:32 AM – 06:34 AM]`) to wrap across multiple lines when column widths were constrained to 110px.

### The Solution
1. **Decoupled Internal Math from Presentation**:
   - Internal storage in `data/temp_today.json` continues using 24h `HH:MM` strings for fast, robust minute arithmetic (`parse_time_to_minutes`).
   - Presentation layers utilize `format_time_12h()` in Python and `formatTime12h()` in JavaScript to render clean 12-hour strings (`[06:32 AM – 06:34 AM]`, `4 AM`, `8 PM`).
2. **Single-Line Monospace Width Optimization**:
   - Adjusted `.timeline-time-col` width to `175px` with `white-space: nowrap;` and `font-size: 11.5px` in `web/static/css/components.css`, ensuring start and end intervals fit on a single horizontal row across desktop and mobile.
3. **Reactive Phase & Axis Parsing**:
   - The Day Ribbon axis scale renders clear `4 AM`, `8 AM`, `12 PM`, `4 PM`, `8 PM`, `12 AM`, `4 AM` ticks.
   - Timeline phase headers parse time ranges into sentence-cased overlines with 12-hour intervals (`Morning session · 06:00 AM – 12:00 PM`).

---

## 🧪 Debugging, Testing & Verification Playbook

### 1. Running the Automated Test Suite
The repository includes **67 isolated offline unit & static contract tests** covering the sensory engine, storage, distillation, gaming detection, guardian, web server, design tokens, meeting immunity, 12h formatting, and accessibility contracts:

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

Expected output:
```text
Ran 67 tests in ~0.50s
OK
```

### 2. Inspecting Raw Active Data
To inspect the active day's live metrics:
```powershell
# View formatted JSON directly
Get-Content data\temp_today.json | ConvertFrom-Json | Select-Object date, total_tracked_seconds, afk_seconds
```

### 3. Launching the Web Dashboard
```powershell
# Starts the background daemon and mounts the web application at http://localhost:8420
python main.py --web
```

### 4. Checking the Real-Time Executive CLI View
```powershell
python main.py --status
```

### 5. Forcing an Immediate AI Audit & Dispatch
To trigger an immediate distillation and send an email report to `REPORT_EMAIL_TO`:
```powershell
python main.py --audit-now
```

### 6. Checking Background Daemon Status
```powershell
# Check running PID
Get-Content data\tracker.pid

# Verify process in Windows process table
Get-Process -Id (Get-Content data\tracker.pid)
```

### 7. Managing the Background Daemon
- **Start Daemon Windowless**: Double-click `launch_tracker.vbs` or run:
  ```powershell
  wscript //nologo launch_tracker.vbs
  ```
- **Stop Daemon**: Run `stop_tracker.bat` or:
  ```powershell
  Stop-Process -Id (Get-Content data\tracker.pid) -Force
  ```
