# IncidentIQ — delivery state

Milestone: 0.2.0, runnable local-first portfolio MVP. No paid API is required.

## Verified
- Python 3.13.5: `python -m pytest -q` — 21 tests passed (including all ten failure types, insufficient evidence, RBAC, document versions, stale/rejected approvals, complete API lifecycle, citations and exports).
- `node --check frontend/public/app.js` passed; Python compilation passed.
- SQLite Alembic upgrade, schema check, downgrade and re-upgrade passed.
- Real Uvicorn HTTP health endpoint returned 200, including convenience launcher with preinstalled dependencies (`--use-current-python`). Fresh virtual-environment package installation was not tested.
- Dataset generator ran: 13,200 logs, 110 incidents, 35 documents, 22 runbooks, 132 deployments, 50 cases.
- Measured baseline: vector and hybrid Recall@5 = 1.0, Precision@5 = 0.2, MRR = 1.0; agentic known-signature rule RCA accuracy = 1.0; citation ID validity = 1.0. These are intentionally easy synthetic scenarios with known signatures, not independent generalization or a proof of AI superiority. See `datasets/benchmark-measured.json` for latency and limits.

## Implemented, not fully verified
- Responsive dependency-free browser interface covering main workflow and account management. Real Chromium DOM + real API in-process workflow passed (all major pages, document upload/search/source, incident, log filter, assistant, approvals, PDF payload, benchmark and logout). Normal URL navigation remains blocked by `ERR_BLOCKED_BY_ADMINISTRATOR`; real network/origin/storage browser E2E remains unverified. Real HTTP server smoke passed separately.
- Docker/PostgreSQL and monitoring compose, GitHub Actions, optional LangGraph graph, BGE/cross-encoder, Ollama and OpenAI. Docker unavailable and advanced dependencies/model downloads unavailable here; target environment testing needed. No claim of pinned transitive dependency lock or successful Docker build.
- Role promotion, user management, admin-only shared docs, audit trail; administrator, viewer, engineer, and shared-document behavior exercised in API tests.

## Pending or simplified relative to specification
- React/TypeScript/Vite/Tailwind/Recharts frontend, actual pgvector indexing, Gemini, LangChain, OpenTelemetry, Grafana dashboard, AWS deployment, Vitest and RAGAS. No production deployment.
- Interactive SVG dependency graph, selectable CPU/memory/latency/error chart, upstream impact status and measured sandbox MTTR implemented. Severity is fixed in simulation; full enterprise KPI suite remains pending. No real microservice processes or live telemetry.
- Basic log clustering and parsing; no advanced stack-trace parser; service, level, text and timestamp filtering implemented. Redaction is pattern-based, not exhaustive.
- Runbook search uses JSON vectors, capped candidate set, offline hash embeddings/overlap reranking; 10 default runbooks, generated historical corpus not automatically loaded. Generic synthetic documentation has repeated templates.
- Assistant is incident-scoped extractive, not multi-turn generative conversation. No persistent chat history. Hypothesis contradiction detection is not implemented, no claim entailment or calibrated probability. Timeline and reporting are basic. Sandbox approvals simulate state changes, not actual service repair.
- Evaluation does not compare standalone LLM or answer-level faithfulness, token use, cost, or unauthorized retrieval as benchmark metrics. No robust held-out scenario testing. API tests separately check cross-user denial.
- Enterprise hardening, load tests, penetration testing, accessibility audit, distributed rate limits and complete dependency lock are pending.

## Decisions
Offline default uses SQLite, plain JS/CSS frontend, signed hash embeddings, deterministic workflow and extractive assistant so that the core needs no external packages beyond installed backend requirements or model weights. PostgreSQL and neural options are separate. No Redis because the current workflow does not need it. Do not claim the optional modes have been executed.

## Continuation
Extract this repository. Start with `README.md`, reproduce the core tests, then verify Docker/PostgreSQL and optional neural paths. Implement actual React/TypeScript UI and pgvector hybrid index, then strengthen held-out evaluation and production controls. Preserve the working local mode and update this file with actual test outputs.

## v0.1.1 corrective release
- Fixed layout alignment, discoverable empty-state actions, knowledge-search button state, sign-out mode, role-aware controls, local timestamp rendering, cache staleness, superseded document filtering, hypothesis ordering and sequential duplicate pending approval requests.
- Added two API regression tests and in-process browser workflow. SQLite schema is unchanged. Concurrent duplicate proposal race hardening was subsequently implemented in v0.2.0; production security remains pending.
- Verification: 17 passed; syntax/compilation passed; SQLite migration upgrade/check/downgrade/re-upgrade passed; Chromium in-process flow passed; live Uvicorn HTTP smoke passed. No claim of zero defects outside tested paths.

## v0.2.0 portfolio release
- Serialized incident writes (investigation, log upload, proposal, decision, manual resolution) with database write locking; concurrency regression tests passed on SQLite. PostgreSQL locking behavior remains unverified in this environment.
- Validated nonempty log messages, normalized ISO timestamps to UTC, capped stored logs per incident at 10,000, redacted quoted secrets and bearer values, and aligned browser filter inputs with displayed local time.
- Added GitHub publishing guide, screenshot from actual Chromium test, updated measured benchmark, OpenAPI schema and release checklist. No schema changes.
- 21 backend tests passed; real HTTP launcher + investigation + approval passed, Chromium in-process UI passed, migration cycle passed. No claim of zero defects or production certification. Fresh dependency installation, Docker, normal networked browser navigation, PostgreSQL, and external AI model paths remain unverified.
