# Portfolio and interview preparation

## Resume bullets (accurate to this release)

- Built IncidentIQ, a FastAPI/SQLAlchemy incident investigation platform with a responsive browser UI, role-based access, source-linked hypotheses, and human-approved simulated remediation.
- Implemented permission-filtered dense/keyword retrieval, reciprocal rank fusion, document versioning, and a nine-stage evidence investigation workflow with optional neural embedding and LLM provider paths.
- Generated reproducible synthetic telemetry for seven services and ten failure categories, and measured retrieval and rule-based RCA on a 50-case known-signature benchmark.
- Added Alembic migrations, integration tests, PDF/Markdown/JSON reporting, Prometheus instrumentation, and Docker/CI configuration.

Do not claim production usage, enterprise-scale performance, neural model test results, or a measured improvement over a standalone LLM.

## Presentation outline (7 slides)

1. Problem — fragmented observability and knowledge make incident investigations expensive.
2. Product — simulated service health, investigation, evidence links, approval, report.
3. Architecture — modular monolith, storage, retrieval, workflow, human oversight.
4. RAG — permissions, dense + sparse, RRF, reranking, traceable chunk IDs.
5. RCA — deterministic signatures + independent metrics; optional LLM, no false certainty.
6. Evaluation — actual known-signature baseline; discuss overlap and lack of held-out generalization.
7. Engineering trade-offs — offline frontend, SQLite verification, production roadmap.

## Five-minute demo

- 0:00–0:35: Sign in; explain the seven-service synthetic topology.
- 0:35–1:15: Trigger payment pool exhaustion, view error logs and health.
- 1:15–2:30: Run investigation; show workflow steps, metric anomaly and source links. Say why corroborated is not confirmed.
- 2:30–3:10: Ask the evidence assistant about logs and show a runbook source.
- 3:10–4:00: Propose and approve sandbox restart, show audit and export PDF.
- 4:00–5:00: Run benchmark; explain known-signature limitations and next steps for production.

## Technical interview Q&A

**Why RAG instead of fine-tuning?** Retrieval brings current, permission-filtered documents into the investigation, with sources and updates independent of model weights. Fine-tuning may help behavior but does not guarantee current factual knowledge.

**How do embeddings and vector databases work?** Embeddings map text to numeric vectors. Similarity search ranks related passages. The offline hash vector is a lexical baseline; BGE is a learned semantic encoder. The MVP persists vectors in JSON and computes exact similarity in Python; pgvector and ANN indexing are a scale-up option.

**Why combine sparse and dense search?** Sparse search is good at precise exception identifiers; learned dense embeddings can recognize paraphrases. RRF fuses ranked lists by reciprocal rank, avoiding score normalization. Cross-encoder reranking scores query/document pairs more precisely at added cost.

**How do your agents communicate?** Each node updates explicit state containing evidence, steps, patterns and hypotheses. Edges define a bounded order. LangGraph is an optional orchestrator; the native mode executes the same nodes sequentially.

**How do you reduce hallucination?** Restrict model inputs to evidence, validate structured outputs and reference membership, require log evidence, and keep model hypotheses unverified. This does not prove entailment or eliminate prompt injection.

**How do you know the root cause?** You do not know with certainty. Signature patterns and independent anomaly evidence support a hypothesis; reproduction or intervention is needed to establish causality. Synthetic cases are easier than real incidents.

**How is tenant isolation enforced?** The API obtains the user ID from a validated JWT, looks up roles on the server, filters incidents/actions by owner and filters document rows by owner or admin-shared visibility before retrieval.

**How does the UI communicate with the backend?** Same-origin fetch calls to REST endpoints; bearer JWT headers authenticate requests; JSON or file uploads carry inputs, and PDF export returns binary data.

**How do you measure retrieval?** Recall@5 is the fraction of labeled relevant documents retrieved, precision@5 the relevant count divided by five, MRR the mean reciprocal rank of the first relevant result. Here each case has one labeled relevant document. RCA accuracy is exact match of the first rule hypothesis. Citation ID validity checks existence, not factual support. Report latency as measured in the test environment.

**How would you scale?** Move ingestion/investigation to bounded workers; use pgvector plus PostgreSQL full-text search and tenancy predicates; use partitioned telemetry storage, OIDC, distributed rate limiting, and tracing. Evaluate held-out scenarios and investigate false positives before production rollout.
