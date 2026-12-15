# Performance Optimization Guide & Measured Results

This document records every optimization implemented across **The Silent AI Daily Auditor** web dashboard (`web/static/`), SSE streaming backend (`web/`), and local Windows tracker (`core/`) to minimize CPU, GPU, and RAM usage during both active viewing and long-running background operation.

---

## 1. Executive Summary — Measured Results

All browser metrics were collected over a **10-second steady-state window** in headless Chrome (`1440×960`) via Chrome DevTools Protocol (`SystemInfo.getProcessInfo`, `Performance.getMetrics`, and `Network` events) paired with OS process accounting (`Get-Process`).

### A. Before vs. After (Total Chrome Process Tree)

| Metric (10s Steady-State) | Baseline (Before) | Post-Optimization (`Active` / `Still`) | Background Tab (`document.hidden`) | Improvement |
|---|---:|---:|---:|---|
| **Style Recalcs / 10s** | `628` (`65.17 ms`) | `17` | **`0`** | **97%–100% fewer** |
| **Layout Reflows / 10s** | `16` (`6.34 ms`) | `12` | **`0`** | **100% eliminated in background** |
| **Main-Thread Task Time / 10s** | `458.93 ms` | `21.13 ms` | **`0.25 ms`** | **95%–99.9% lower** |
| **Main-Thread Script Time / 10s** | `4.25 ms` | `2.61 ms` | **`0.00 ms`** | **100% eliminated in background** |
| **Total Chrome CPU (Single-Core)** | `24.29%` | ~`1.06%` (`0.39%` renderer + `0.67%` browser) | **`0.11%`** (`0.01%` renderer + `0.10%` browser) | **~96%–99.5% lower** |

### B. Per-Process Breakdown (Chrome CDP `SystemInfo.getProcessInfo` + Python Server PID)

| Scenario | Tab Renderer CPU | Browser CPU | Python Server CPU | SSE Msgs / 10s | JS Heap Used | Renderer Private RAM | Python Private RAM |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`about:blank` (Bare Chrome baseline)** | `0.04%` | `6.05%` | `0.00%` | `0` | `0.60 MB` | `123.21 MB` | `42.76 MB` |
| **Active Dashboard — `Still` (Default)** | **`0.39%`** | `0.67%` | **`0.15%`** | `1` | `1.21 MB` | `149.53 MB` | `44.68 MB` |
| **Active Dashboard — `Ambient` Drift** | `3.39%` | `0.18%` | `0.45%` | `2` | `1.09 MB` | `94.76 MB` | `45.36 MB` |
| **Background Tab (`document.hidden`)** | **`0.01%`** | **`0.10%`** | **`0.15%`** | **`0`** | `1.39 MB` | **`99.35 MB`** | `45.76 MB` |

### C. Python Backend Micro-Benchmarks

| Hot Path | Before (Cold / Uncached) | After (Cached Hit) | Speedup |
|---|---:|---:|---:|
| `SensoryEngine.get_active_window_info()` (1,000 calls) | `101.00 ms` | **`18.81 ms`** (`0.019 ms/call`) | **5.4x faster** |
| `timeline_service._clean_title()` (5,000 calls) | `33.67 ms` | **`0.69 ms`** | **48.7x faster** |

---

## 2. Understanding Chrome RAM vs. App RAM

When Task Manager shows Chrome using `~500 MB`–`1,100 MB` across multiple processes, nearly all of it is **Chromium's own multi-process runtime** (browser process, network/storage utilities, extensions, and baseline renderer overhead), not this dashboard:

- An empty **`about:blank`** tab in a fresh Chrome instance already consumes **`~394 MB` Working Set** (`261.9 MB` across baseline renderers + `132.1 MB` browser process) and **`~217 MB` Private RAM**.
- This dashboard's JavaScript heap footprint is **`1.09–1.39 MB`** (only **`~0.6–0.8 MB`** above `about:blank`).
- The Python backend (`core` + FastAPI/Uvicorn) uses **`~45 MB` Private RAM** (`~59 MB` Working Set) and **`0.15%` CPU**.
- Switching the default backdrop motion to **`Still`** removes continuous GPU layer compositing, keeping active tab renderer CPU at **`0.39%`** (`21.13 ms` main-thread time per 10 seconds).

---

## 3. Frontend Optimizations Implemented

### 3.1 Eliminated 60fps Paint & Style-Recalc Loops
- **Fixed `nowHaloPulse` repaint storm** (`web/static/css/components.css`): Previously, `.day-ribbon-now-marker` animated `box-shadow` continuously at 60fps, causing **`628` style recalculations / 10s** and **`24.29%` CPU**. Replaced with a GPU-only `opacity` animation on `.day-ribbon-now-marker::after` that is automatically disabled in `Still` mode and when `document.hidden` / unfocused (`data-motion-paused="true"`).
- **Removed `backdrop-filter: blur(...)` & AI-slop gradients** (`web/static/css/layout.css`, `web/static/css/components.css`, `web/static/css/dashboard.css`): Removed multi-layer radial gradients (`body::before`), gradient card fills (`.current-session-card`), and modal blur (`backdrop-filter: blur(4px)` on `.date-sheet-backdrop`), replacing them with solid/matte surface tokens (`--surface-card`, `--surface-chrome`, `--scrim-bg`).

### 3.2 Ultra-Lightweight Static Backdrops (`< 14 KB` WebP)
- **Compressed `1280×720` WebP assets** (`web/static/img/backdrops/`): `alpine-dusk.webp` (`7.7 KB`), `obsidian-dunes.webp` (`10.2 KB`), and `cedar-mist.webp` (`13.9 KB`).
- **Single-texture memory retention** (`web/static/js/components/appearance.js`): On backdrop switch, only the selected WebP is preloaded off-DOM; after the `480ms` opacity crossfade finishes, the previous layer's `backgroundImage` is cleared (`520ms` cleanup timer) so at most **one** decoded image remains in GPU memory.
- **Default to `Still` (`0`-frame static)** (`web/static/js/components/appearance.js`): Out of the box, `agy_motion` defaults to `'still'` (`0.39%` foreground renderer CPU). Users who want subtle drift can toggle `Ambient` inside **Theme & Scene** or **Settings**, where `backdropDrift` still auto-pauses on tab hide or window blur.

### 3.3 CSS Containment & Virtualization
- **`contain: layout style`** on `.panel-card`, `.kpi-card`, `.day-ribbon-card`, `.current-session-card`, `.reports-article-card`, and `.session-clock-line` prevents localized updates from triggering full-document layout passes.
- **`contain: strict`** with fixed box dimensions on `.session-clock-line > span` (`[data-session-seconds]`) isolates the 1-second timer digits so ticking seconds cannot reflow surrounding card content (`web/static/css/dashboard.css`).
- **`content-visibility: auto`** (`contain-intrinsic-size: 36px` / `76px`) on `.timeline-row` and `.session-history-item` skips layout/paint work for off-screen rows.

### 3.4 Deduplicated 1-Second Clock DOM Writes
- In `web/static/js/components/computer_sessions.js`, `updateClock()` caches `clockEl`, `secondsEl`, and `stateBadgeEl` references and compares against `lastDisplayedMin`, `lastDisplayedSec`, and `lastLiveState`:
  - Hour/minute text (`2h 14m`) writes to the DOM **once per minute** instead of every second.
  - Status badge text/classes write **only on state transitions**.
  - History list clocks update **only when `activeNavRoute === 'sessions'`**.

### 3.5 Zero-Work Background Tabs
- **Visibility-aware SSE auto-disconnect** (`web/static/js/api.js`): When `document.hidden` becomes `true`, `LocalTransport.subscribeSSE` waits a `2000ms` grace window and then **closes the `EventSource` completely** (`eventSource.close()`). Zero HTTP/SSE packets are parsed or kept open while the tab sits in the background. When the user returns (`!document.hidden`), `subscribeSSE` immediately reconnects and receives a fresh `init` snapshot.
- **Zero background timers & state churn** (`web/static/js/components/computer_sessions.js`, `web/static/js/app.js`):
  - Both `setInterval` timers (`1s` session clock and `30s` session history refresh) are cleared (`clearInterval`) whenever `document.hidden` is `true`, and restarted cleanly when visible.
  - Any SSE payload arriving during the 2s grace window while hidden sets `pendingBackgroundSync = true` and returns immediately without touching `store.setState` or `requestAnimationFrame`. Returning to the tab triggers a single clean sync.

---

## 4. Backend & Python Engine Optimizations Implemented

### 4.1 Throttled SSE Status Serialization (`web/routers/stream.py`, `web/services/broadcast_hub.py`)
- Previously, every 1-second tracker tick serialized and pushed a full `get_status_payload()` JSON snapshot to every open tab.
- Now `sse_event_generator` compares `(process, title, is_afk)` against `last_window_key` and throttles identical-window status pushes to **once every `5.0` seconds** (while window switches still push immediately). Combined with the frontend local 1s session clock, live UI responsiveness is unchanged while cutting SSE traffic and server serialization work by **~80%**.
- When tabs are hidden and close `EventSource`, `hub.unregister(client_queue)` drops `hub._listeners` to empty so `SensoryEngine._broadcast_tick` short-circuits immediately (`hub.client_count() > 0` is `False`).

### 4.2 Steady-Window & PID Caching (`core/sensory_engine.py`)
- **`(hwnd, pid, raw_window_text, privacy_sig)` cache**: When the user stays on the same window title between 1-second ticks, `get_active_window_info()` returns the cached `(proc_name, masked_title)` tuple immediately — skipping `psutil.Process(pid)`, regex path scrubbing, browser debounce checks, and `sanitize_title()`.
- **Bounded PID-to-process-name cache** (`self._pid_name_cache`, max 64 entries): Even when switching tabs inside the same app (e.g., Chrome or VS Code), `psutil.Process(pid).name()` is only queried once per PID.
- **Pre-compiled regexes + substring fast-paths**: `_RE_WIN_PATH`, `_RE_WIN_SINGLE_PATH`, `_RE_UNIX_PATH`, `_RE_TITLE_PREFIX`, and cached username regexes (`_USERNAME_RE_CACHE`) only run when `":\\"` or `"/"` actually appears in the window title.
- **Precomputed meeting lookup structures**: `self._meeting_keywords` tuple and `self._meeting_processes` frozenset are built once in `SensoryEngine.__init__` instead of every second.

### 4.3 Cached Title Normalization (`web/services/timeline_service.py`)
- `_clean_title(title, proc_name)` uses module-level `_RE_TITLE_PREFIX` + `_TITLE_SUFFIXES` tuple and `@functools.lru_cache(maxsize=2048)` so hundreds of timeline and top-app entries normalize in constant time.

---

## 5. Optional Ultra-Low-Power Settings (For Even Lower Overhead)

If you want to squeeze out the last fractions of a percent:
1. **Use `Clean Studio` backdrop** (in **Theme & Scene**): Removes the background WebP texture entirely (`data-backdrop="none"`), switching all surfaces to opaque `var(--bg-0)` / `var(--bg-1)` with zero image decode memory.
2. **Increase `tick_interval_seconds` in `config.json`** from `1` to `2` or `3`: Cuts background Python sampling frequency by 50%–66% while preserving second-accurate session accounting (since `SensoryEngine.tick()` computes exact elapsed monotonic seconds).
3. **Close the browser tab when not inspecting the dashboard**: Because tracking runs in the native Python daemon (`main.py`), closing the Chrome tab completely reclaims all Chrome RAM while capture, AFK detection, and scheduled Gemini audits continue uninterrupted.

---

## 6. How to Reproduce These Benchmarks

1. Run the Python test suite (verifies all capture, storage, API, and static contracts):
   ```powershell
   python -m unittest discover -s tests
   ```
2. Run the headless Chrome + Python per-process benchmark harness (if `.test-tmp/run_bench.ps1` is present):
   ```powershell
   powershell -ExecutionPolicy Bypass -File ".test-tmp\run_bench.ps1" -Modes "blank,active-still,active-ambient,background-hidden"
   ```
