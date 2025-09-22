from __future__ import annotations

import time

from app.db import neo4j
from app.mcp.query_builder import QueryBuilder
from app.models.schemas import QueryResponse
from app.observability.logging import get_logger
from app.utils.security import hashed_named_graph

_logger = get_logger(__name__)


async def execute_query(natural_language: str, user_id: str) -> QueryResponse:
    builder = QueryBuilder()
    start = time.monotonic()
    cypher = await builder.build_cypher(natural_language)
    named_graph = hashed_named_graph(user_id)
    cypher = cypher.replace("NAMED_GRAPH_PLACEHOLDER", named_graph)
    results = await neo4j.run_cypher(cypher)
    latency_ms = (time.monotonic() - start) * 1000
    _logger.info("mcp_query", user_id=user_id, latency_ms=latency_ms)
    return QueryResponse(query=natural_language, results=results, latency_ms=latency_ms)

