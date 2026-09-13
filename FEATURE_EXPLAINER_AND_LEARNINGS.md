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
13. [🧠 The Bug Clue & Memory Bank (Clues 1 to 10)](#-the-bug-clue--memory-bank-keep-this-for-future-projects)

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

## 🧠 The Bug Clue & Memory Bank (Keep This for Future Projects!)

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

## 11. 🎨 The "Alive Layer" vs "AI-Dashboard Clichés"

### The Real Problem (Why Most Modern Dashboards Look "Fake")
When an LLM generates a dashboard in a single pass, it almost always relies on the same three visual clichés:
1. **Gradient Accent Strips**: Tacking a cyan-to-purple gradient border on top of every card.
2. **Glassmorphism Everywhere**: Applying `backdrop-filter: blur(16px)` and translucent backgrounds everywhere, which kills mobile GPU frame rates and looks muddy.
3. **Stark White Browser Scrollbars**: Leaving default Windows scrollbars untouched, creating glaring white bars inside sleek dark-mode interfaces.

Real products (Linear, Vercel, Stripe, Raycast) **never do this**. They use:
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

