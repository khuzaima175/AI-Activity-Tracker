# Architecture

Current reference: **2026-10-15**. [Implementation notes](IMPLEMENTATION_NOTES.md) describe behavior; [feature guide](FEATURE_EXPLAINER_AND_LEARNINGS.md) explains dashboard measures.

## Data flow

```text
Windows foreground / idle / audio       Windows power messages
                |                               |
      core/sensory_engine.py           core/power_events.py
                |                               |
        core/privacy.py ------------------------+
                |
        core/storage.py -> recovery JSON + archives
                |
        core/history.py -> SQLite snapshots, intervals,
                           corrections, rules, goals, power journal
                |
        classification + queries + sessions
                |
        FastAPI / SSE -> JS dashboard
                |
        distillation -> auditor -> optional provider / delivery
```

`main.py` coordinates tracker, tray, CLI, web startup, and schedules. Observations remain separate from corrections. JSON remains capture/recovery storage, mirrored into SQLite.

## Capture, privacy, and persistence

The sampler uses Win32 foreground/idle APIs and monotonic tick durations. Idle time is reassigned retrospectively to AFK, adjusting UTC endpoints with duration. Foreground audio must match the foreground process to extend idle. Meeting relaxation requires a call-specific title. Neither proves presence; browser-process audio cannot identify a tab.

Privacy precedence is exclusion, literal custom alias, then protected case-insensitive whole-word masks. Protected rules inspect original title and alias. Excluded active samples retain anonymous continuity without identity/app totals, preventing false offline gaps. Path scrubbing and audit remasking reduce exposure. Ignored `data/privacy.json` overrides public privacy settings; malformed private rules fail explicitly. Credentials load from environment variables.

`core/storage.py` manages logical days, recovery JSON, archives, and AFK revisions. Atomic file replacement reduces partial-write corruption; it is not a database transaction or a guarantee of power-loss durability. New intervals have stable IDs, UTC endpoints, state, recorded duration, local presentation times, and permitted app/title identity. Legacy HH:MM boundaries remain approximate.

`core/history.py` mirrors snapshots and indexes intervals in `data/history.sqlite3`. Imports are idempotent and preserve JSON originals. Overrides win over ordered user rules, then built-in classification. Future rules have `effective_from`; history application requires explicit `apply_history`. Corrections cannot recover excluded identities. Goal duplicate protection uses an atomic SQLite transaction.

`core/queries.py` clips normalized intervals; `web/query_params.py` validates scopes. Date, range, category, and app filters intersect. Whole-day goals and full-session boundaries remain independent of exploration.

## Restart and checkpoint safety

Loading a previous-day recovery file keeps the complete snapshot in memory until the capture writer archives it. Audited status is not permission to discard later activity. Active, excluded and power events share rollover; failed archival leaves the prior state intact. Archives use atomic replacement. SQLite compares observation timestamps inside a write transaction and rejects stale snapshots; historical reads choose the freshest available checkpoint. CLI audits never flush their reader snapshot over live capture.

Sampling starts before background recovery/provider calls and web startup. A held sidecar lock prevents concurrent capture writers; PID/process checks resolve this project's entry point, excluding unrelated main.py programs and read-only CLI modes. If a web port is occupied while capture ownership was acquired, that process keeps sampling. The configured report clock advances to its next occurrence at startup, while day-change handles cutoff-aligned reports.

`core/runtime.py` captures windowless startup/output/errors in ignored rotating logs and records minute-level capture health. Resume handling clears suspension even if event persistence fails. This adds evidence for future failures; it is not an external supervisor capable of restarting a terminated process.

## Computer sessions

`core/sessions.py` is a pure computation over intervals and power evidence, never Windows uptime. AFK/exclusions remain inside sessions. Without power evidence, offline gaps strictly greater than the configured threshold split sessions; exactly the threshold does not. Internal offline duration belongs to the span, not active time.

`core/power_events.py` uses a hidden message window for suspend/resume and confirmed shutdown/sign-out. Cancelled shutdown and app-only Restart Manager exits do not end a session. Boundaries are saved promptly to JSON and a small SQLite journal; sampling pauses on suspend and resets elapsed anchors on resume. The listener never issues power commands.

The web service combines history and live capture before day clipping, preserving identity across files and the cutoff. It returns full span, selected-day span, active/AFK/excluded/offline duration, gaming as a subset of active, freshness, and ending reason. Current sessions require fresh capture, not an SSE connection alone. The CLI session line uses its loaded day; full cross-file history belongs to the web service. Old starts/endings remain estimates.

## Defaults and metrics

| Setting / measure | Default / definition |
| --- | --- |
| Tick | 5 seconds |
| Standard idle | 180 seconds |
| Matching foreground audio / call-title idle | 1800 seconds each |
| Audit noise filter | 30 seconds; dashboard retains short positive intervals |
| Displayed offline gap | About 5 minutes; separate from session splitting |
| Session split fallback | Offline gap strictly greater than 15 minutes |
| Logical day cutoff / audit schedule | 04:00 each, separately configurable |
| Web | `127.0.0.1:8420` |
| Active Time | Tracked duration minus AFK, including gaming |
| Work Time | Corrected work intent; defaults to Code & Engineering |
| Long work target | Work blocks lasting at least 25 minutes |
| Gauge | Measured steady-block percentage, not Gemini score |

`core/config.py` defines defaults; installed `config.json` can differ. No title-only 20-minute media relaxation remains.

Day-level labels in `core/distillation.py`: ≤10 switches/10 active minutes is steady, >10–35 balanced, >35–38 non-dev multitasking, >38 non-dev high switching. Dev/AI-dominant days permit balanced iteration through 50; dominance requires at least 35% dev/AI transitions. Ten-minute distribution uses a separate 30-minute smoothing policy. Coaching reports actual rate/distribution rather than cognitive diagnosis. The dev/AI arc sums grouped activity and brief interruptions up to 90 seconds; it is neither pure editor time nor literal wall-clock span.

## API contracts

| Endpoint | Behavior |
| --- | --- |
| `GET /api/v1/status?date=` | Daily metrics; optional `start`, `end`, `category`, `app` |
| `GET /api/v1/timeline/today` or `/timeline/YYYY-MM-DD` | Same exploration scope |
| `GET /api/v1/sessions?date=&all_dates=` | Day overlaps or saved history, plus current session |
| `GET /api/v1/stream` | SSE status/current session with freshness handling |
| `PUT/DELETE /api/v1/corrections/{date}/{block_id}` | Apply / undo override |
| `GET/POST /api/v1/rules`, `DELETE /rules/{id}` | Rules and optional explicit historical application |
| `GET/POST /api/v1/goals`, `PUT/DELETE /goals/{id}` | Whole-day targets/caps |
| `POST /api/v1/audit/preview` | Masked prepared prompt, destinations, preview ID |
| `POST /api/v1/audit/trigger` | JSON `preview_id`; consumes exact snapshot |
| `POST /api/v1/auth/pair`, `/auth/logout` | Pair / remove local cookie |

Ranges require timezone-aware ISO timestamps. Goals accept `work`, `deep_work`, `gaming`, target seconds 60–86400, and reject a new duplicate metric with 409; legacy duplicates remain editable. Preview IDs expire after 180 seconds and are single use. Manual audits checkpoint results without overwriting newer capture; scheduled/CLI audits are separate.

## Access and frontend

`web/security.py` protects private APIs/SSE. Loopback uses hostname validation. LAN requires `TRACKER_WEB_TOKEN` ≥24 characters, pairing or Bearer auth, mutation origin checks, and explicit origins. Pairing limits five attempts/minute; HttpOnly SameSite=Strict cookies expire after 12 hours. Changing the token revokes pairings. HTTP requires a trusted LAN or HTTPS termination.

`web/static/index.html` loads plain JS modules and CSS. Shared state/API helpers maintain exploration scopes; SSE refreshes panels. The session hero stays live across historical navigation. `computer_sessions.js` owns paginated history; `daily_goals.js` owns aligned creation/edit controls; `dashboard.css` adds responsive layout. Appearance preferences are browser-local. Cloud-dashboard transport and PWA installation are not implemented.

## Validation

Run `python -m unittest discover -s tests -p "test_*.py"`, JS syntax checks, and synthetic desktop/mobile checks. See [handover](AGENT_HANDOVER_AND_CHANGELOG.md) for dated results and [security review](SECURITY_REVIEW.md) for audit scope. Completing capture migration, legacy metric parity, trends, and stronger call evidence remain in the [roadmap](ROADMAP.md).
