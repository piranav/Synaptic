# Personal Knowledge Graph Platform

A production-oriented platform that ingests a user's social media consumption (starting with YouTube),
enriches it with ML pipelines, and exposes a queryable personal knowledge graph.

## Features
- OAuth2 onboarding with Google / YouTube and secure token storage
- Asynchronous ingestion pipeline with Celery and Redis-backed status tracking
- Transcript extraction with Whisper fallback and Gemma-based embeddings
- ML enrichment: entity detection, concept scoring, key point summarisation
- Multi-tenant graph storage (Neo4j named graphs) and vector search via Qdrant
- Natural language querying through an MCP-inspired interface with Cypher generation
- Observability via Prometheus metrics and structured logging

## Project Layout
```
app/
  api/              # FastAPI application and routers
  services/         # OAuth, YouTube, enrichment, embeddings, communities
  pipelines/        # Celery tasks, sync workflows, video processing orchestrator
  db/               # Neo4j / Qdrant / Redis integrations
  mcp/              # Query builder + executor
  models/           # Pydantic schemas
  observability/    # Logging + metrics
  utils/            # Security helpers
```

## Getting Started
1. **Clone and configure**
   ```bash
   cp .env.example .env
   # populate secrets: Google OAuth, Neo4j, Redis, RabbitMQ, token key
   ```
2. **Install dependencies**
   ```bash
   poetry install
   ```

3. **Configure OpenAI access**
   - Set `OPENAI_API_KEY` in your environment (or `.env`) with an API key that has access to
     the transcription models (default: `gpt-4o-mini-transcribe`).

4. **Run with Docker Compose**
   ```bash
   docker compose up --build
   ```
5. **Trigger OAuth**
   - Open `http://localhost:8000/auth/google/login?user_id=<your_user_id>`
   - Complete Google consent; token stored securely in Redis

6. **Initial Synchronisation**
   ```bash
   curl -X POST "http://localhost:8000/ingest/youtube/sync?user_id=<your_user_id>"
   ```
   Each discovered video is queued for processing via Celery.

7. **Query the Graph**
   ```bash
   curl -X POST http://localhost:8000/query/mcp \
     -H "Content-Type: application/json" \
     -d '{"query": "What are my top machine learning concepts?", "user_id": "<your_user_id>"}'
   ```

## Local Development
- Install dependencies with Poetry: `poetry install`
- Run API locally: `poetry run uvicorn app.api.main:app --reload`
- Launch Celery worker: `poetry run celery -A app.pipelines.tasks.celery_app worker -l info`

## Observability
- Prometheus metrics exposed on `/metrics`
- Structured logs (JSON) written to STDOUT; integrate with ELK / Loki stack

## Extending the Platform
- Implement additional social platform adapters under `app/services`
- Add new enrichment techniques by extending `EnrichmentService`
- Update ontology definitions in `ontology_schema_v1.md` and align Neo4j constraints

For architectural details see [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).
