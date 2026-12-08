# Installation, deployment, troubleshooting and security

The README contains the executable installation commands. Use a Python virtual environment and the pinned requirements. Run migrations before starting the API. For Windows PowerShell, use `$env:DATABASE_URL='sqlite:///./incidentiq.db'` to set environment variables. To use a stable local JWT secret, generate one with `python -c "import secrets; print(secrets.token_hex(32))"` and set it as `JWT_SECRET` in your terminal. Do not commit it.

| Problem | Resolution |
|---|---|
| Port 8000 busy | Run uvicorn with `--port 8001`, then open that port. |
| Package installation fails | Use a supported Python environment and an authorized network/package mirror. |
| Login returns 401 after restart | Sign in again, or configure a persistent secret. |
| Empty dashboard | Trigger a simulation. |
| No matching document | Upload a relevant private document and use matching service or all. |
| Neural model startup fails | Install advanced requirements and download weights; use a fresh database with hash mode if unavailable. |
| Ollama unavailable | Run Ollama and pull the selected model. The default `none` mode works without it. |
| Docker startup fails | `docker compose config`, `docker compose logs app db`, verify generated .env and port availability. |
| Migration reports existing tables | Do not stamp unknown databases. Back up data and use a fresh database or validate its schema first. |

## Threat model and boundaries

Passwords use salted scrypt; JWT uses HS256, issuer/audience checks, one-hour expiration, and server-side role lookup. Each resource request applies owner filters; shared documents are explicitly admin-controlled. Uploads have extension, size and PDF page limits, and extracted text is redacted using patterns. The browser escapes untrusted text and uses same-origin API calls. Remediation is a closed list of simulation state transitions; approvals are checked and audited. Rate limiting is in-memory per client IP. Registration is open locally, and email addresses are not verified. These are not equivalent to production identity/security controls. The regex redactor is incomplete, document parsing is not isolated from hostile content, and there is no external penetration test, distributed rate limiter, CSRF cookie mechanism (bearer auth is used), MFA, refresh token revocation, or enterprise data governance. Do not ingest confidential data or expose publicly without hardening.

For a real deployment, add TLS, SSO, secret manager, backups, network policy, scan dependencies and uploaded files, sandbox PDF extraction, CSP, content retention, monitoring alerts, least-privilege database user, and a production review. PostgreSQL compose migration and remote models require verification in the target environment. No cloud infrastructure was created.

## Monitoring

`/metrics` exports request count and latency. Prometheus scrapes the app in the monitoring profile; Grafana has a provisioned data source. In Grafana Explore, query `rate(incidentiq_requests_total[5m])` or `histogram_quantile(0.95, sum by (le) (rate(incidentiq_request_seconds_bucket[5m])))`. No prebuilt dashboard or distributed traces are included. The health endpoint reports application reachability, not deep dependency readiness.
