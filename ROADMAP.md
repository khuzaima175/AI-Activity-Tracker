# Dashboard improvement plan

Updated **2026-10-15**. Status: core dashboard release implemented; broader roadmap in progress. See [IMPLEMENTATION_NOTES.md](IMPLEMENTATION_NOTES.md) for shipped behavior and limitations.

First implementation batch includes dashboard trust fixes, timestamped capture and anonymous exclusion continuity, LAN authentication, SQLite history mirroring, corrections/future rules, shared range filtering, observed sessions, basic goals/budgets, snapshot-bound audit previews, command palette, themes, and accents. Capture still uses JSON for recovery; the full roadmap below is not yet complete.

Follow-up: a prominent live session clock, a dedicated Sessions history tab, cross-day session continuity, Windows sleep/shutdown boundary recording, and a redesigned goals form with editing and duplicate protection are implemented. Sessions/trends/native display-state measurement remain separate capabilities.

Updated to include tracking/security risk verification and Computer Sessions. Code-path observations below are not substitutes for runtime reproduction or a Git-history audit.

## Release progress — 2026-10-07

| Milestone | Status | Remaining work |
| --- | --- | --- |
| Tracking, trust, LAN and privacy fixes | Implemented with documented limits | Physical lock/suspend checks; stronger call evidence; broader metadata/history audit |
| UTC intervals and SQLite history | Partial | JSON remains capture/recovery source; complete migration and legacy CLI/audit metric parity |
| Computer Sessions | Core implemented | Live hero, history tab, cross-day identity and power boundaries shipped; ribbon brackets, trends, display telemetry and continuous-use reminders pending |
| Corrections and future rules | Core implemented | Undo and future-rule saving shipped; full test/priority/editor UI and backfill preview pending |
| Ribbon and shared exploration | Core implemented | Tooltips, Now, drag/input range and shared scope shipped; separate lanes, resize handles, full KPI/trend interactions and treemap pending |
| Goals and budgets | Basic implementation | Whole-day progress, presets, edit/remove and duplicate protection shipped; schedules, alerts, snooze, streaks and intents pending |
| Audit payload preview | Implemented for dashboard manual audits | Extend review workflows; scheduled/CLI flows remain separate |
| Themes, accents and layout | Implemented | PWA and further mobile refinements pending |
| Heatmaps, projects, reviews, data questions | Planned | Deterministic history aggregates and coverage first |
| Local models, retention, encryption, integrations | Planned | Separate opt-in designs and validation |

The detailed sections below combine shipped foundations with remaining acceptance criteria. They describe the complete milestone, not a claim that every item is finished. [Implementation notes](IMPLEMENTATION_NOTES.md) are the current behavior reference.

## Reliability follow-up — 2026-10-15

Implemented regression fixes for post-audit overnight loss, stale history/checkpoint replacement, synchronous recovery at startup, project-scoped atomic capture locking, busy-web-port exits, and failed resume persistence. Private rotating runtime logs now expose startup and minute-level capture health. Existing missing data is not fabricated. Physical reboot/suspend validation and an external restart supervisor remain separate follow-up work.

## Product and metric decisions

1. Rename Active Work to **Active Time** immediately. Add a separate **Work Time** metric once work classification and corrections are consistent.
2. Make category and work intent separate fields: a tutorial can remain Media & Streaming while counting as work. Browsing is not automatically productive.
3. Default longest focus to **Work focus**, with **Any focus** available. No qualifying work block should show an empty state rather than a gaming block.
4. Keep focus-duration, observed switching, and Gemini's daily focus score distinct. Do not present inferred cognitive state as a measured psychological fact.
5. Use one backend metric policy for labels, explanations, and derived values. Keep thresholds versioned and test boundaries; do not arbitrarily change them solely to match a screenshot.
6. All day-based goals and comparisons use the configured logical day and tracker timezone. Store full timestamps; do not infer date from an HH:MM string alone.
7. No fabricated history. Missing days and low-coverage days are marked explicitly, never treated as zero scores or perfect focus.
8. **Tracked time, observed computer-session span, and screen-on time are different measures.** Keep Tracked Time as the duration KPI until display/power telemetry can substantiate screen-on time. Use Computer Sessions / Observed Session Span for inferred intervals, with uncertain boundaries visible.

## Phase 0 — Verify tracking, security, and documentation risks

Foundations below have been implemented; keep unresolved physical-device and heuristic limitations visible before extending analytics.

| Concern | Current resolution | Remaining verification / limitation |
| --- | --- | --- |
| Dev arc differs from Code time | Grouped activity and category duration labeled separately | Arc includes brief interruptions and is not literal wall-clock span |
| Ignored apps create phantom gaps | Anonymous excluded continuity refreshes capture without exposing identity | Physical six-minute lock test remains separate from synthetic tests |
| LAN access without authentication | Loopback default; mandatory token, pairing/Bearer checks for private APIs/SSE | Trusted HTTP LAN or HTTPS; no cloud dashboard transport |
| Secrets and repository metadata | Environment credentials, ignored private rules, targeted history scan | Scan is not proof of all possible secrets/metadata; history not rewritten |
| Documentation drift | Eight repository docs synchronized to current modules/defaults | Keep future dated validation results and contracts updated |
| Idle overcount | Same foreground-process audio and call-specific titles required | Browser-tab audio and presence remain uncertain |
| Midnight heuristics | UTC endpoints and cross-file sessions added | Legacy minute data and remaining audit adapters remain approximate |
| Loose masking | Protected whole-word matching evaluates source and alias | Literal custom aliases intentionally retain substring matching |

Completion: runtime evidence exists for each tracking fix; docs describe actual behavior; unauthorized LAN reads/streams/actions fail; secret/history audit findings are recorded without exposing sensitive values. Physical lock/suspend checks are performed separately from synthetic tests and never triggered unexpectedly on the user's active PC.

## Phase 1 — Repair dashboard trust

### Scope

- Rename the current active metric and document its denominator. Audit whether system/offline gaps are included and expose tracked, active, AFK, and offline duration distinctly.
- Have the API return the attention label and supporting explanation from the same rules. Describe mixed days explicitly, including appreciable thrashing even when the overall label is balanced.
- Replace the fixed gauge score and sample sparklines with computed values; hide trends until sufficient history exists. Remove fixed deltas and "Under cap" until backed by actual budgets.
- Add Work focus / Any focus, using an explicit work policy. Label the selected scope beside the result.
- Show a prominent timeline filter banner with category/app/range chips, individual clear buttons, and Clear all. Dim unrelated category rows accessibly.
- Render Settings values and privacy claims from configuration.

### Completion criteria

- A gaming-heavy day cannot be described as mostly work.
- The example with 12.7 switches/10m and 20.6% thrashing receives a consistent, factual explanation, without an unsupported minimal-interruption claim.
- Empty days have no invented stability, trends, or longest-focus blocks.
- Every active filter is visible wherever it affects results.

## Phase 2 — Shared metrics and SQLite history

### Scope

- Extract classification, work intent, interval clipping, and metric calculation into shared services used by dashboard, CLI, audits, goals, exports, and optional cloud sync.
- Introduce local SQLite storage through an adapter behind ActivityStorage. Keep capture running during development and preserve recovery and AFK behavior.
- Use stable interval IDs, full start/end timestamps, logical date, process, masked title, activity state, and classification metadata. Store corrections separately from captured records.
- Add tables for rules, overrides, projects, goals, intent sessions, audit records, and versioned daily summaries as each feature lands. Index time/date and relevant classification fields.
- Import JSON archives idempotently. Record migration progress, preserve original files, reconcile durations and session counts, and test interruption/restart. Keep rollback available until parity is demonstrated.
- Add shared query parameters for date/range/category/app/work scope, returning aggregates and matching timeline intervals from the same query semantics.
- Compute actual seven-day trends and comparable 14-day switching deltas. Invalidate summaries after corrections or policy changes.
- Validate write APIs and restrict them to authorized local/paired clients before exposing corrections or settings on the LAN.

### Completion criteria

- Importing twice creates no duplicates, and totals match the source within documented legacy timestamp precision.
- Tracker restarts, concurrent dashboard reads, AFK reassignment, audits, and logical-day rollover remain reliable.
- Older data lacking exact intervals retains aggregate totals but displays reduced precision for range analytics.
- Identical query scopes produce identical totals across views.

## Phase 2B — Computer Sessions

Depends on reliable continuity/state handling from Phase 0 and timestamp/shared-metric work in Phase 2. Pure-function work can start against synthetic fixtures before the SQLite migration finishes.

### Definition and limitations

- Infer observed computer sessions from tracker evidence, never Windows uptime or `psutil.boot_time()`.
- Add `session_gap_minutes`, default 15, independently of the current five-minute displayed-gap threshold. A gap **strictly exceeding** 15 minutes splits sessions; exactly 15 minutes does not. Document and test this boundary.
- Short offline gaps can remain inside one session envelope, but their duration remains offline and is excluded from active/AFK totals. AFK stays inside the session and does not itself split it. Privacy exclusions are unknown/excluded time, not evidence of sleep.
- Use explicit suspend/resume/shutdown evidence when available. A logging gap alone means unobserved/offline, not proven sleep. Tracker restart must not become a fabricated boot event.
- Session starts/ends are observed boundaries unless power events establish them. Mark current sessions open, historic unobserved endings uncertain, and dates with missing data incomplete.
- Compute sessions before clipping to a logical day, so overnight sessions keep one identity. Return both full-session duration and the portion attributed to the selected day; do not invent boot at the 04:00 boundary.

### Data and API

- New pure `core/sessions.py` function: `compute_sessions(timeline_blocks, gap_minutes, *, as_of=None, ...)`. Inject the observation time and continuity evidence; do not read the clock, storage, or process uptime inside the function.
- Normalize existing block keys (`start`, `end`, `process`, `title`, `duration_seconds`) into timestamped intervals. Legacy start/end values are minute-precision HH:MM; new records add UTC endpoints. A legacy block may have identical start/end with nonzero duration. Preserve recorded duration; do not pretend legacy endpoints are exact.
- Classify normal activity, AFK, explicit offline, excluded/unknown, and coverage gaps separately. Prevent overlap/double-counting and use shared category/work rules.
- Add `GET /api/v1/sessions?date=YYYY-MM-DD` with logical-day metadata, sessions, coverage, and current session. Apply the same access protection as other private endpoints.
- Include `current_session` in SSE initial snapshots and updates; recalculate after AFK revisions and state transitions. A server heartbeat must not falsely extend tracked active time. Freeze elapsed timing after stale/disconnected capture. Keep the current-session hero live across historical-date navigation; label selected-day history separately.
- Cache/incrementally update summaries rather than reprocessing the entire history on each tick. Sessions use whole-day/full-session scope; dashboard range exploration does not redefine a boot/wake boundary.

### UI, reports, and Guardian

- Current-session card: elapsed observed span, since time, active percentage, coverage, and open/uncertain status. Specify percentage denominator, including treatment of short offline/excluded intervals.
- Preserve an accurately labeled tracked-duration KPI; add a sessions count subtitle. Adopt Screen-on Time only after reliable display-state measurement is implemented and validated.
- Add labeled session brackets above ribbon lanes, hover details, and selection links to the session's range.
- Sessions panel: start/end, elapsed span, observed active/AFK/offline/unknown durations, gaming time, and top app. Gaming is a subset of active time: use nested composition or label it as an overlay instead of double-counting it in an active+AFK+gaming stack.
- Add average session length, first observed activity, last observed activity, and 14-day trends with coverage. Use first-on/last-off labels only where power evidence supports them; exclude or identify incomplete sessions in averages.
- Add session facts and definitions to Gemini payload preview/prompt and a Current session line to CLI `--status`. Summaries cannot claim unsupported boot, presence, or screen-on facts.
- Add a continuous-use stretch metric, reset by a configurable break of at least 10 minutes. A two-hour Guardian reminder is optional, snoozable, and shares the break-health notification controls. Call it a sitting streak only if confirmed: computer activity does not measure physical sitting or an eye-rest break.

### Completion criteria

- Tests cover empty day, single/current session, just below/exactly/above the split threshold, short internal offline gaps, AFK, excluded intervals, and gaming composition.
- Tests cover midnight, 04:00 boundary, DST/UTC offset transitions, multiple dates, repeated/out-of-order blocks, legacy minute precision, restart, and real versus inferred power events.
- API, CLI, SSE, ribbon, panel, and audit facts agree on boundaries and totals. No session time is inferred from uptime or counted twice.

## Phase 3 — Manual corrections and rule editor

### Scope

- Add a timeline action to change category, work intent, and optional project for one interval. Show before/after and support undo.
- Offer **This session only** or **Save a rule for future sessions**. Backfilling history is a separate explicit operation with preview.
- Support executable plus title/domain matching where those fields are actually available. Start with simple matching; add advanced patterns only when necessary.
- Define precedence: session override, ordered user rules, built-in classifier. Privacy exclusions and masking run before downstream processing and cannot be bypassed by classification rules.
- Add a rule test panel, priority controls, enable/disable, match counts, and conflict explanations.
- Recompute metrics and mark saved audits stale after changes; regenerate or send a new audit only through the audit flow.

### Completion criteria

- A YouTube tutorial can count as work without reclassifying every YouTube session.
- Dashboard, goals, exports, and new audits agree after a correction.
- Undo restores the original result; rules survive restart and behave predictably.

## Phase 4 — Interactive ribbon and exploration

### Scope

- Preserve and improve existing tooltips, including time, duration, app, category, and work intent. Support focus and touch inspection.
- Add synchronized app, category, and AFK/offline lanes. Distinguish recorded AFK, offline gaps, untracked time, and future time.
- Add drag range selection, resize handles, and explicit start/end controls for keyboard and mobile use. Add a visible Now label for the current day.
- Share range state across KPIs, timeline, category allocation, and top apps. Intersect it with category and app filters; clip overlapping intervals at range boundaries.
- Keep whole-day goals clearly labeled and independent of exploratory filters. Keep AI daily reports labeled with the scope they actually cover.
- Preserve selection through SSE updates; clear or reset it predictably when changing dates. Use the backend's logical-day boundary and timezone.
- Make KPI cards actionable with appropriate filters/details and real trend hover values.
- Improve the existing timeline/top-app split with bounded or sticky desktop panels and mobile tabs. Add treemap as an optional view after core interaction works.
- Add Ctrl+K/Cmd+K navigation and filters. Audit now opens the audit preview because it can send data and dispatch reports.

### Completion criteria

- Selecting 10:00–11:30 yields matching durations across all scoped panels, including intervals crossing either endpoint.
- Gaming filters intersect the range correctly, and Clear all restores the day view.
- Selection survives live updates and is usable with mouse, keyboard, and touch.

## Phase 5 — Goals, budgets, and intent sessions

### Scope

- Add work/deep-work targets and category budgets, with rings, remaining time, daily schedules, and editable thresholds.
- Connect Focus Guardian to configurable near-cap and cap alerts with cooldown, snooze, and per-goal opt-out.
- Define streaks only for applicable days with adequate tracking coverage; avoid interpreting missing logs as failure or success.
- Add intent sessions: stated goal, planned duration, expected project/categories, pause, complete, and abandon. Store outcomes locally.
- Report planned versus actual matching time deterministically; Gemini may explain those facts later. Intent labels do not silently override classifications.

### Completion criteria

- A 90-minute gaming cap and three-hour work goal reflect corrected data, not labels or dashboard filter state.
- Alerts do not repeat excessively and respect schedules/snooze.
- Intent sessions survive restart and produce verifiable planned/actual totals.

## Phase 6 — History, interruptions, projects, and reviews

| Feature | Implementation | Completion criterion |
| --- | --- | --- |
| Weekday × hour heatmap | Switch rate or work-focus duration, selectable history window; show sample count and coverage | Normalizes switch rates by observed active time; sparse cells are identified |
| Monthly calendar heatmap | Daily work-focus measure or Gemini score with explicit legend and provenance | Clicking a day opens it; missing scores are not rendered as zero |
| Interruption analysis | Transition counts, common destinations after coding, return duration, and unfinished returns | Separates normal development app transitions, AFK, and observed distractions; describes association rather than cause |
| Projects and timesheets | User rules and overrides for project attribution; repo metadata only where actually obtainable | Avoids double-counting and offers unassigned time; exports filtered CSV and an editable invoice summary |
| Weekly/monthly Gemini reviews | Build deterministic aggregates and compare equivalent completed periods | Reports include date range, coverage, correction/metric versions, and preview; no invented comparisons |
| Ask your data | Start with local structured questions and constrained read-only query intents; optional language-model interpretation later | Answers include dates, filters, totals, and drill-down records; arbitrary model-generated SQL is not executed |
| Git correlation | Opt-in repository selection and local commit metadata | Marks timing association and excludes unsupported output-per-hour productivity claims |

Invoice summaries are estimates for review; commit counts are contextual signals rather than a productivity score.

## Phase 7 — Privacy controls and model options

Move the preview/mask work earlier, alongside Phase 2, before adding new AI workflows.

- **What Gemini will see:** one payload builder performs masking, exclusions, and distillation for both preview and transmission. Bind sending to the previewed snapshot or require refresh if it changes. Show provider and delivery destinations.
- **Mask editor:** show synthetic title input and masked output, matching rule, priority, and validation. Protect titles in errors, exports, and optional synchronization too.
- **Local model:** add an auditor-provider interface and optional Ollama backend with timeout, structured response validation, capability/status display, and no silent cloud fallback.
- **Retention:** configurable raw-log lifetime, cleanup preview, scheduled cleanup, and an explicit choice about retaining summaries. Explain that fine-grained history disappears with raw data. Cover archives, exports, previews, and caches.
- **Encryption:** separate design milestone for key storage, restart behavior, backups, recovery, and performance. Database encryption must also cover temporary/journal files; do not call ordinary SQLite encrypted.

Completion: preview/transmission parity is tested; local mode works without cloud access; cleanup honors the chosen policy; encryption claims are made only after a working recovery design is verified.

## Phase 8 — Themes, mobile install, calendar, and breaks

- Add light/dark/system themes and a small set of accessible accent palettes through existing tokens. Persist preferences and verify every chart, drawer, and focus state.
- Add PWA manifest, icons, and an offline shell. Cache assets rather than sensitive API responses by default. Validate an installable deployment path on the target phone; LAN access alone does not establish installability, and offline UI does not track phone activity.
- Calendar overlay: start with local ICS import, then optional Google Calendar OAuth. Use read-only calendar access, protected tokens, timezone reconciliation, disconnect/delete, and scheduled-versus-observed labels. Calendar events do not automatically become tracked work.
- Break health: configurable sitting/eye-rest reminders, quiet hours, snooze, and recorded acknowledgments. Distinguish observed AFK from a confirmed break; present reminders as preferences rather than medical findings.

## Validation and rollout

- Extend existing storage, fragmentation, guardian, web API, and static tests with meaningful behavior checks.
- Use isolated synthetic fixtures for gaming-heavy days, tutorial overrides, zero/low coverage, frequent switches, overlapping filters, and overnight intervals.
- Verify local timezone versus phone timezone, configurable day cutoff, legacy imports, and UTC offset transitions where applicable.
- Exercise tracking and SSE during migration and live range selection; check keyboard navigation, responsive layouts, and light/dark contrast visually.
- Test privacy pipeline and payload snapshots before any real provider/delivery call. Test optional integrations with mocked adapters first.
- Ship phases behind small flags when needed. Keep each milestone usable on its own, and document migration/rollback before changing the default storage backend.

## Recommended release order

1. **Reliability and trust release:** Phase 0 verification/fixes plus Phase 1.
2. **Foundation release:** Phase 2 plus AI preview and mask editor; then Phase 2B Computer Sessions as a focused milestone.
3. **Accuracy release:** Phase 3 manual corrections and rules.
4. **Exploration release:** Phase 4 ribbon, shared filters, KPI interactions, and layout.
5. **Habit release:** Phase 5 goals/budgets and intent sessions.
6. **Insight releases:** Phase 6 in smaller batches: history charts, interruptions, projects/exports, then reviews and data questions.
7. **Optional capability releases:** local LLM, retention/encryption, themes/PWA, calendar, Git correlation, and break reminders.

Next recommended milestone: finish the rule-management/test UI and storage/legacy-metric parity, then session trends and history coverage. Build goal alerts/intents and heatmaps on that foundation. Estimate each milestone independently; the broader roadmap remains staged work.
