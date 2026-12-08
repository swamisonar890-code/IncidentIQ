# IncidentIQ v0.2.0

**Evidence-first incident investigation · local-first engineering portfolio**

IncidentIQ is a runnable synthetic observability and investigation platform. It connects service telemetry, permission-aware retrieval, bounded investigation workflows, and operator-approved sandbox state changes. It is not a production SRE system and does not execute infrastructure commands.

![IncidentIQ dashboard showing simulated payment degradation](docs/images/dashboard.png)

*Actual screenshot from the Chromium integration test with synthetic telemetry.*

## Updating from v0.1.x

Stop the old server (Ctrl+C), back up the old folder, and extract this ZIP over the existing project folder (replace matching source files). Preserve `.env`, `.venv`, and `backend/incidentiq.db`; they are not in the ZIP. No database schema change is needed. Restart `python start.py` and refresh the browser (Ctrl+F5). Alternatively extract into a new folder and copy the old `.env` and database into matching locations before starting.

## Quick start (local, no AI API key)

Requires Python 3.12 or 3.13. The tested environment used Python 3.13.5. From the extracted `IncidentIQ` folder, the convenience launcher creates a virtual environment, installs pinned dependencies, generates local secrets, migrates the database and starts the application:

```sh
python start.py
```

Alternatively, use these manual commands:

```sh
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell instead: .venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
cd backend
alembic upgrade head
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Create an account using any valid-format email and a password of at least 12 characters. No verification email is sent. Registering seeds ten synthetic runbooks in your private workspace. The app uses SQLite and a deterministic retrieval/investigation baseline by default. JWT tokens expire after one hour. The convenience launcher configures a persistent random signing key; manual startup without a configured secret uses an ephemeral key.

1. Open **Simulation**, choose pool exhaustion, and trigger an incident.
2. Open **Investigation**, run the workflow, and inspect evidence links.
3. Explore **Logs**, **Knowledge**, and **Assistant**.
4. Propose a sandbox action and explicitly approve or reject it under **Approvals**. Restart/rollback/scale actions resolve only the simulated incident state; diagnostic actions do not.
5. Export PDF, Markdown, or JSON under **Reports**.
6. Run the benchmark from **Evaluation**.

API reference: http://127.0.0.1:8000/docs. Health: `/health`. Prometheus: `/metrics`.

## Docker (provided, not executed in the build environment)

```sh
python scripts/init_env.py
docker compose up --build
# Optional monitoring services:
docker compose --profile monitoring up --build
```

The compose stack uses PostgreSQL, an Alembic migration on startup, and loopback-only published ports. Grafana is at localhost:3000 and Prometheus at localhost:9090 when enabled. Read the generated `.env` for the local Grafana password. `docker compose down` preserves the database; adding `-v` deletes it. This is a local demonstration configuration, not a production deployment.

## Optional neural / LLM modes (not executed here)

```sh
python -m pip install -r backend/requirements-advanced.txt
ollama pull llama3.2
# Linux/macOS; equivalent $env:NAME='value' on PowerShell:
export WORKFLOW_ENGINE=langgraph
export EMBEDDING_MODE=bge
export LLM_PROVIDER=ollama
export LLM_MODEL=llama3.2
export DATABASE_URL=sqlite:///./incidentiq-neural.db
cd backend
alembic upgrade head
python -m uvicorn app.main:app --port 8000
```

Start Ollama separately. First BGE and cross-encoder use downloads public model weights. Use a fresh database when changing embedding model: vectors from different models are not interchangeable. `LLM_PROVIDER=openai` with `OPENAI_API_KEY` and a compatible `LLM_MODEL` enables optional remote processing; only send approved synthetic or non-sensitive data. Model suggestions remain unverified even when their citation IDs exist. Gemini is not implemented. The default native graph is not marketed as a running LLM.

## Tests and dataset

Portfolio release: 21 backend tests passed, real Chromium DOM with in-process real API transport passed, SQLite migration cycle and real HTTP server smoke passed. Networked browser navigation, Docker and neural model integrations remain unverified. To reproduce the network-free DOM/API test, install development requirements and Chromium, then run `python backend/tests/browser_inprocess.py` from the root. Set `CHROMIUM_PATH` to a system Chromium executable if needed.

```sh
python -m pip install -r backend/requirements-dev.txt
python scripts/generate_dataset.py --output datasets
node --check frontend/public/app.js
cd backend
python -m pytest -q
python -m playwright install chromium
# Start the app on port 8000 in another terminal, then:
# Linux/macOS:
TEST_URL=http://127.0.0.1:8000 python tests/browser_flow.py
```

The included dataset contains 13,200 logs, 15,400 metric samples, 110 historical incidents, 35 technical documents, 22 runbooks, 132 deployment records and 50 labeled evaluation cases. All are synthetic. The generator uses fixed dates and seeds; online benchmark latency naturally varies. The runtime seeds ten core runbooks, not the entire historical corpus. Benchmark cases reuse known failure signatures; they do not establish real-world generalization. `datasets/benchmark-measured.json` contains actual measured baseline results.

## Admin and security

Self-registration creates an Engineer, not an Admin. A trusted operator can promote a registered account via `cd backend && python -m app.admin your-email@example.com` (in Docker, `docker compose exec app python -m app.admin ...`). Admins can manage roles and share documents through the API. Viewers are read-only; all incident data is owner-scoped, including for admins. Set a persistent random `JWT_SECRET` via the environment for stable sessions. Never expose the demo directly to the internet. See [security and operations](docs/OPERATIONS.md).

## Repository map

- `backend/app`: FastAPI, SQLAlchemy, security, simulation, retrieval, workflow, evaluation.
- `backend/migrations`: Alembic initial schema.
- `frontend/public`: working responsive browser application, no build step.
- `backend/tests`: unit/API integration and Playwright browser flow.
- `datasets`, `scripts`: synthetic artifacts and generators.
- `monitoring`: Prometheus and Grafana provisioning.
- `docs`: architecture diagrams, API notes, operations, interview and demo materials.
- `PROJECT_STATE.md`: verified implementation status, limitations and continuation.

## Publish to GitHub

See [GitHub publishing and resume guide](docs/GITHUB.md) for the clean release checklist, exact Git commands, repository description and resume bullets. See [CHANGELOG.md](CHANGELOG.md) for release history and [verification results](docs/verification.json) for the checks actually executed.

## Engineering scope

The dependency-free frontend and SQLite/hash-embedding/native workflow default are deliberate offline choices. React/TypeScript/Vite/Tailwind/Recharts, pgvector indexing, full LLM comparison, multi-turn assistant memory, OpenTelemetry, and production deployment are not complete. Optional LangGraph/BGE/Ollama/OpenAI source paths are present but not runtime-verified. This repository is a tested core portfolio milestone, not a certified enterprise release. See the state file for details.
