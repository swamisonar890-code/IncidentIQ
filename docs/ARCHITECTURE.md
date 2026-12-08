# Architecture and engineering decisions

## System diagram

```mermaid
flowchart LR
 B[Browser workspace] -->|same-origin JSON + JWT| A[FastAPI modular monolith]
 A --> S[SQLAlchemy / SQLite or PostgreSQL]
 A --> G[Simulation engine]
 A --> R[Retrieval engine]
 A --> W[Investigation workflow]
 W --> R
 R --> S
 W -. optional .-> L[Ollama / OpenAI]
 A --> H[Human approval / audit]
 A --> P[Prometheus metrics]
 P --> F[Grafana]
```

A modular monolith avoids distributed platform coordination while still modeling distributed service failures. Same-origin static serving removes cross-origin configuration complexity. The synthetic service topology is a fixture, not seven running services. PostgreSQL is the provided deployment target; SQLite is the verified offline target.

## Entity relationship diagram

```mermaid
erDiagram
 USERS ||--o{ INCIDENTS : owns
 USERS ||--o{ DOCUMENTS : owns
 DOCUMENTS ||--o{ CHUNKS : contains
 INCIDENTS ||--o{ ACTIONS : has
 USERS ||--o{ ACTIONS : owns
 USERS ||--o{ AUDIT : acts
 USERS ||--o{ EVALUATIONS : runs
```

Incidents persist telemetry and investigation JSON. Document versions are unique per owner/name/version. Chunks store 384-dimensional vectors as JSON, searched in Python. At enterprise scale, migrate to pgvector with HNSW indexes plus PostgreSQL full-text search and tenant-safe filters; keep version/model metadata and re-embed on changes.

## Retrieval pipeline

```mermaid
flowchart TD
 U[Upload PDF/TXT/MD/JSON/CSV] --> V[Validate size and type]
 V --> X[Extract and redact]
 X --> C[Overlapping chunks]
 C --> E[Hash vectors or optional BGE]
 E --> D[(Chunk store)]
 Q[Query] --> A[Authorization and service filter]
 D --> A
 A --> N[Dense score]
 A --> K[Keyword score]
 N --> R[Reciprocal rank fusion]
 K --> R
 R --> Z[Overlap rerank or optional cross encoder]
 Z --> O[Source ID, version, excerpt]
```

RAG retrieves relevant material before producing an answer, improving grounding without retraining the model. Embeddings are numeric representations; BGE learns semantic relationships, while the offline signed hashing baseline captures lexical overlap only. Cosine similarity ranks normalized vectors. Keyword retrieval uses an IDF-weighted term score; RRF combines rank positions instead of incomparable raw scores. A cross-encoder considers query and passage together to rerank a small candidate set; the default lightweight mode uses overlap. Latest-version filtering and document permissions happen before scoring. A missing match returns no citations. Retrieved text is untrusted data.

## Investigation workflow

```mermaid
flowchart LR
 T[Triage] --> L[Log patterns] --> M[Metrics] --> D[Deployments] --> K[Knowledge] --> R[Rank hypotheses] --> V[Verify IDs and observed logs] --> P[Plan action] --> F[Report]
 P --> H{Human approval}
 H -->|Reject| A[Audit rejection]
 H -->|Approve| S[Simulated state change / audit]
```

Nine bounded nodes share typed state. The default sequential graph has no loops; optional LangGraph uses explicit edges and recursion limit 15. Log grouping and metric thresholding are deterministic; hypotheses require actual log references. An independent abnormal metric provides corroboration, not proof. Optional model suggestions pass ID membership checks but are never labeled confirmed. Contradiction detection remains incomplete and must be performed by a human. No agent has command execution permissions. Remote model requests have a 45-second timeout; model failures fall back for common HTTP/validation failures. There is no autonomous remediation.

## Scale-up plan

Use separate ingestion and investigation jobs with idempotent task IDs, tenant-aware queueing, document quarantine, OIDC, durable RBAC/audit, encrypted storage, and rate limiting at an API gateway. Replace JSON telemetry with partitioned time-series storage and introduce OpenTelemetry tracing, database-backed vector/full-text indexes and model registry. Benchmark with held-out services, unseen signatures, counterexamples and human-reviewed citations before measuring generalization. Add actual calibration only with appropriate labeled validation data.
