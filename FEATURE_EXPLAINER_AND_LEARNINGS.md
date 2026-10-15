# Reading and managing your activity

Updated **2026-10-15**. [Architecture](ARCHITECTURE.md) contains technical defaults and contracts.

## Current session versus daily time

The Current session clock answers “How long has this observed computer session lasted?” It includes AFK and short unobserved stretches within its span. Recorded sleep, shutdown/restart, or sign-out ends it; the next observed activity starts another. Without power evidence, an offline gap strictly longer than 15 minutes splits it by default.

The clock stays current while you browse yesterday and stops advancing when capture becomes stale/disconnected. Closing a dashboard tab does not end tracking. Sessions come from tracker data, not Windows uptime, which Fast Startup can make misleading. Older boundaries can be estimates.

Sessions history is grouped by date, with expandable composition, top app, and timeline links. Selected-day mode shows overlapping sessions; overnight sessions retain one identity.

| Number | Meaning |
| --- | --- |
| Session elapsed | Observed start-to-current/end span, including internal gaps |
| Tracked Time | Recorded time excluding offline and anonymous exclusions |
| Active Time | Tracked minus AFK; includes gaming |
| Work Time | Intervals whose corrected work intent is true |
| Gaming | Subset of active, not an extra duration to add to active |
| Longest focus | Longest qualifying observed block in Work or Any focus scope |

These numbers do not establish physical sitting, screen-on time, or continuous concentration. The logical day starts at 04:00 by default, so late-night activity can belong to the previous calendar date.

## Focus and switching

The gauge measures steady-block percentage. Switching counts observed transitions per ten active minutes. Text follows actual thresholds/distribution: a balanced daily label can coexist with substantial high-switching periods. Gemini's report score is a separate AI assessment. Empty days show insufficient data; missing history is not replaced with sample trends.

A dev/AI arc includes development browser activity and brief interruptions, so it can exceed Code & Engineering time. It is a labeled grouping rather than uninterrupted editor use or literal wall-clock span.

## Explore a window

Inspect ribbon tooltips, drag a range, or use explicit time inputs (in your viewing device's timezone). Category, app, and range filters intersect across metrics, timeline, allocation, and top apps. Visible controls show the scope; Clear all restores the day.

Goals remain whole-day measures. Sessions retain full boundaries. Daily audit scope does not silently adopt the selected ribbon range.

## Correct classification

Open a timeline correction, choose category and work intent, and save. Undo restores the original classification. A YouTube tutorial can remain Media & Streaming and count toward work without counting every YouTube visit as work.

Save a future rule to classify later matching intervals. It applies after saving and after the current app/title changes. History backfill is explicit through the API; a full rule-test/priority editor is planned. AFK/offline/excluded records cannot become work through this editor.

## Goals and budgets

Choose Work time, Long work blocks, or Gaming and enter minutes, or use a preset. Edit/remove saved targets. One new goal per measure prevents accidental duplicates; older duplicates remain manageable.

Work uses corrected intent. Long work counts qualifying blocks lasting at least 25 minutes, not a cognitive diagnosis. Gaming is a cap. Progress covers the whole logical day even when the timeline is filtered. Near-cap Guardian alerts, schedules, snooze, streaks, and intent sessions are pending.

## Privacy and preview

Exclusions store anonymous continuity without title/app identity. Private aliases run before protected whole-word masks; Bank does not match Embankment. Private machine rules are Git ignored.

Audit now previews the masked prompt, provider, and destinations. Sending consumes the prepared snapshot; expired previews need refreshing. Scheduled/CLI audits have separate workflows. Optional cloud services receive data when enabled, and local storage is not application-encrypted.

Audio relaxation requires matching foreground-process playback but cannot prove presence or identify a browser tab. Call titles are also heuristic. Correct uncertain classifications rather than treating activity logs as proof of attention.

## If activity is missing

The October 15 fixes preserve activity added after an earlier audit when the PC starts on the next logical day. Startup audits run after capture begins, and scheduled audits wait for the next clock occurrence. Older report checkpoints no longer take precedence over newer history.

Restart the running tracker to use these changes. Private `data/runtime.log` records startup and periodic capture health for future diagnosis. A process or startup shortcut does not prove that every interval was observed. Windows power events can confirm a PC-running window but cannot recover app/title activity that was never saved or was previously overwritten.

## Lessons in this release

- Give duration measures distinct names and denominators.
- Preserve anonymous continuity without exposing excluded activity.
- Store UTC endpoints instead of guessing midnight from presentation strings.
- Separate observations, corrections, and future rules.
- Bind manual sending to the exact previewed payload.
- Test synthetic data and power boundaries separately from physical device actions.

See [implementation notes](IMPLEMENTATION_NOTES.md) for validation limits and [roadmap](ROADMAP.md) for heatmaps, projects, reviews, local models, and other follow-ups.
