# Personal Knowledge Graph System Architecture

## Overview
The Personal Knowledge Graph (PKG) platform ingests social media activity (starting with YouTube),
extracts rich metadata, enriches it with ML pipelines, and stores the results in a multi-tenant
knowledge graph and vector store. Users interact with the system through a FastAPI-powered control
plane and an MCP (Model Context Protocol) query server that translates natural language into safe
graph queries.

```
┌────────────┐     ┌─────────────────┐     ┌─────────────────┐     ┌───────────────┐
│ OAuth Flow │ ─▶─ │ Ingestion Queue │ ─▶─ │ Processing Pipe │ ─▶─ │ Persist Stores │
└────────────┘     └─────────────────┘     └─────────────────┘     └───────────────┘
                                                       │                     │
                                                       ▼                     ▼
                                              ┌────────────────┐   ┌────────────────┐
                                              │ Neo4j (graphs) │   │ Qdrant (vectors)│
                                              └────────────────┘   └────────────────┘
                                                       │                     │
                                                       ▼                     ▼
                                              ┌─────────────────────┐ │ ┌────────────────┐
                                              │ MCP Query Interface │◀┘ │ Analytics Jobs │
                                              └─────────────────────┘   └────────────────┘
```

## Service Breakdown

### API Layer (`app/api`)
- `main.py`: FastAPI application exposing public REST endpoints (OAuth callbacks, processing
  triggers, MCP setup, health checks).
- `dependencies.py`: Security and caching dependencies, user tenancy enforcement.
- `routers/`: Modular routers for auth, ingestion, query, and admin functionality.

### Core Services (`app/services`)
- `oauth.py`: OAuth client wrappers (Google/YouTube) using Authlib and PKCE. Stores tokens securely.
- `youtube.py`: Asynchronous YouTube Data API + Transcript API integration with resilient retry
  policies.
- `transcript.py`: Transcript acquisition (native YouTube captions, with OpenAI Audio API fallback
  for transcription).
- `embeddings.py`: Gemma-based embedding generator with automatic resource disposal.
- `enrichment.py`: Entity extraction, topic modeling, and summary/keypoint generation.
- `communities.py`: Graph-based community detection (Louvain) and temporal analytics.

### Data Pipeline (`app/pipelines`)
- `video_processing.py`: Orchestrates per-video processing (metadata → transcript → enrichment →
  storage). Publishes status updates to Redis.
- `sync.py`: Initial history sync jobs and incremental pollers.
- `tasks.py`: Celery task definitions for long-running jobs.

### Persistence (`app/db`)
- `neo4j.py`: Async Neo4j driver manager with tenant-aware helpers and schema bootstrapping.
- `qdrant.py`: Vector store manager handling collection lifecycle and search wrappers.
- `redis_cache.py`: Redis/Sentinel client factory for caching and status tracking.

### MCP Integration (`app/mcp`)
- `query_builder.py`: Generates safe Cypher/SPARQL from natural language using LLM.
- `server.py`: Implements MCP protocol endpoints for real-time querying.

### Observability (`app/observability`)
- `logging.py`: Structured logging via `structlog`.
- `metrics.py`: Prometheus counters/histograms gauges shared across modules.
- `tracing.py`: OpenTelemetry initialization hooks.

## Data Flow
1. **Authentication**: User completes OAuth2 flow; access/refresh tokens stored encrypted in Redis.
2. **Ingestion**: History sync enqueues `video_processing` tasks per video via Celery/RabbitMQ.
3. **Processing**: Each task fetches transcripts, runs ML enrichment, generates embeddings, computes
   engagement scores.
4. **Persistence**: Results written to the tenant's named graph in Neo4j and the user's collection in
   Qdrant. Redis caches status and derived analytics.
5. **Querying**: Natural language queries hit the MCP server → query builder (LLM) → sanitized Cypher
   executed against Neo4j with named graph isolation → response returned under 500 ms target.
6. **Analytics**: Scheduled jobs refresh community detection and temporal insights, pushing updates to
   the graph and caching summary views.

## Multi-Tenancy Strategy
- **Named Graphs**: Each user mapped to `user_graph_<sha256(user_id)[:16]>` in Neo4j.
- **Vector Isolation**: Qdrant payload includes `user_hash` filter; per-user collection optional for
  large tenants.
- **Cache Namespacing**: Redis keys prefixed with hashed user IDs to prevent data bleed.

## Security Considerations
- PKCE + short-lived tokens, refresh tokens stored encrypted at rest.
- Query sanitization layer rejects destructive Cypher, enforces whitelisting of clauses.
- Audit logging for graph mutations, OAuth actions, and MCP queries.
- GDPR alignment via data export & delete tasks plus data retention policies.

## Deployment Topology
- Containerized services orchestrated via Kubernetes (Helm chart future work).
- Stateless API pods, stateful sets for Neo4j, Qdrant, Redis Sentinel, RabbitMQ.
- Horizontal scaling through Celery worker pools and API autoscaling.
- Prometheus + Grafana for monitoring, Loki for log aggregation.

## Extensibility
- Platform adapters share `BaseIngestionAdapter` interface for future integrations (X, Instagram).
- Enrichment pipeline exposes hooks for plugging in new NLP models or heuristics.
- Query templates versioned alongside ontology for evolution without downtime.
