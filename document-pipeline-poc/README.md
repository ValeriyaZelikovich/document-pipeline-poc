# Document Processing Pipeline POC

This repository demonstrates an event-driven document processing pipeline with:

- real NLP entity extraction using spaCy
- LLM-based entity classification using the OpenAI Python SDK
- decoupled communication through Redis/RQ queues
- per-token storage in PostgreSQL
- stale message protection using `run_id`
- progress and duration tracking
- API endpoints for status and token querying

The OpenAI Python SDK uses the Responses API as the primary interface for model calls, and the API key is configured through the `OPENAI_API_KEY` environment variable.

## Architecture

```mermaid
flowchart TD
    Client[Client / UI] --> API[API / Orchestrator]
    API --> DB[(PostgreSQL)]
    API --> EQ[Extraction Queue]
    EQ --> NLP[NLP Worker]
    NLP --> Blob[(Blob Storage / Document URL)]
    NLP --> DB
    NLP --> CQ[Classification Queue]
    CQ --> LLM1[LLM Worker 1]
    CQ --> LLM2[LLM Worker 2]
    CQ --> LLMN[LLM Worker N]
    LLM1 --> LLMAPI[External LLM API]
    LLM2 --> LLMAPI
    LLMN --> LLMAPI
    LLM1 --> DB
    LLM2 --> DB
    LLMN --> DB
    Client --> API
```

## Local Setup

```bash
cp .env.example .env
# Option A: real LLM
export OPENAI_API_KEY="your-api-key"
# or edit .env and set OPENAI_API_KEY

# Option B: local demo without LLM cost
# set USE_FAKE_LLM=true in .env

./start.sh
```

## API Usage

Process a document:

```bash
curl -X POST http://localhost:8080/process \
  -H "Content-Type: application/json" \
  -d '{"document_id":"doc-123","text":"John Smith works at Acme Corp in New York."}'
```

Check status:

```bash
curl http://localhost:8080/documents/doc-123/status
```

Query tokens:

```bash
curl 'http://localhost:8080/documents/doc-123/tokens?classification=PERSON&limit=10'
```

## Demo Scripts

Happy path:

```bash
./scripts/demo_happy_path.sh
```

Concurrent documents:

```bash
./scripts/demo_concurrent.sh
```

## Stale Message Handling

Every processing run gets a unique `run_id`. Each queue job includes `document_id`, `run_id`, and either `document_url` or `token_id`.

Before a worker updates the database, it checks the current active run for the document:

```text
message.run_id == current_document_runs.run_id
```

If the IDs do not match, the job is stale and is ignored. This prevents old workers or old queued jobs from overwriting the latest run.

## Data Model

Main tables:

- `document_runs`: document state, counters, timestamps, duration tracking
- `current_document_runs`: source of truth for latest active run per document
- `tokens`: one row per extracted token

## Cost Awareness

For local demos, set `USE_FAKE_LLM=true` to avoid LLM API costs. In production, the worker layer is the right place to add batching, rate limiting, caching, and retry policies.
