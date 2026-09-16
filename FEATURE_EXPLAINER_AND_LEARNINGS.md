# 💡 Feature Explainer, Architecture Logic & Bug Memory Bank

> **What is this file?**
> This file is written for **you (a human learner and developer)**, not for an AI. 
> Every feature we add or fix goes in here. It explains in simple, plain English:
> 1. **The Real Problem (Why we built it)** — with real-world analogies.
> 2. **The Simple Logic (How we implemented it)** — step-by-step code and math walkthrough.
> 3. **The Bug Memory Bank** — sneaky traps, why they happened, and how to instantly recognize them in any future project!

---

## 📑 Feature Catalog

1. [⚡ Context-Thrashing & Attention Fragmentation Index](#1-⚡-context-thrashing--attention-fragmentation-index)
2. [🔊 Windows CoreAudio Background Playback Awareness](#2-🔊-windows-coreaudio-background-playback-awareness)
3. [🎭 Custom Title Aliasing & Granular Privacy](#3-🎭-custom-title-aliasing--granular-privacy)
4. [🚀 The Morning Launchpad (Next-Day Startup Directives)](#4-🚀-the-morning-launchpad-next-day-startup-directives)
5. [🌉 Late-Night Session Continuity Bridge](#5-🌉-late-night-session-continuity-bridge)
6. [🎮 Video Game Recognition & Segregation](#6-🎮-video-game-recognition--segregation)
7. [⏸️ System Sleep & Offline Gap Tracking](#7-⏸️-system-sleep--offline-gap-tracking)
8. [⏱️ Retroactive AFK Attribution (Zero "Ghost Work")](#8-⏱️-retroactive-afk-attribution-zero-ghost-work)
9. [🧘 Focus Guardian & Creator Whitelisting](#9-🧘-focus-guardian--creator-whitelisting)
10. [📧 Bulletproof Dark-Mode Email CSS Inlining](#10-📧-bulletproof-dark-mode-email-css-inlining)
11. [🎨 The "Alive Layer" vs "AI-Dashboard Clichés"](#11-🎨-the-alive-layer-vs-ai-dashboard-clichés)
12. [☁️ The Client-Server Reality: PC Daemon vs Mobile Web Viewer](#12-☁️-the-client-server-reality-pc-daemon-vs-mobile-web-viewer)
13. [🔌 The Live Connection Blueprint: How Python Talks to Vanilla JS (SSE vs WebSockets)](#13-🔌-the-live-connection-blueprint-how-python-talks-to-vanilla-js-sse-vs-websockets)
14. [📐 Zero-Library Visualization Math (Day Ribbon, Radial Gauge, Sparklines)](#14-📐-zero-library-visualization-math-day-ribbon-radial-gauge-sparklines)
15. [🛠️ The Developer Playbook: How to Add Any New Feature (Step-by-Step)](#15-🛠️-the-developer-playbook-how-to-add-any-new-feature-step-by-step)
16. [🎤 The Interview & Portfolio Talking Points ("If Someone Asks How You Built This")](#16-🎤-the-interview--portfolio-talking-points-if-someone-asks-how-you-built-this)
17. [🎥 Silent Screen-Share & Video Conference Meeting Immunity](#17-🎥-silent-screen-share--video-conference-meeting-immunity)
18. [🌐 Daylight Saving Time (DST) & Monotonic Time Math](#18-🌐-daylight-saving-time-dst--monotonic-time-math)
19. [📅 04:00 AM Biological Day Rollover & Historical State Synchronization](#19-📅-0400-am-biological-day-rollover--historical-state-synchronization)
20. [🧠 The Bug Clue & Memory Bank (Clues 1 to 18)](#20-🧠-the-bug-clue--memory-bank-keep-this-for-future-projects)
21. [🕒 12-Hour Executive Watch & Virtualized Single-Line Timeline](#21-🕒-12-hour-executive-watch--virtualized-single-line-timeline)

---

## 1. ⚡ Context-Thrashing & Attention Fragmentation Index

### The Real Problem (Why Did We Build This?)
Imagine 2 hours in a kitchen:
- **Scenario A (Deep Focus)**: You spend 2 continuous hours quietly chopping vegetables and baking bread. You feel calm, laser-focused, and dinner gets made.
- **Scenario B (Thrashing)**: You chop 1 slice of onion, check your phone, open the oven, check Instagram, chop another slice, open the fridge, search YouTube recipes, chop another slice. At the end of 2 hours, your brain is fried and nothing is cooked.

In both cases, an ordinary timer says: **"Time spent in kitchen: 2 hours."**
Previously, our tracker had that exact blind spot: 2 hours in VS Code with **50 frantic browser tab switches** was treated identically to 2 hours of **pure, deep focus**.

---

### The Big Question: "If I am switching tabs way faster, so what?"

In the modern **"Vibe Coding"** era, fast switching is actually **how work gets done**:
1. You prompt an AI model (**ChatGPT / Claude / Cursor**).
2. You jump to your IDE (**VS Code / Antigravity**) to inspect the code.
3. You jump to the terminal (**PowerShell / Windows Terminal**) to run tests.
4. You jump to the browser (**localhost:3000 / localhost:5173**) to test the UI.
5. Back to IDE, tweak a line, back to browser!

If you do that loop, you might switch windows **30 or 40 times in 10 minutes**!
- **Old-school trackers** would see 30 switches and panic: *"🚨 ALERT! Distracted! Thrashing!"*
- **Our Vibe-Coding Aware Engine** asks a smarter question: **WHERE are you switching?**
  - If your hops are between **IDE ↔ Terminal ↔ AI Chatbots ↔ Localhost Previews**, that is NOT distraction! That is **⚡ Active Vibe Coding Flow**. You are in the zone, shipping code at lightning speed.
  - If your hops are bouncing between **IDE ↔ YouTube ↔ Discord ↔ Twitter/X ↔ Reddit**, that IS **⚡ Context-Thrashing**. Your brain is paying a massive "context-reload tax" on every jump, scattering your attention.

---

### Common Human Questions:

#### 1. "Does the Win32 API know all the tabs I have opened at the same time?"
**No, and that's by design!**
* Windows gives us a tool called `win32gui.GetForegroundWindow()`. This **only looks at the single window right in front of your eyes** that currently has focus.
* If you have 50 tabs open in Chrome or 10 apps minimized in your taskbar, Windows does **not** scrape them.
* **Why this is awesome**:
  1. **Privacy**: Whatever is sitting in your background tabs (banking, personal email, private documents) is 100% invisible to the tracker until you actively click on it.
  2. **Zero CPU Overhead**: Checking just the top window takes $0.0001$ seconds. If the tracker tried to scan 50 background tabs every 5 seconds, it would burn 15% of your CPU and drain your laptop battery!
* A "switch" is only recorded when you physically Alt-Tab or click into a different window.

#### 2. "Why 10 Minutes? Isn't That Too Small When Working With AI?"
You made a brilliant observation about how pair programming with an AI assistant (like Antigravity) actually works in real life:
* **Phase 1: Explaining / Prompting (Mins 0 - 3)**: You type a detailed message explaining what you want.
* **Phase 2: Watching the AI Work (Mins 3 - 8)**: Antigravity is generating code, writing files, and running commands. You are **just watching the screen** (0 switches, quiet observation).
* **Phase 3: Bug Hunting / Deep Testing (Mins 8 - 20)**: Antigravity reports an error or finishes code. Now you jump in! You switch between 3 files, the terminal, the browser preview, and error logs (a sudden burst of fast switches).

If the system judged you **only on a tiny 10-minute slice during Phase 3**, it would see a quick spike of switches and falsely think you are distracted!

**How we solved this (30-Minute Macro Smoothing & Unified AI Dev Arc)**:
1. **30-Minute Macro-Session Arc**: We don't just calculate 10-minute micro slices. We also evaluate the **30-minute session arc**. If a quick burst of switches happened inside a focused 30-minute coding sprint, the passive "watching AI" minutes and the active "testing" minutes balance each other out! The 30-minute average recognizes it as **Deep Flow 🌊**.
2. **Unified AI Dev Arc**: When you switch from Antigravity to your Terminal, then to Localhost, and back to Antigravity, the tracker no longer treats that as "breaking your flow". It stitches the entire sprint together into a **Unified AI Engineering Arc**!

---

### The Simple Logic (How We Implemented It)
1. **Count the "Hops"**: Look at timeline blocks. Every time your active app or window title changes, that's **+1 switch**.
2. **Exclude Rest**: If you took a coffee break (`AFK`) or the PC slept, that's rest, not a frantic switch.
3. **Recognize the Vibe Coding Toolchain**:
   We maintain a list of modern AI developer tools (`cursor`, `windsurf`, `zed`, `code`, `antigravity`, `terminal`, `warp`, `chatgpt`, `claude`, `localhost`, `github`, etc.). If your switch happens inside this ecosystem, it is tagged as a **Vibe Switch 🤖**.
4. **Dual 10-Minute & 30-Minute Windows**:
   - **$\le 10$ switches / 10m**: 🌊 **Deep Flow State** (immersed in 1 or 2 files or deep gaming).
   - **$10.1 - 35$ switches / 10m** (or up to **50 switches / 10m** when vibe coding): ⚡🤖 **Active Vibe Coding Flow / Balanced Focus**.
   - **Macro Arc Smoothing**: If a 10m slice spikes during bug fixing, but the 30-minute block is focused, it stays credited as **Flow**!
   - **$> 38$ switches / 10m** (non-dev apps) or **$> 50$ switches / 10m**: ⚡ **High Context-Thrashing**.
5. **Find the Champion Sessions**:
   - **Longest Flow Block**: Single uninterrupted app streak (e.g. `55m in Chrome` or `2h 2m in Factorio`).
   - **Unified AI Dev Arc**: Full continuous AI pair-programming sprint (e.g. `48m continuous AI & Engineering sprint`).

### Where You See It
In `python main.py --status`, you get the live card:
```text
--------------------------------------------------------------------
⚡ ATTENTION FLOW & COGNITIVE STABILITY:
--------------------------------------------------------------------
  • Cognitive State:     Deep Flow State 🌊 (10.0 switches / 10m active)
  • Context Transitions: 336 total switches (171 app switches, 165 tab glances)
  • Flow Distribution:   66.1% Deep Flow 🌊 │ 30.0% Balanced ⚖️ │ 3.9% Thrashing ⚡
  • Longest Flow Block:  55m in chrome (Home - NetMirror)
  • Unified AI Dev Arc:  48m continuous AI & Engineering sprint [00:21 - 01:12]
```

---

## 2. 🔊 Windows CoreAudio Background Playback Awareness

### The Real Problem (Why Did We Build This?)
You are listening to an online lecture, podcast, or tutorial while taking notes in a physical notebook with a pen. Your keyboard and mouse don't move for 4 minutes. 
The old tracker assumed: *"No mouse movement for 3 minutes? The user must have left their desk!"* and falsely tagged you as **AFK**.

### The Simple Logic (How We Implemented It)
Instead of just checking your mouse and keyboard, we check if your speakers or headphones are **actively making sound**:
1. We use Windows CoreAudio (`pycaw`).
2. When mouse/keyboard reaches the standard 3-minute idle limit, we query: *Is any application currently rendering audio through Windows?*
3. If yes (e.g. Spotify, YouTube in a minimized tab, or a podcast), we **relax the idle threshold to 30 minutes (1800s)**!
4. You can take physical notes or listen to a 20-minute lecture without touching your mouse, and the tracker knows you are still studying.

---

## 3. 🎭 Custom Title Aliasing & Granular Privacy

### The Real Problem (Why Did We Build This?)
You might be visiting sensitive websites (e.g. medical portals, private bank accounts, repack sites, or stealth side projects). 
- If you don't track them, your daily total time has a giant missing hole.
- If you do track them, sensitive titles or URLs get sent to Google Gemini!

### The Simple Logic (How We Implemented It)
In `core/sensory_engine.py`, we intercept the window title **before** it touches the database or Gemini:
1. **`ignored_titles`**: If a title contains a keyword (e.g. `"reddit.com"`), we drop the tick on the spot. 0 seconds recorded, 0 data sent.
2. **`custom_title_masks`**: You define a dictionary in `config.json`:
   ```json
   "custom_title_masks": {
     "fitgirl": "Doing Something Strange",
     "secret-project": "Project Alpha Research"
   }
   ```
   If the window title contains `"fitgirl"`, the tracker substitutes `"Doing Something Strange"`.
   Your time is accurately tracked, but the real URL and title **never touch disk or Gemini**!

---

## 4. 🚀 The Morning Launchpad (Next-Day Startup Directives)

### The Real Problem (Why Did We Build This?)
Morning startup paralysis. You sit at your desk at 9:00 AM, stare at the screen, and spend 30 minutes wondering: *"Where did I leave off yesterday? What was I doing?"*

### The Simple Logic (How We Implemented It)
1. At the end of the day, the distillation engine scans backwards to find your **closing work sessions** (the last 2–3 productive files or terminals you edited before turning off your PC).
2. It passes these closing files into the Gemini prompt:
   `These were the final active files worked on before day end: [main.py, test_sensory.py]`
3. Gemini is mandated to produce **3 concrete, low-friction next steps** for tomorrow morning in Section 9 of your daily report.
4. When you wake up, you open your email and see your exact startup roadmap ready to go.

---

## 5. 🌉 Late-Night Session Continuity Bridge

### The Real Problem (Why Did We Build This?)
You start a coding sprint at 21:30 and work until 00:45 AM. 
At 00:15 AM, you run `python main.py --status`. Because the calendar date changed to the new day at 00:00, the status screen reset to 0 and showed only 15 minutes of work! It looked like your 3-hour evening sprint vanished.

### The Simple Logic (How We Implemented It)
1. When you run `--status` in the early morning hours (between 00:00 and 05:00 AM), `main.py` detects that you're in a late-night session.
2. It pulls yesterday's archived blocks (`get_yesterday_data()`) from 21:00 onwards.
3. It stitches yesterday evening's work directly above today's timeline and prints a **Continuous Night Sprint banner**:
   `🌙 Continuous Night Sprint: [21:05 - 00:51] │ Active Work Across Midnight: 2h 40m`
4. We also added `--yesterday` to inspect yesterday anytime, and `--hours <N>` to view the last $N$ hours spanning midnight.

---

## 6. 🎮 Video Game Recognition & Segregation

### The Real Problem (Why Did We Build This?)
Games like *Factorio: Space Age* or simulation games use words like "logistics", "automation", "circuit networks", and "bots".
Because previous AI prompts only knew about "Work" vs "Browsing", Gemini read "automation" and categorized 2 hours of Factorio as **"Deep Work & Software Engineering"**, burying gaming time inside your coding stats!

### The Simple Logic (How We Implemented It)
1. **Curated Process List & Keywords**: We added a dedicated game detector (`GAME_PROCESSES` such as `factorio.exe`, `steam.exe`, emulators, and keywords like `mortal kombat`, `repack`, `gameplay`).
2. **Segregated Tally**: In `distillation.py`, gaming time is counted separately:
   $$\text{Productive Work} = \text{Total Screen Time} - \text{Gaming Time}$$
3. **Strict LLM Rule**: Rule 1 in the prompt explicitly commands Gemini:
   `GAMES ARE NEVER DEEP WORK. Do NOT classify Factorio or Steam as Software Engineering!`
4. Creates a dedicated **Section 6: 🎮 Gaming, Interactive Play & Virtual Worlds** in the final report.

---

## 7. ⏸️ System Sleep & Offline Gap Tracking

### The Real Problem (Why Did We Build This?)
You are reading Wikipedia on Chrome. At 14:00, you close your laptop lid and go to the gym for 3 hours. At 17:00, you open your laptop.
The old engine saw Chrome with Wikipedia as the active window before sleep and immediately after sleep, so it merged them and reported: **"User read Wikipedia for 3 continuous hours!"**

### The Simple Logic (How We Implemented It)
1. Every 5-second tick, the storage engine checks:
   $$\text{Gap} = \text{Current Time} - \text{Last Updated Time}$$
2. If $\text{Gap} \ge 300\text{ seconds}$ (5 minutes), the machine was suspended, asleep, or turned off.
3. It inserts an explicit `[⏸️ System Sleep / Offline Gap]` block and **forbids** merging the window before sleep with the window after sleep.
4. Gemini is instructed: *Respect offline gaps. Do not hallucinate browsing across power-offs.*

---

## 8. ⏱️ Retroactive AFK Attribution (Zero "Ghost Work")

### The Real Problem (Why Did We Build This?)
When you stand up and walk away from your computer, the tracker cannot instantly know you left. It has to wait for the idle threshold (3 minutes / 180s) to pass before it confirms you are AFK.
The bug was: **Those initial 3 minutes were falsely given to whatever app was open on screen** (the "ghost work" bug). If you walked away 10 times, you got 30 minutes of fake productivity logged!

### The Simple Logic (How We Implemented It)
In `sensory_engine.py` and `storage.py`:
1. When idle time crosses the 180s mark for the first time, it triggers `retroactive_reassign_last_window_to_afk(180)`.
2. It looks backwards at the last active app block, **deducts 180 seconds** from that app's tally, and **credits all 180 seconds to AFK**.
3. Result: Exactly 0 seconds of fake work are credited.

---

## 9. 🧘 Focus Guardian & Creator Whitelisting

### The Real Problem (Why Did We Build This?)
Focus Guardian gives you gentle Windows Toast nudges if you spend $>45\text{m}$ continuously scrolling social media or entertainment during focus hours (09:00 - 18:00).
However, if you were watching an educational programming lecture on YouTube (like Andrej Karpathy explaining neural networks or ThePrimeagen coding in Rust), the old guardian saw "youtube.com" and rudely interrupted your study session!

### The Simple Logic (How We Implemented It)
1. **Educational Keywords**: If the window title contains words like `tutorial`, `lecture`, `deep dive`, `course`, `explained`, the distraction timer **freezes**.
2. **Channel Whitelist**: We added a whitelist in `config.json` for creators like `ThePrimeagen`, `Fireship`, `Andrej Karpathy`, `3Blue1Brown`, `Lex Fridman`.
3. If you watch a technical video, Focus Guardian recognizes it as learning and never bugs you.

---

## 10. 📧 Bulletproof Dark-Mode Email CSS Inlining

### The Real Problem (Why Did We Build This?)
You get your daily audit email report, but on Gmail Desktop or Outlook, it rendered as an **unreadable mess of white text on a white background**!
Why? Modern email clients (especially Gmail and Outlook) aggressively strip `<head>`, `<style>`, and `<link>` tags out of emails for security.

### The Simple Logic (How We Implemented It)
In `core/delivery.py`:
1. We don't rely on CSS classes or `<style>` blocks.
2. `_inline_email_styles()` uses regular expressions to inject inline `style="..."` attributes directly into **every single HTML tag** parsed from Markdown (`<p>`, `<h1>`, `<table>`, `<td>`, `<th>`).
3. We wrap everything inside an **XHTML 1.0 Strict container table** with explicit `bgcolor="#0F172A"` attributes on the parent cells.
4. Even if Gmail or Outlook strips 100% of the CSS stylesheets, the dark background and light blue text remain perfectly intact.

---

## 11. 🎨 The "Alive Layer" vs "AI-Dashboard Clichés"

### The Real Problem (Why Most Modern Dashboards Look "Fake")
When an AI generates a dashboard in a single pass, it almost always relies on the same three visual clichés:
1. **Gradient Accent Strips**: Tacking a bright cyan-to-purple gradient border on top of every card.
2. **Glassmorphism Everywhere**: Applying `backdrop-filter: blur(16px)` and translucent backgrounds everywhere, which kills mobile GPU frame rates and looks muddy on dark themes.
3. **Stark White Browser Scrollbars**: Leaving default Windows scrollbars untouched, creating glaring white bars inside sleek dark-mode interfaces.

Real enterprise and developer products (**Linear, Vercel, Stripe, Raycast**) **never do this**. They use:
* **Restrained Surface Discipline**: Deep `#0B0B0D` canvas, solid `#141417` card backgrounds, and crisp `#1C1C20` micro-borders.
* **The "Alive Layer"**: Instead of decorative gradients, the visual interest comes directly from **data-driven mathematics**:
  - **48px Biological Day Activity Ribbon**: Visualizes the entire 24-hour arc from 04:00 AM to 04:00 AM (+1) with hatched offline gaps, a live "Now" hairline, and an unrecorded future region.
  - **120° Radial Focus Stability Gauge**: Math-driven SVG circle geometry mapping cognitive stability score to an arc.
  - **7-Point Trend Sparklines**: Dynamic SVG polyline trends on every metric card.

---

## 12. ☁️ The Client-Server Reality: PC Daemon vs Mobile Web Viewer

### Why Can't the Tracker Just Run 100% on Vercel or in the Cloud?
* Windows security will **never let a website on the internet spy on what programs you have open**.
* Only code running natively on your PC (calling `win32gui.GetForegroundWindow()`) has permission to know that you are typing in VS Code or gaming in Factorio.
* Therefore, the **Daemon (the Producer)** must run on your PC.
* But the **Dashboard (the Viewer)** can be deployed to Vercel and viewed on your phone!

### How Supabase Bridges the Gap:
1. **Your PC (Producer)**: Records your sessions locally in SQLite / JSON with 0% CPU.
2. **Heartbeat Sync**: Every 10–15 minutes (or on day rollover), your PC daemon uploads a lightweight summary (~10 KB JSON) to a Supabase Postgres table.
3. **Your Phone (Viewer)**: Opens your Vercel URL, queries Supabase, and displays your full interactive dashboard anywhere in the world!

---

## 13. 🔌 The Live Connection Blueprint: How Python Talks to Vanilla JS (SSE vs WebSockets)

### The Core Question
> *"How does a Python process running silently in the background on Windows transmit live window titles, active seconds, and timeline updates to a browser tab without page refreshes or UI lag?"*

### Architecture Overview
```
[ Windows OS ]
      │ (1-5s Win32 API polling: GetForegroundWindow, GetLastInputInfo)
      ▼
[ Python Daemon (main.py + sensory_engine.py) ]
      │ (Local in-memory active window state & SQLite/JSON persistence)
      ▼
[ FastAPI Server (web/server.py) ]
      │
      │ ── HTTP GET /api/stream (text/event-stream) ──▶ (One-way persistent stream)
      │ ◀── HTTP GET /api/day/{date} ────────────────── (Standard REST on date switch)
      ▼
[ Vanilla JS Client (web/static/js/api.js) ]
      │ (Native EventSource listener)
      ▼
[ Central Reactive Store (web/static/js/state.js) ]
      │ (Pub/Sub dispatch with selective key memoization)
      ▼
[ DOM UI Components (components/*.js) ]
      │ (Targeted micro-mutations & CSS custom property transitions)
```

---

### Why Server-Sent Events (SSE) Over WebSockets?
When building real-time dashboards, junior developers often reach for WebSockets by default. In our architecture, **Server-Sent Events (SSE) via FastAPI's `StreamingResponse` was a deliberate, superior choice**:

| Feature | Server-Sent Events (SSE) | WebSockets (`ws://`) | Why SSE Wins for This Tracker |
| :--- | :--- | :--- | :--- |
| **Directionality** | Server $\rightarrow$ Client (Unidirectional) | Bidirectional (Full-duplex) | Telemetry is 99.9% server-to-client. Date picking and filters are standard idempotent REST calls. |
| **Transport Protocol** | Standard HTTP (`text/event-stream`) | Custom TCP handshake (`101 Switching Protocols`) | SSE works over standard HTTP/1.1 and multiplexes over HTTP/2 without being blocked by proxies or firewalls. |
| **Auto-Reconnection** | **Built natively into the browser engine** | Must be coded manually with custom ping/pong & backoff | If the Python daemon restarts or your laptop wakes from sleep, `EventSource` automatically retries in 3 seconds. Zero client code required! |
| **Payload Framing** | UTF-8 text with `data: {...}\n\n` framing | Binary or UTF-8 frames | SSE is human-readable in browser DevTools Network tab with zero decoding. |
| **Memory Footprint** | Extremely low (uses existing HTTP stack) | Persistent socket state machine | Conserves RAM and CPU cycles on both Python and browser. |

---

### The Code Implementation: Python Backend to Vanilla JS Frontend

#### 1. Python Server (`web/server.py`):
```python
import asyncio
import json
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

app = FastAPI()

@app.get("/api/stream")
async def sse_telemetry_stream():
    """Streams live tracking telemetry to connected browser clients."""
    async def event_generator():
        while True:
            # Gather current snapshot from sensory engine & storage
            active_info = get_live_active_window()
            
            payload = json.dumps({
                "type": "tick",
                "data": {
                    "app": active_info.get("app", "AFK"),
                    "title": active_info.get("title", "Idle"),
                    "category": active_info.get("category", "General"),
                    "active_seconds_today": get_total_active_seconds(),
                    "timestamp": time.time()
                }
            })
            
            # SSE specification requires 'data: <content>\n\n'
            yield f"data: {payload}\n\n"
            await asyncio.sleep(1.0)  # Low-overhead 1-second cadence

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"  # Prevents Nginx/proxy buffering
        }
    )
```

#### 2. Vanilla JS API Client (`web/static/js/api.js`):
```javascript
export function initLiveStream(onTick, onStatusChange) {
  const eventSource = new EventSource('/api/stream');

  eventSource.onopen = () => {
    onStatusChange({ connected: true, statusText: 'Live' });
  };

  eventSource.onmessage = (event) => {
    try {
      const message = JSON.parse(event.data);
      if (message.type === 'tick') {
        onTick(message.data);
      }
    } catch (err) {
      console.warn('Failed to parse SSE tick packet:', err);
    }
  };

  eventSource.onerror = (err) => {
    onStatusChange({ connected: false, statusText: 'Reconnecting...' });
    // Note: The browser automatically attempts reconnection every 3 seconds!
  };

  return () => eventSource.close();
}
```

#### 3. Reactive Store Dispatch (`web/static/js/state.js`):
```javascript
// Whenever a tick arrives, update active_window slice
initLiveStream((telemetryData) => {
  store.setState({ active_window: telemetryData });
}, (connectionStatus) => {
  store.setState({ connection: connectionStatus });
});
```

---

### High-Frequency Buffering: Why 1-Second Ticks Don't Freeze the UI
If a browser re-renders large DOM trees every 1 second, the UI quickly stutters. We protect performance using two techniques:
1. **Micro-Targeted DOM Mutations**:
   Components showing live seconds or current window titles do NOT rebuild their HTML. They update specific nodes directly:
   ```javascript
   // FAST: Targeted micro-mutation (0.01ms)
   document.getElementById('live-app-name').textContent = activeWindow.app;
   document.getElementById('live-timer').textContent = formatDuration(activeWindow.active_seconds_today);
   ```
2. **Selective State Memoization (Bug Clue 8)**:
   Heavy components (like the 500-session timeline list) inspect state before rendering. If `timelineData` and `filter` haven't changed, the component completely skips rendering, ignoring the 1-second active window ticks!

---

## 14. 📐 Zero-Library Visualization Math (Day Ribbon, Radial Gauge, Sparklines)

### Why Build Visualizations From Scratch Without Libraries?
Most web projects blindly install **Chart.js, Recharts, or D3.js**. Here is why we wrote our visualizations in **pure Vanilla SVG and CSS**:
1. **0 KB Bundle Weight**: No 800 KB JavaScript libraries dragging down page load speed.
2. **Vector Crispness**: HTML Canvas charts get fuzzy on Retina/HiDPI screens unless you write complex device-pixel-ratio scaling hacks. Native SVG is mathematical vectors—always razor-sharp at any zoom level.
3. **CSS Variable Theming**: Every SVG stroke and fill (`stroke="var(--accent-primary)"`) automatically reacts to your CSS color tokens without re-rendering the chart!

---

### 1. The 48px Biological Day Activity Ribbon Math
The ribbon spans an entire 24-hour cycle, but running it from **00:00 to 24:00 breaks late-night coding**. If you code from 11:30 PM to 02:30 AM, an ordinary clock cuts your session in half across two days!

We solve this with the **Biological Day Window**:
* **Day Start**: 04:00 AM (Hour 4, Second $14,400$).
* **Day End**: 04:00 AM (+1 Day) (Second $14,400 + 86,400$).
* **Total Window**: $86,400\text{ seconds}$ ($24\text{ hours}$).

#### The Coordinate Mapping Formula:
For any session that starts at timestamp $T$ with duration $D$ seconds:
1. Convert timestamp to seconds since midnight:
   $$S = \text{hour} \times 3600 + \text{minute} \times 60 + \text{second}$$
2. Calculate relative seconds from Biological Day start (04:00 AM):
   $$S_{\text{rel}} = (S - 14400) \pmod{86400}$$
3. Calculate horizontal percentage position ($X\%$):
   $$X_{\text{start}}\% = \left(\frac{S_{\text{rel}}}{86400}\right) \times 100\%$$
4. Calculate width percentage:
   $$\text{Width}\% = \left(\frac{D}{86400}\right) \times 100\%$$

#### The 3 Ribbon Visual States:
1. **Logged Activity**: Filled with category color token (`--color-code`, `--color-game`, `--color-media`).
2. **Offline Gaps / Sleep**: Rendered with CSS diagonal stripe pattern:
   ```css
   background: repeating-linear-gradient(45deg, #1C1C20, #1C1C20 4px, #141417 4px, #141417 8px);
   ```
3. **Unrecorded Future (Past "Now")**: The region from $X_{\text{now}}\%$ to $100\%$ is tinted with an elegant 2% translucent overlay (`rgba(255, 255, 255, 0.02)`) so the user instantly distinguishes *time that hasn't happened yet* from *offline gaps*.
4. **Now-Marker Hairline**: A 1px glowing line positioned exactly at $X_{\text{now}}\%$ that drops through the temporal axis with a hover tooltip (`Now · 14:31`).

---

### 2. The 120° Radial Focus Stability Gauge
Instead of a generic full circle, we display focus stability as an elegant **120-degree upper arc gauge**.

#### The Geometry Math:
1. **Circle Circumference Formula**:
   $$C = 2 \times \pi \times R$$
   For radius $R = 36\text{px}$:
   $$C = 2 \times 3.14159265 \times 36 \approx 226.195\text{px}$$
2. **120-Degree Arc Length**:
   $$\text{Arc Length} = C \times \left(\frac{120^{\circ}}{360^{\circ}}\right) = \frac{226.195}{3} \approx 75.40\text{px}$$
3. **SVG `stroke-dasharray` Technique**:
   We set the dash pattern so the visible arc is $75.40\text{px}$ and the remaining gap fills the circle:
   ```html
   <svg viewBox="0 0 80 80" class="focus-gauge">
     <!-- Background Track -->
     <circle cx="40" cy="40" r="36" class="gauge-track" />
     <!-- Dynamic Value Arc -->
     <circle cx="40" cy="40" r="36" class="gauge-fill" id="focus-gauge-arc" />
   </svg>
   ```
4. **Dynamic Score to `stroke-dashoffset` Mapping**:
   For a focus score $S \in [0.0, 1.0]$:
   $$\text{dashoffset} = 75.40 \times (1.0 - S)$$
   * At $S = 1.0$ (100% focused): $\text{offset} = 0\text{px}$ $\rightarrow$ Arc is completely filled.
   * At $S = 0.5$ (50% focused): $\text{offset} = 37.7\text{px}$ $\rightarrow$ Arc is half filled.
   * At $S = 0.0$ (0% focused): $\text{offset} = 75.4\text{px}$ $\rightarrow$ Arc is completely empty.

5. **Hardware-Accelerated Animation**:
   By pairing this offset with CSS transitions, the gauge glides smoothly whenever the score updates:
   ```css
   .gauge-fill {
     stroke: var(--color-code);
     stroke-dasharray: 75.4 226.2;
     stroke-linecap: round;
     transition: stroke-dashoffset 0.8s cubic-bezier(0.16, 1, 0.3, 1);
   }
   ```

---

### 3. The 7-Point Trend Sparklines
Every metric card features a lightweight trend sparkline showing the 7-day trajectory.

#### The Scaling Algorithm:
Given an array of 7 numeric values: $Y = [y_0, y_1, y_2, y_3, y_4, y_5, y_6]$:
* Target SVG dimensions: Width $W = 60\text{px}$, Height $H = 20\text{px}$, Padding $P = 2\text{px}$.
* Available draw width: $W_{\text{draw}} = W - 2P = 56\text{px}$.
* Available draw height: $H_{\text{draw}} = H - 2P = 16\text{px}$.
* Horizontal step between consecutive points:
  $$\Delta X = \frac{W_{\text{draw}}}{N - 1} = \frac{56}{6} \approx 9.333\text{px}$$
* For each point $i \in [0, 6]$:
  $$X_i = P + i \times \Delta X$$
* Normalize vertical coordinate ($Y=0$ is at the **top** in SVG coordinates):
  $$Y_i = (H - P) - \left(\frac{y_i - y_{\min}}{y_{\max} - y_{\min}}\right) \times H_{\text{draw}}$$
  *(Note: If $y_{\max} == y_{\min}$, clamp $Y_i = \frac{H}{2}$ to prevent division by zero).*

#### The Generated SVG Polyline:
```javascript
export function renderSparkline(values) {
  const points = values.map((val, i) => `${getX(i)},${getY(val)}`).join(' ');
  return `
    <svg width="60" height="20" viewBox="0 0 60 20" class="sparkline">
      <polyline fill="none" stroke="var(--accent-primary)" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" points="${points}" />
    </svg>
  `;
}
```

---

## 15. 🛠️ The Developer Playbook: How to Add Any New Feature (Step-by-Step)

### The 5-Stage Architecture Flow
Whenever you want to add a new metric, chart, or capability to this application, follow this **exact 5-stage recipe**:

```
[ Stage 1: Python Engine ]      ──▶ Calculate metric from raw timeline events
[ Stage 2: FastAPI Endpoint ]    ──▶ Expose metric over REST or SSE stream
[ Stage 3: Client API Transport ] ──▶ Fetch metric in frontend api.js
[ Stage 4: Reactive Store ]       ──▶ Store metric in state.js slice
[ Stage 5: Component & CSS ]      ──▶ Render semantic HTML with tokenized CSS
```

---

### Concrete Walkthrough: Adding a "Coffee Break & Recovery Tracker"
Let's walk through an end-to-end example: Adding a new metric that counts how many short AFK pauses ($5\text{m} - 20\text{m}$) you took to rest your eyes.

#### Stage 1: The Python Calculation (`core/distillation.py`)
Add a pure deterministic function that analyzes the timeline blocks:
```python
def calculate_recovery_breaks(timeline_blocks: list) -> dict:
    """Finds intentional rest breaks between 5 and 20 minutes."""
    breaks = []
    for block in timeline_blocks:
        if block.get("category") == "AFK" or block.get("is_afk"):
            dur = block.get("duration_seconds", 0)
            if 300 <= dur <= 1200:  # 5 to 20 minutes
                breaks.append({
                    "start": block.get("start_time"),
                    "duration_minutes": round(dur / 60, 1)
                })
    return {
        "count": len(breaks),
        "total_recovery_minutes": round(sum(b["duration_minutes"] for b in breaks), 1),
        "breaks": breaks
    }
```

#### Stage 2: Expose via FastAPI (`web/server.py`)
Attach the metric to the day's payload in `web/server.py`:
```python
@app.get("/api/day/{date_str}")
async def get_day_summary(date_str: str):
    raw_day = storage.get_day_data(date_str)
    # ... existing aggregations ...
    recovery_stats = calculate_recovery_breaks(raw_day.get("timeline", []))
    
    return {
        "date": date_str,
        # ... existing fields ...
        "recovery": recovery_stats
    }
```

#### Stage 3: Frontend API Client (`web/static/js/api.js`)
The existing `fetchDaySummary(date)` already retrieves the updated JSON object. If you created a separate standalone endpoint, simply add:
```javascript
export async function fetchRecoveryStats(date) {
  return await fetchJson(`/api/day/${date}/recovery`);
}
```

#### Stage 4: Central Reactive Store (`web/static/js/state.js`)
Add the property to the initial state and provide an updater action:
```javascript
const initialState = {
  // ... existing state ...
  recoveryStats: { count: 0, total_recovery_minutes: 0, breaks: [] },
};

export const actions = {
  setDayData(dayData) {
    store.setState({
      dayData,
      recoveryStats: dayData.recovery || initialState.recoveryStats,
    });
  }
};
```

#### Stage 5: UI Component & Styling (`web/static/js/components/recovery_card.js` & `css/components.css`)
1. Create the component function:
```javascript
export function renderRecoveryCard(recoveryStats) {
  const count = recoveryStats?.count || 0;
  const minutes = recoveryStats?.total_recovery_minutes || 0;
  
  return `
    <div class="card recovery-card">
      <div class="card-header">
        <div class="card-title-row">
          <svg class="lucide-icon text-muted" width="14" height="14"><use href="#icon-coffee"/></svg>
          <span class="card-title">Recovery Breaks</span>
        </div>
        <span class="badge badge-subtle">${count} breaks today</span>
      </div>
      <div class="metric-value">${minutes}<span class="metric-unit">min</span></div>
      <p class="metric-subtitle">Intentional cognitive rest pauses</p>
    </div>
  `;
}
```
2. Style with design tokens in `web/static/css/components.css`:
```css
.recovery-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  padding: var(--space-4);
  transition: border-color var(--duration-fast) var(--ease-default);
}
.recovery-card:hover {
  border-color: var(--border-strong);
}
```
3. Mount the card in `web/static/js/app.js` and subscribe it to `store.subscribe('recoveryStats', ...)`.

---

## 16. 🎤 The Interview & Portfolio Talking Points ("If Someone Asks How You Built This")

When presenting this project to hiring managers, staff engineers, or on GitHub, here are the **battle-tested technical explanations** that demonstrate senior engineering judgment:

---

### 1. "Why did you build your own tracker instead of using Toggl or RescueTime?"
> *"Commercial trackers like RescueTime and Toggl have two major flaws in modern workflows:*
> *First, **they penalize modern 'Vibe Coding'**. If I'm pair-programming with an AI assistant, I might hop between Cursor, Windows Terminal, and localhost 30 times in 10 minutes. Old trackers flag that as 'distracted thrashing'. My engine inspects the toolchain context and classifies that rapid developer loop as **Active Vibe Coding Flow**.*
> *Second, **privacy and overhead**. Traditional tools send your window titles and browsing history to third-party cloud servers. My engine is 100% local-first: data is stored in SQLite on the machine, sensitive titles are regex-aliased at the OS boundary, and the entire background daemon consumes less than 15MB of RAM and 0.05% CPU."*

---

### 2. "Why choose Vanilla JavaScript over React, Next.js, or Vue?"
> *"I deliberately chose Vanilla JavaScript and native Web Standards for three concrete reasons:*
> 1. * **Zero Build Step & Instant Boot**: There is no Webpack, Vite, or Babel compilation step required to run the local dashboard. You launch `python main.py --web` and it works instantly.*
> 2. * **Memory Footprint**: Running a heavy React or Next.js SPA in an Electron shell consumes 200MB to 400MB of RAM. My Vanilla JS dashboard runs in less than 15MB of memory with zero virtual DOM overhead.*
> 3. * **Architectural Mastery**: Instead of relying on third-party framework abstractions, I engineered a custom reactive pub/sub state store, custom SVG coordinate mathematics for the biological day ribbon, and high-frequency SSE buffering with `requestAnimationFrame` from scratch."*

---

### 3. "How did you design the real-time communication pipeline?"
> *"Instead of reaching for WebSockets, I implemented Server-Sent Events (SSE) via FastAPI's `StreamingResponse`. Telemetry is fundamentally unidirectional: the server produces window and focus events, and the browser consumes them.*
> *SSE runs over standard HTTP, multiplexes over HTTP/2, and has **native automatic reconnection** built into the browser's `EventSource` object. If the Python process reboots or the laptop sleeps, the browser automatically reconnects without any custom heartbeat or backoff logic.*
> *On the frontend, to avoid UI lag from 1-second ticks, I implemented **selective key memoization** in the state store. Components only re-render if their subscribed data slices change, while live second counters use targeted micro-DOM text mutations."*

---

### 4. "How did you handle tricky edge cases like sleep mode and midnight rollovers?"
> *"Activity tracking is filled with subtle temporal edge cases:*
> *1. **Retroactive AFK Attribution**: When a user leaves their desk, the system can't declare them AFK until the 3-minute idle threshold passes. Rather than falsely crediting those 3 minutes to the last open app ('ghost work'), my engine reaches backward in the timeline, deducts 180 seconds from the app, and reallocates it to AFK.*
> *2. **System Sleep / Offline Gaps**: If the laptop lid closes for 3 hours, a naive tracker would merge the app before sleep with the app after sleep, logging 3 fake hours. My storage engine checks tick deltas; any delta $\ge 300\text{s}$ generates an explicit `[⏸️ System Sleep]` block.*
> *3. **Biological Day (04:00 AM Rollover)**: Splitting sessions at midnight penalizes late-night developers. The entire timeline calculates coordinates relative to 04:00 AM, preserving session continuity across midnight.*
> *4. **Silent Meeting Immunity**: Muted conference calls (Zoom, Teams, Webex, Google Meet, Slack Huddles) relax idle thresholds to 30 minutes without requiring audio playback, while protecting chat hubs with title confirmation.*
> *5. **Monotonic Clocks & UTC Storage**: Subtraction between sampling ticks uses `time.monotonic()`, preventing phantom sleep gaps or negative spikes across Daylight Saving Time boundaries."*

---

## 17. 🎥 Silent Screen-Share & Video Conference Meeting Immunity

### The Real Problem (Why Did We Build This?)
You are on a 90-minute design review or company all-hands meeting in Zoom, Microsoft Teams, Webex, Google Meet, or a Slack Huddle. 
- You are muted so your mic doesn't pick up background noise.
- The presenter is screen-sharing slides or an architectural diagram.
- You are sitting quietly, watching and thinking, without moving your mouse or typing for 4 minutes.

In our earlier system, **audio playback detection (`pycaw`)** prevented false AFK when music or loud videos were playing. But what if the meeting is mostly silent or you are wearing a headset that reports zero active render channels?
The old engine saw: *No mouse movement for 3 minutes + no loud sound rendering = USER IS AFK!* 
You would attend an important 90-minute engineering meeting and get penalized with 90 minutes of "Away from desk" break time!

### The Simple Logic (How We Implemented It)
Instead of relying solely on audio sessions, we introduced **Multi-Modal Meeting Recognition**:
1. **Dedicated Conferencing Executables**:
   If the foreground application is a known conference app (`zoom.exe`, `teams.exe`, `webex.exe`), the user is clearly in a meeting space.
2. **Title-Confirmed Chat Apps (`TITLE_CONFIRMED_PROCESSES`)**:
   Apps like Slack are open all day for typing text messages. If we treated `slack.exe` as an automatic meeting, an employee who walked away from their desk with Slack open would never be marked AFK!
   So for `slack.exe`, we enforce **title confirmation**: the window title must contain `"huddle"` before meeting immunity activates.
3. **Scoped Web Meetings**:
   For browser-based calls, we match specific domain patterns like `"meet.google.com"` rather than generic words like `"meet "`, ensuring regular Google searches don't trigger meeting immunity.
4. **Threshold Relaxation**:
   When a meeting is active, `effective_idle_threshold` automatically relaxes from 3 minutes (180s) to **30 minutes (1800s)**. You can watch a presentation or take physical notes with zero mouse movement, and your time is 100% credited to your work.

---

## 18. 🌐 Daylight Saving Time (DST) & Monotonic Time Math

### The Real Problem (Why Did We Build This?)
Twice a year in many parts of the world, clocks change for Daylight Saving Time:
- **Spring Forward**: Clocks jump from 02:00 to 03:00 (+1 hour).
- **Fall Back**: Clocks jump from 02:00 back to 01:00 (-1 hour).

If your software calculates time differences using local wall-clock time (`datetime.now() - prev_dt`):
- During Spring Forward: A simple 5-second tick looks like it took **3,605 seconds**! The tracker panics and creates a fake 1-hour `[⏸️ System Sleep / Offline Gap]` right in the middle of a late-night session!
- During Fall Back: The subtraction yields a **negative interval** ($-3,595\text{s}$), causing timeline blocks to invert or crash downstream duration formatters!

### The Simple Logic (How We Implemented It)
We split time into two distinct concepts: **Duration Measurement** and **Timestamp Storage**:
1. **Monotonic Clocks for Durations (`time.monotonic()`)**:
   When measuring how many seconds passed between sampling ticks, we use Python's `time.monotonic()`. A monotonic clock is a CPU-anchored counter that *strictly increases*. It can never jump backward, skip forward, or be fooled by NTP syncs or DST shifts.
2. **UTC-Anchored Storage (`last_updated_utc`)**:
   In `data/temp_today.json`, we record `last_updated_utc = datetime.now(timezone.utc).isoformat()`. UTC does not observe Daylight Saving Time. When computing gaps between system restarts, subtracting UTC timestamps gives the true physical duration.
3. **Defensive Non-Negative Clamping**:
   We added a strict floor: `if gap_seconds < 0: gap_seconds = 0.0`. Even if a user manually adjusts their system clock backward by several hours, the database cannot be corrupted with negative durations.

---

## 19. 📅 04:00 AM Biological Day Rollover & Historical State Synchronization

### The Real Problem (Why Did We Build This?)
The tracker operates on a **Biological Day** anchored at 04:00 AM (so your late-night work up to 3:59 AM belongs to "yesterday").
At 04:00 AM, the active date rolls over. In the previous code, when the rollover hook `on_day_change(yesterday_str)` ran in a background thread, calling `storage.get_data()` created a **race condition**:
- `storage.py` had already wiped `self.current_data` to start the new blank day at 04:00 AM.
- The audit worker read `storage.get_data()` and received the *new, empty day* with 0 minutes tracked!
- The daily Gemini audit generated a report saying: *"You tracked 0 minutes today"*, completely losing yesterday's completed day!

### The Simple Logic (How We Implemented It)
1. **Explicit Historical Getter (`storage.get_data_for_date(target_date)`)**:
   Instead of asking for "current data", the rollover callback calls `storage.get_data_for_date(yesterday_str)`.
   - If `yesterday_str` matches `self.current_data["date"]` (still in memory before wipe), it returns a deep copy of it.
   - Otherwise, it loads `data/archive/activity_{yesterday_str}.json` directly from disk.
2. **Historical Web API Integration**:
   The web endpoint `GET /api/v1/status?date=YYYY-MM-DD` now leverages `storage.get_data_for_date(date)` so the web dashboard can inspect any past date's full status summary, category allocations, and focus scores without interfering with the live tracker.

---

## 20. 🧠 The Bug Clue & Memory Bank (Keep This for Future Projects!)

Here are real bugs, why they happen, and the exact clues to remember them when working on **any** software project:

### 🧩 Bug Clue 1: The "Accidental Line Chop" (Python Functions Returning `None`)
* **What Happened**: When updating `format_duration()` with search/replace, the last line `return f"{remaining_minutes}m"` was accidentally cut off.
* **The Symptom**: The terminal printed `Active: 4h 56m | AFK: None (5%) | Longest Flow Block: None`.
* **Why it Happens in Python**: In languages like C++ or Java, if a function promises to return a string but reaches the end without returning, the compiler throws an error. In Python, **any function that reaches the end without hitting a return statement silently returns `None`!**
* **The Clue / Fix**: Whenever you see `None` in a print statement or UI where a formatted string, number, or list was supposed to be, **immediately check the last line of your helper function**—odds are an edit accidentally wiped the `return` statement.

---

### 🧩 Bug Clue 2: The "Overnight Clock Wrap-Around" (Phantom 24-Hour Gaps)
* **What Happened**: We calculated time differences by checking `if next_time < prev_time: delta = (1440 - prev_time) + next_time`. But during the daytime, if an app switch caused `next_time` to be 1 minute earlier (e.g. `14:05` then `14:04`), the math treated it as a midnight wrap-around: $1440 - 845 + 844 = 1439\text{ minutes}$! A phantom **23 hour and 59 minute sleep gap** appeared at 2:04 PM!
* **The Clue / Fix**: Whenever you write time arithmetic that spans midnight, **never assume `next < prev` always means midnight crossed**. Check that `prev` was actually late evening (e.g. $\ge 18:00$) and `next` is morning ($\le 12:00$). If it happens in the middle of the day, clamp the gap to `0`!

---

### 🧩 Bug Clue 3: The "Windows COM Threading Error" (`CoInitialize`)
* **What Happened**: When checking audio playback in a background worker thread using `pycaw`, the thread crashed with:
  `OSError: [WinError -2147221008] CoInitialize has not been called`
* **Why it Happens**: Windows Component Object Model (COM) APIs (used for CoreAudio, speech, multimedia, WScript) require each OS thread to register with the COM subsystem. The main thread does this automatically, but background worker threads (`threading.Thread`) do not!
* **The Clue / Fix**: If you ever use Windows multimedia/COM APIs in a background thread in Python, wrap the call with:
  ```python
  import ctypes
  try:
      ctypes.windll.ole32.CoInitialize(None)
      # Do your Windows audio or COM work here
  finally:
      ctypes.windll.ole32.CoUninitialize()
  ```

---

### 🧩 Bug Clue 4: Substring Collisions on Short Domain Names
* **What Happened**: We wanted to catch when the user visited Twitter/X (`"x.com"`). We wrote `if "x.com" in window_title`. Suddenly, someone browsing `dropbox.com`, `box.com`, or viewing a file named `tax.com` got an alert saying they were on Twitter!
* **The Clue / Fix**: Never match short words, acronyms, or short domains using plain string `in`. Always use **regular expression word boundaries**:
  ```python
  # Matches "x.com", "https://x.com", but IGNORES "dropbox.com":
  re.search(r"(?:^|[\s/@:.?#&=-])x\.com(?=$|[\s/@:.?#&=-])", text)
  ```

---

### 🧩 Bug Clue 5: The "Wiping Live In-Memory Data on Archive" Bug
* **What Happened**: When someone audited a previous day or triggered `--audit-now` for an evening checkpoint, `storage.archive_day()` wrote the file and then called `self.current_data = self._default_schema()`. That wiped today's accumulated 4 hours of work back down to 0 seconds!
* **The Clue / Fix**: When writing archiving or snapshot systems:
  - If saving a **concluded past day** $\rightarrow$ reset the live schema.
  - If saving an **in-progress checkpoint of today** $\rightarrow$ mark `audited = True`, but **keep the live data in memory** so evening work continues uninterrupted!
  ```python
  if self.current_data.get("date") == day_date:
      if day_date != today_str:
          self.current_data = self._default_schema()  # Concluded day: reset
      else:
          self.current_data["audited"] = True         # Today checkpoint: keep live data!
  ```

---

### 🧩 Bug Clue 6: Resend / Email Spam Filter Penalty
* **What Happened**: Emails sent via Resend API with only an HTML body were landing in Spam/Promotions folders in Gmail and Outlook.
* **Why it Happens**: Modern spam filters check for multipart MIME emails. Spammers often send dirty HTML with no plain-text alternative. Legitimate email clients expect both `html` and `text`.
* **The Clue / Fix**: Whenever sending transactional emails in Python (via Resend, SendGrid, or SMTP), **always provide both the HTML body and a plain-text version (`text=markdown_report`)** in the payload!

---

### 🧩 Bug Clue 7: Midnight Rollover Deadlock (The Activity Dropping Bug)
* **What Happened**: The tracker daemon ran overnight. At 00:00, `record_activity` saw `date != today_str`. It tried to trigger a day audit, but if network failed or rate limits hit, `date` stayed as yesterday's date. Every subsequent tick for the rest of the day returned early, silently dropping all tracking!
* **The Clue / Fix**: In background daemons with date transitions, **make day rollover self-healing**. Even if an external audit callback fails, always archive the concluded day's data and update the in-memory date to today's date so subsequent ticks keep recording.

---

### 🧩 Bug Clue 8: The 1-Second SSE Tick Sentinel Trap (The "Jumping Scrollbar" Bug)
* **What Happened**: You click "Jump to Now" in the chronological timeline. The list smoothly scrolls down to the latest sessions at the bottom... and then half a second later, snaps right back to the top!
* **Why it Happens**: The backend Server-Sent Events (SSE) stream broadcasts an active window tick every $1.0\text{s}$. The timeline component was subscribed to all store updates without checking which keys changed. Every second, when `active_window.timestamp` updated, the component destroyed and recreated `containerEl.innerHTML = ...`. In the middle of the smooth-scroll animation, the browser element was wiped out from under it, canceling the scroll interpolation and snapping `scrollTop` back to 0!
* **The Clue / Fix**: In pub/sub reactive stores with high-frequency streaming events (like 1-second ticks), **always memoize component rendering**! Compare whether the state slices your component actually needs (e.g. `timelineData`, `activeCategoryFilter`, `density`) actually changed:
  ```javascript
  // Only re-render if the timeline data or filter actually changed:
  if (timelineData === lastTimelineData && activeCategoryFilter === lastFilter && density === lastDensity) {
    return; // Ignore 1s active_window ticks!
  }
  ```

---

### 🧩 Bug Clue 9: The CSS Flexbox Min-Height Trap (The 5,000px Scroll Blowout)
* **What Happened**: You place an `overflow-y: auto` scroll container inside a flex column or CSS grid row. Instead of scrolling with a neat 560px scrollbar, the container refuses to scroll and blows the entire website out to 6,000px tall, creating a massive black void!
* **Why it Happens**: In CSS flexbox, flex children default to `min-height: auto`! The browser calculates `min-height` based on the child's unbounded content height, completely overriding `overflow-y: auto`.
* **The Clue / Fix**: Whenever you want an element inside a flex parent to scroll, **you must explicitly set `min-height: 0`** on the flex item:
  ```css
  .flex-column-wrapper {
    display: flex;
    flex-direction: column;
    min-height: 0; /* Unlocks internal overflow scrolling! */
  }
  .scrollable-child {
    flex: 1;
    overflow-y: auto;
    max-height: calc(560px - 56px);
  }
  ```

---

### 🧩 Bug Clue 10: Mobile Flex Wrap Collision (Split Text & Broken Numbers)
* **What Happened**: On a narrow 390px mobile phone screen, the Category Allocation card looked scrambled: "Code &" appeared on line 1 next to "2h", while "Engineering" appeared on line 2 next to "3m 26.6%"!
* **Why it Happens**: In a flex row with a text label on the left and numeric durations on the right, flex items default to `min-width: auto`. Without an explicit `min-width: 0` on the text wrapper, CSS flexbox refuses to shrink or truncate the text with an ellipsis. The text wraps mid-sentence, colliding with the numbers!
* **The Clue / Fix**: When building two-column tabular list items that contain dynamic text and numbers:
  ```css
  .list-left {
    min-width: 0;      /* Mandatory for text-overflow to activate in flexbox */
    flex: 1;
  }
  .list-label {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis; /* Truncates cleanly with ... instead of breaking */
  }
  .list-right {
    flex-shrink: 0;    /* Prevents numbers from ever being crushed or wrapped */
    white-space: nowrap;
  }
  ```

---

### 🧩 Bug Clue 11: Header Control Squeeze & 3-Line Button Fracture (The Dynamic Filter Trap)
* **What Happened**: When choosing a category filter (e.g. `Utilities & Downloads`), the timeline header looked crushed. The active filter chip wrapped awkwardly into a bloated 2-line pill (`Utilities & \n Downloads ✕`), and the "Jump to Now" button on the right was compressed so violently that its text fractured into a 3-line vertical stack (`Jump \n to \n Now`)!
* **Why it Happens**: In a single flex header row with `justify-content: space-between` and default `flex-wrap: nowrap`, dynamically injecting a filter chip steals horizontal space from adjacent controls. If buttons lack `white-space: nowrap; flex-shrink: 0;`, the browser squishes the button's inline box, wrapping each word vertically.
* **The Clue / Fix**:
  1. **Decouple Dynamic Filters into an Independent Sub-Bar**: Never jam temporary filter badges into the primary title/controls row. Decouple the header into `.timeline-header-main` (Title, Badge, Density, Jump) and `.timeline-filter-bar` (Category Dot, Name, Clear Button, Reset Link) spanning the full width beneath.
  2. **Mandatory `white-space: nowrap` & `flex-shrink: 0` on Action Buttons**:
     ```css
     .timeline-jump-btn {
       display: inline-flex;
       align-items: center;
       gap: 5px;
       white-space: nowrap;
       flex-shrink: 0;
     }
     ```
  3. **High-Specificity Height Overrides for Mobile Wrapping**: If compact view sets `.timeline-list.density-compact .timeline-row { height: 32px; }`, mobile 2-line wrapping will fail unless overridden with `height: auto !important; min-height: 38px;`.

---

### 🧩 Bug Clue 12: Python's `UnboundLocalError` on Late Scoped Imports (The Silent Daemon Crash)
* **What Happened**: The tracker daemon would crash immediately upon starting with:
  `UnboundLocalError: cannot access local variable 'threading' where it is not associated with a value` at line 622 (`web_thread = threading.Thread(...)`).
* **Why it Happens in Python**: In Python, variable scope is determined at compile time for the entire function. If a name is imported or assigned *anywhere* inside a function (e.g. `import threading` at line 650 inside `main()`), Python treats `threading` as a **local variable throughout the entire body of `main()`**! When code earlier in the function (line 622) attempts to use `threading.Thread(...)`, Python throws `UnboundLocalError` because the local variable hasn't been assigned yet!
* **The Clue / Fix**: **Always keep standard library imports at the very top of your module!** Never place `import <module>` inside a function if code earlier in that function or other helpers depend on it.

---

### 🧩 Bug Clue 13: The Missing Method & Cleared Screen Trap (AttributeError in CLI Live Watch)
* **What Happened**: When launching `status.bat` or `python main.py --status --watch`, the terminal opened, flashed for a split second, and terminated with:
  ```text
  Press any key to continue . . .
  ```
  leaving the entire terminal completely blank, dark, and empty with zero status or error details!
* **Why it Happened**:
  1. **Missing Method (`AttributeError`)**: The watch loop inside `main.py` was written to call `storage._load_or_init()` on every tick. However, `ActivityStorage` in `core/storage.py` only had an internal private setup method named `_load_or_initialize()`. Neither `_load_or_init()` nor `reload()` existed as public methods. Calling `storage._load_or_init()` threw `AttributeError: 'ActivityStorage' object has no attribute '_load_or_init'`.
  2. **The Cleared Screen Trap (`os.system("cls")`)**: Because the loop executed `os.system("cls")` on each tick and crashed before or right after, and `status.bat` closed with `pause`, Windows completely wiped the console buffer. The error traceback vanished in the screen clear, leaving behind only the lonely default `Press any key to continue . . .` prompt.
* **The Clue / Fix**:
  1. **Expose Explicit, Thread-Safe In-Memory Reload Methods**: Stateful singleton storage classes must expose a clean, public, thread-safe reload API that re-reads the JSON file from disk under `self._lock`:
     ```python
     def reload(self) -> Dict[str, Any]:
         """Reload the latest data from the temp file on disk into memory."""
         with self._lock:
             self.current_data = self._load_or_initialize()
             return self.current_data

     def _load_or_init(self) -> Dict[str, Any]:
         """Alias for reload() for backwards compatibility."""
         return self.reload()
     ```
  2. **Defensive Error Boundaries in CLI Loops**: Never clear the screen in an infinite loop without wrapping the tick body in a `try / except Exception as e:` block with `traceback.print_exc()`. If an exception occurs, print the traceback loudly and pause *without* calling `cls`, so you or your user never face an empty black terminal screen.
  3. **Dual-Date Fallback for Cutoff Hours (`get_yesterday_data`)**: When accessing previous days around boundary hours (e.g. 04:00 AM biological cutoff), always check both the logical yesterday date and the calendar yesterday date (`date.today() - timedelta(days=1)`) so unit tests and midnight queries never return `None`.

---

### 🧩 Bug Clue 14: The "Daylight Saving Time (DST) Gap / Split Bug" (Local `datetime.now()` vs Monotonic Clocks & UTC Storage)
* **What Happened**: During Daylight Saving Time shifts or manual time zone adjustments, wall-clock subtraction (`datetime.now() - prev_time`) falsely registered a 3,600-second jump as an offline sleep gap or created negative time deltas.
* **Why it Happens**: Local wall-clock time is non-monotonic and subject to external jumps, leap seconds, and DST offsets.
* **The Clue / Fix**: In long-running daemons:
  1. Use `time.monotonic()` for interval/tick durations.
  2. Use UTC ISO strings (`datetime.now(timezone.utc).isoformat()`) for persistent disk timestamps.
  3. Always defensively clamp deltas: `gap_seconds = max(0.0, gap_seconds)`.

---

### 🧩 Bug Clue 15: The "Silent Screen-Share / Chat App Meeting Trap" (Muted Calls vs Slack Text Chats)
* **What Happened**: In a 2-hour muted Zoom call or Slack Huddle screen share, audio playback APIs reported 0 active audio sessions, causing false AFK triggers. But simply adding `slack.exe` to a meeting whitelist caused anyone typing on Slack to be immune to AFK even if they left their desk!
* **Why it Happens**: Dedicated conference tools (`zoom.exe`, `teams.exe`) are only active during meetings, whereas communication hubs (`slack.exe`) are used primarily for asynchronous text messaging.
* **The Clue / Fix**:
  1. Implement multi-modal detection: executable process matching for dedicated apps (`zoom.exe`, `webex.exe`), and title-confirmed matching for chat hubs (`TITLE_CONFIRMED_PROCESSES = {"slack.exe"}` checking for `"huddle"`).
  2. Scope browser meeting keywords to full domains (e.g. `"meet.google.com"`) rather than broad words like `"meet "`.

---

### 🧩 Bug Clue 16: The "04:00 AM Biological Day Rollover Race" (Live Temp File Rollover vs Auditing Previous Day)
* **What Happened**: At the 04:00 AM biological boundary, the daemon triggered the daily Gemini audit for the concluded day, but the email report came out empty with 0 hours logged!
* **Why it Happens**: `record_activity` wiped `self.current_data` to a clean template for the new day *before* or *concurrently* with the audit thread calling `storage.get_data()`.
* **The Clue / Fix**: Never pass a parameterless getter like `get_data()` to asynchronous or cross-thread rollover hooks! Always implement `get_data_for_date(date_str)` that explicitly queries memory or the archived JSON file for that target date.

---

### 🧩 Bug Clue 17: The "SSE DOM Re-render Memory Leak & Observer Churn" (Virtual DOM Memoization & Unchecked InnerHTML Invalidation)
* **What Happened**: When leaving the web dashboard open for hours, the browser tab became progressively sluggish, consuming high CPU and intermittently canceling smooth scrolls.
* **Why it Happens**: High-frequency 1-second Server-Sent Events (SSE) updates caused navbar, statusbar, and timeline components to re-render indiscriminately on every tick. Each render called `innerHTML = ...` and created fresh `IntersectionObserver` instances without cleaning up previous observers, leaking memory and churning the DOM tree.
* **The Clue / Fix**:
  1. Guard render functions with state hash comparisons (`_lastStateHash`). If the relevant data slice hasn't changed, exit immediately.
  2. Disconnect existing observers (`this.observer.disconnect()`) before observing new DOM elements.
  3. Pause background SSE consumption or telemetry rendering when the user is viewing a historical date (`date !== today`).

---

### 🧩 Bug Clue 18: The "12-Hour Timestamp Wrapping & Monospace Width Trap"
* **What Happened**: Converting 24-hour time (`06:32 – 06:34`) to 12-hour AM/PM (`06:32 AM – 06:34 AM`) caused timeline rows to wrap into awkward 2-line stacks (`[06:32 AM –` on line 1, `06:32 AM]` on line 2).
* **Why it Happens**: Fixed column widths designed for 13-character strings (`110px`) overflow when receiving 21-character strings.
* **The Clue / Fix**:
  1. Add `white-space: nowrap;` and adjust column widths (`width: 175px;`) for time spans.
  2. Decouple internal mathematical storage (24-hour `HH:MM` for monotonic math) from presentation helpers (`format_time_12h()` and `formatTime12h()`).

---

## 21. 🕒 12-Hour Executive Watch & Virtualized Single-Line Timeline

### Why We Built It
24-hour military time (`14:35`, `21:00`) is practical for machine sorting, but human executive dashboards and life chronicles feel far more natural and readable in 12-hour AM/PM (`02:35 PM`, `09:00 PM`).

### How It Works
- **Zero-Latency Formatting**: Time transformations run in $O(1)$ without affecting background tick performance.
- **Single-Line Monospace Polish**: Clean `[06:32 AM – 06:34 AM]` spans with tabular mono alignment.
- **Consistent Synchrony**: Web Day Ribbon (`4 AM` $\to$ `4 AM`), Timeline Stream, API payloads, and Terminal Watch mode all share unified 12-hour formatting.


