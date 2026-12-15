# Core modules and feature map

Updated **2026-10-15**. [Architecture](ARCHITECTURE.md) owns defaults/contracts; [implementation notes](IMPLEMENTATION_NOTES.md) describe shipped behavior and limitations.

## Backend ownership

| Module | Responsibility |
| --- | --- |
| `main.py` | Tracker/tray/CLI/web startup and audit scheduling |
| `core/config.py` | Public settings, private rules, environment credentials |
| `core/sensory_engine.py` | Foreground/idle/audio sampling, AFK and power integration |
| `core/power_events.py` | Passive Windows suspend/resume and confirmed endings |
| `core/privacy.py` | Exclusion, aliases, protected masks, historical remasking |
| `core/runtime.py`, `core/snapshots.py` | Private rotating diagnostics and snapshot freshness ordering |
| `core/storage.py` | Recovery JSON, archives, logical days, UTC intervals |
| `core/history.py` | SQLite mirror, corrections, rules, goals, power journal |
| `core/classification.py` | Categories and independent work intent |
| `core/queries.py` | Normalization, corrected inputs, clipping |
| `core/sessions.py` | Pure session boundaries, composition, freshness |
| `core/distillation.py` | Audit compression, switching policy, arcs, session facts |
| `core/auditor.py` | Prepared audits, generation and report delivery |
| `web/services/timeline_service.py` | Aggregates, history reads, cross-file session cache |
| `web/security.py`, `web/query_params.py` | Access/origin checks and scope validation |

## Frontend ownership

All frontend paths are under `web/static/`.

| Module | Responsibility |
| --- | --- |
| `js/state.js`, `js/api.js`, `js/app.js` | State, requests, initialization/live refresh |
| `js/components/metrics_card.js` | Measured KPIs and work/any focus |
| `js/components/day_ribbon.js` | Tooltips, Now, drag/time-input ranges |
| `js/components/timeline_stream.js` | Timeline, visible scope, corrections |
| `js/components/computer_sessions.js` | Live hero and session-history tab |
| `js/components/daily_goals.js` | Whole-day presets and target management |
| `js/components/correction_editor.js` | Override, undo, future-rule option |
| `js/components/audit_preview.js` | Prepared masked prompt/destinations |
| `js/components/command_palette.js` | Ctrl+K/Cmd+K commands |
| `js/components/appearance.js`, `settings_viewer.js` | Themes/accents and settings |
| `css/tokens.css`, `components.css`, `dashboard.css` | Tokens, controls, responsive dashboard/session layout |

## Feature contracts

**Sessions:** use observations/power boundaries, preserve identity across daily files, and retain AFK. The live hero and row share elapsed time and freeze when capture stops. Closing the browser does not stop tracking. Session span is not screen-on time or physical sitting.

**Corrections:** overrides win over ordered rules, then defaults. Category/work intent are independent. Future rules begin after saving and a newly starting interval; historical application is explicit. Full rule-management/test UI remains pending.

**Goals:** `work`, `deep_work`, and `gaming` cover the whole logical day despite exploratory filters. Long work means blocks of at least 25 minutes. New duplicates are rejected atomically; legacy duplicates remain manageable. Goal alerts/streaks are pending.

**Audits:** manual dashboard sending requires an unexpired, single-use preview ID and uses that exact snapshot. It cannot overwrite newer capture. CLI/scheduled audits are separate; configured delivery can send data externally.

**Persistence:** Previous-day recovery survives audited checkpoints and is archived before reset. Stale audit/import snapshots cannot regress the mirror; CLI audit writes are checkpoint-only. JSON capture plus SQLite mirror, not completed SQLite-only migration. Legacy intervals retain precision limits. Encryption, complete CLI/audit metric parity, and screen-state measurement are not implemented.

## Development

Run the Python suite before commit, syntax-check JS, and verify synthetic desktop/mobile interactions. Keep real activity logs and delivery out of tests. [Handover](AGENT_HANDOVER_AND_CHANGELOG.md) records changes and update protocol; [roadmap](ROADMAP.md) distinguishes shipped, partial, and planned work.
