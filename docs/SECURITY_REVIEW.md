# Repository privacy check

Updated **2026-10-07**, before publishing this release.

Checked 40 reachable Git commits. Credential contents are intentionally omitted.

- Credential-pattern file findings: 0.
- Nonempty credential fields in historical config: 0.

This is a targeted pattern and configuration audit, not proof that every possible secret is absent. Git history was not rewritten.
Private title/domain rules are kept in ignored `data/privacy.json`; local capture databases and previews are ignored. Existing Git history may retain prior personal configuration and documentation.

## Scope and method

The scan inspected reachable commits from local Git refs with filename-only credential-pattern searches for Google API keys, Discord webhook tokens, Telegram bot tokens and Resend keys. It checked historical `config.json` credential fields and whether `.env` was tracked. Values were not printed. The 40-commit count describes the history before this release commit; it is a dated result, not a permanent repository count.

## Current controls

- Provider/delivery credentials load from environment variables; `.env.example` contains placeholders.
- Machine-specific aliases/exclusions live in ignored `data/privacy.json`.
- Recovery JSON, archives, SQLite/journals, reports, and isolated test profiles are ignored.
- LAN access requires a token of at least 24 characters, pairing/Bearer authentication, protected private APIs/SSE, mutation origin checks, and rate-limited pairing.
- Manual dashboard audits use an exact masked preview snapshot with expiry and single use.

## Limits and follow-up

This was not an exhaustive entropy, personal-metadata, remote-host, dependency, or Supabase-policy audit. Previous paths/domains/usernames can remain in historical commits even when current documentation is cleaned. No history rewrite or credential rotation was performed because this targeted scan found no credential values to rotate.

Local activity storage is not application-encrypted. HTTP LAN traffic is unencrypted; use trusted networks or HTTPS. Optional Gemini/delivery/Supabase features can transmit data externally. Scheduled/CLI audits do not use the dashboard manual-preview flow. See [implementation notes](IMPLEMENTATION_NOTES.md) for current masking and access behavior.
