# Current dashboard behavior

Updated **2026-10-15**.

This is the current behavior reference. ROADMAP.md tracks the broader plan; older architecture/changelog examples describe prior versions.

## Implemented

- Active Time is total tracked duration minus AFK, including gaming. Tracked Time excludes new offline intervals and anonymous excluded intervals. Legacy API fields named `active_work_*` remain compatibility aliases for active time.
- Longest focus defaults to work intent, with Any focus available. Work intent defaults to Code & Engineering; manual corrections can count a tutorial or other category as work.
- The gauge displays the measured steady-block percentage, not a fabricated 1–10 stability score. Missing activity shows insufficient data. Sample sparklines, fixed comparisons, and unconfigured cap claims were removed.
- The dev/AI arc is labeled as grouped observed activity including brief interruptions. Daily editor/category duration is displayed separately; it is not a wall-clock span.
- Ribbon tooltips, visible Now label, configurable logical-day cutoff, drag range selection, and date/time inputs are available. Date/time inputs explicitly use the viewing device's timezone. Filters intersect across metrics, timeline, category allocation, and top apps. Clear all restores the day.
- The current session is pinned beside the daily KPIs, with a seconds counter, start time, and active percentage. It stays live while reviewing older dates. It includes breaks and pauses when fresh tracker updates stop. Closing a browser tab does not end computer tracking.
- The dedicated Sessions tab shows all saved sessions, grouped by date, with a selected-day filter, expandable active/away/gaming details, and links to the timeline. The live row and hero timer use the same elapsed time. Sessions continue across midnight and the configured logical-day cutoff.
- Goals retain whole-day scope while exploring a range. The goals form has aligned labeled controls, quick presets, target editing, and duplicate protection. Existing legacy duplicates are preserved and can be removed manually. Timeline and top apps remain side by side.
- Computer Sessions uses recorded intervals, not uptime. Confirmed Windows suspend, shutdown/restart, and sign-out events end a session, even for a short sleep; automatic wake starts the next interval. Ordinary AFK and privacy exclusions remain inside the session. Missing power evidence falls back to offline gaps strictly greater than `tracker.session_gap_minutes` (default 15). Older records retain estimated starts and last-seen endings. Gaming is a subset of active time.
- A hidden Windows listener observes [sleep/wake notifications](https://learn.microsoft.com/en-us/windows/win32/power/pbt-apmresumeautomatic) and [confirmed session endings](https://learn.microsoft.com/en-us/windows/win32/shutdown/wm-endsession). Cancelled shutdowns and app-only Restart Manager exits do not close the computer session. Power boundaries are saved promptly to recovery JSON and a small SQLite journal. The listener does not issue power commands.
- The current session is included in status/SSE and `/api/v1/sessions?date=`. CLI status computes its session line from the loaded day; the web service combines cross-file history. A session is live only when fresh timestamped activity is observed; disconnected views do not imply ongoing tracking.
- Timeline corrections persist separately from observations, support undo, and can change category and work intent independently. New matching rules start with future timestamped intervals, after the current app/title changes. Historical backfill is explicit through the API's `apply_history` field.
- Whole-day work, 25-minute-or-longer work-block targets, and gaming caps persist in SQLite. Percentages and remaining time are computed from corrected intervals. Missing days are not fabricated as streaks.
- Ctrl+K/Cmd+K opens navigation, filters, settings, and masked audit preview commands. Settings includes persistent light/dark/system themes and violet/blue/teal accents.
- Audit now first shows the masked prompt and report destinations. Preview tokens expire after three minutes and are single use. Generation uses exactly that previewed snapshot. Manual audits write a checkpoint without overwriting newer live capture.
- Audio relaxation requires audio from the same foreground process. A paused media title alone no longer extends idle. Meeting mode requires a call-specific title; this is still a heuristic, not guaranteed presence or native call telemetry. Browser-process audio cannot identify which tab is playing.
- Excluded active samples store anonymous continuity without app/title details or application totals. These samples no longer become false sleep gaps. New activity intervals include stable IDs and UTC endpoints; AFK reassignment adjusts UTC endpoints.

## Capture reliability fixes — 2026-10-15

- Opening a previous-day recovery file preserves its full contents, even when an earlier audit marked it complete. The capture writer archives the latest snapshot before rolling over; active, excluded and power-event paths share that behavior. Archive failure does not reset the previous day.
- SQLite refuses older snapshots, and historical reads compare archive/mirror freshness. Audit checkpoints cannot regress newer observations. CLI audits use checkpoint-only writes and cannot replace the daemon's live JSON.
- Startup recovery runs in a background worker after capture starts. Provider calls/retries no longer delay sampling. Scheduled reports wait for the next configured clock occurrence; booting after 04:00 no longer audits a new day after only 30 seconds. At a cutoff-aligned schedule the day-change callback owns the concluded-day report.
- Single-instance enforcement uses a held file lock plus project-scoped process checks. Another project's main.py cannot block this tracker. A busy web port does not make a newly started capture process exit.
- Resume persistence failures cannot leave capture suspended; the additional Windows resume message is recognized. Windowless launches record rotating private diagnostics under data/runtime.log, including startup and minute-level capture health. Actual foreground titles are not added to the health line; ordinary application output/errors can still contain private information.
- Changes apply after restarting the running tracker. They prevent recurrence; missing historical observations cannot be inferred from power-event timestamps alone.

## Storage and migration

Capture and crash recovery continue using JSON during the staged migration. `data/history.sqlite3` mirrors snapshots and indexes interval timestamps/app/date; rules, corrections, and goals use separate SQLite tables. Archived JSON is imported idempotently and originals are preserved. The dashboard can read mirrored history when an archive is unavailable.

This is not a completed SQLite-only capture migration. Legacy HH:MM intervals are approximate. Display-state measurement and broad history trend normalization remain follow-up work. Native power boundaries and cross-file session continuity are implemented; sessions are still not a screen-on or physical sitting measurement.

## Privacy and access

- Machine-specific rules live in ignored `data/privacy.json`, merged over public `config.json`. Keep a private backup when moving machines. The runtime fails clearly on malformed private rules rather than silently weakening masking.
- Secret loading uses `.env`: Gemini/Google API keys, Resend, Discord webhook, Telegram token, and Supabase key. Public configuration does not contain these credentials.
- Privacy precedence: ignored process/title, then custom alias, then protected whole-word masks. Protected masks evaluate both source title and alias. Literal alias/domain rules intentionally retain substring behavior. Historic AI snapshots are remasked before transmission.
- Default web binding remains loopback. LAN mode requires `TRACKER_WEB_TOKEN` of at least 24 characters. Pair at `/pair`; the server issues an HttpOnly, SameSite=Strict cookie for APIs and SSE. Programmatic clients can use Bearer authentication. Tokens are never put into URLs. Pairing is rate-limited and cookies expire after 12 hours.
- Changing the access token invalidates paired sessions. Logout removes the local cookie. LAN HTTP does not encrypt traffic: use a trusted network or configure HTTPS before using an untrusted network. CORS is not authentication.
- Capture databases, local privacy rules, test profiles, and preview screenshots are Git ignored. See SECURITY_REVIEW.md for the targeted history audit; prior personal configuration can remain in old commits. History was not rewritten.

## Metric thresholds

Day-level switching labels in `core/distillation.py`: ≤10 deep/steady; 10–35 balanced; >35–38 non-dev multitasking; >38 non-dev high switching. Dev/AI-dominant days permit balanced iteration through 50 switches per 10 active minutes. Dev dominance uses at least 35% dev/AI transitions. Ten-minute distribution buckets also use documented 30-minute smoothing in that module. Coaching text reports the actual rate and distribution rather than inferring cognitive state.

Default sampling is 5 seconds. Standard idle is configurable (default 180 seconds); verified foreground audio and title-confirmed meetings use their configured thresholds (default 1800 seconds). There is no additional title-only 20-minute media relaxation. Audit noise filtering defaults to 30 seconds; the dashboard retains short positive-duration intervals to keep range totals consistent.

## Validation

Run `python -m unittest discover -s tests -q`. Tests isolate capture data and mock report destinations. On this Windows setup, asyncio/API tests require execution outside the restrictive sandbox; temporary test files can be placed under `.test-tmp` by setting TEMP/TMP.

Desktop and 390px mobile layouts were rendered with an isolated headless browser and synthetic logs. Checks cover the original dashboard interactions plus the live seconds counter, Sessions tab, all-day/selected-day history, continued live timing while reviewing yesterday, and goal creation/editing. The Windows listener starts and stops in a passive test, and notification mapping, short sleep/shutdown boundaries, and cross-day continuity have synthetic regression tests. No actual shutdown/sleep was triggered and no real audit was transmitted. The 2026-10-07 suite passed 93 tests. The 2026-10-15 reliability suite passed 106 tests, including restart preservation, stale checkpoints, blocked recovery, simultaneous process locking and busy-port startup. Rerun after future changes.

## Updating and operating

Restart the tracker/web process after Python or configuration updates, then refresh browser tabs. The frontend has no build step. Back up recovery JSON, archives, SQLite, and private configuration together while tracking is stopped. Do not delete JSON archives as though the SQLite capture migration were complete. API contracts and default settings are documented in [ARCHITECTURE.md](ARCHITECTURE.md).

## Remaining roadmap work

Complete SQLite capture migration and metric unification across all legacy paths; stronger native call evidence; session trends/brackets; rule management/test editor; goal schedules, alerts, snooze, streaks, and intent sessions; heatmaps; projects/timesheets; interruption analysis; weekly/monthly reviews; ask-your-data; local LLM; retention/encryption; PWA; calendar and Git integrations; break reminders. These are not presented as completed features.
