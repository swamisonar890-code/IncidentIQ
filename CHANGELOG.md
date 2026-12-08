# Changelog

## 0.2.0 — Portfolio release

- Serialized incident mutations to prevent duplicate pending proposals, repeated action execution and lost concurrent log uploads.
- Validated log messages and ISO timestamps, normalized time zones, and limited incident log capacity.
- Improved pattern-based secret redaction, including quoted values and bearer tokens.
- Fixed local-time log filter conversion and Windows-style uploaded filenames.
- Added four regression tests, GitHub publishing instructions, a verified synthetic dashboard screenshot and refreshed measured benchmark results.
- Verified 21 backend tests, SQLite migrations, browser DOM/API workflow, Python/JavaScript syntax and real HTTP launcher workflow. No database migration required from 0.1.x.

## 0.1.1

- Improved dashboard, dependency graph, log filtering, authorization, evidence ordering, version filtering and sign-out. Added browser workflow and regression tests.

## 0.1.0

- Initial local-first incident investigation MVP.
