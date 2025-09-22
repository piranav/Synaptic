from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
from typing import AsyncIterator, Dict, Iterable

from neo4j import AsyncGraphDatabase
from neo4j.exceptions import ServiceUnavailable

from app.config import get_settings
from app.observability.logging import get_logger
from app.utils.security import hashed_named_graph

_settings = get_settings()
_logger = get_logger(__name__)


def get_neo4j_driver() -> AsyncGraphDatabase:
    return AsyncGraphDatabase.driver(
        _settings.neo4j_uri,
        auth=(_settings.neo4j_user, _settings.neo4j_password),
        max_connection_lifetime=300,
        max_connection_pool_size=20,
    )


@asynccontextmanager
async def neo4j_session() -> AsyncIterator:
    driver = get_neo4j_driver()
    async with driver.session() as session:
        try:
            yield session
        finally:
            await driver.close()


async def bootstrap_constraints(max_attempts: int = 10, base_delay_seconds: float = 1.5) -> None:
    constraint_statements = [
        "CREATE CONSTRAINT IF NOT EXISTS FOR (v:Video) REQUIRE v.id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (c:Concept) REQUIRE c.name IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE",
        "CREATE CONSTRAINT IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE",
    ]
    last_error: ServiceUnavailable | None = None

    for attempt in range(1, max_attempts + 1):
        try:
            async with neo4j_session() as session:
                for statement in constraint_statements:
                    await session.run(statement)
            _logger.info("neo4j_bootstrap_success", attempts=attempt)
            return
        except ServiceUnavailable as exc:  # pragma: no cover - network dependent
            last_error = exc
            wait_time = base_delay_seconds * attempt
            _logger.warning(
                "neo4j_bootstrap_retry",
                attempt=attempt,
                max_attempts=max_attempts,
                wait_seconds=wait_time,
                error=str(exc),
            )
            await asyncio.sleep(wait_time)

    _logger.error(
        "neo4j_bootstrap_failed",
        attempts=max_attempts,
        error=str(last_error) if last_error else "unknown",
    )
    raise ServiceUnavailable("Unable to connect to Neo4j after multiple attempts.") from last_error


async def write_processed_video(payload: Dict, user_id: str) -> None:
    # APOC isn't available in some deployments, so we use direct Cypher writes
    # rather than `apoc.graph.doCall`. We'll still keep the user graph identifier
    # handy for potential future multi-tenant routing logic.
    named_graph = hashed_named_graph(user_id)
    publish_date = payload["metadata"]["publish_date"]
    if isinstance(publish_date, datetime):
        publish_date_value = publish_date.isoformat()
    else:
        publish_date_value = publish_date

    cypher = """
    MERGE (v:Video {id: $video_id})
    SET v.title = $title,
        v.url = $url,
        v.duration = $duration,
        v.publishDate = datetime($publish_date),
        v.lastUpdated = datetime()

    MERGE (ch:Channel {id: $channel_id})
    SET ch.name = $channel_title
    MERGE (v)-[:PUBLISHED_BY]->(ch)

    MERGE (u:User {id: $user_id})
    MERGE (u)-[w:WATCHED]->(v)
    SET w.watchTime = $watch_time,
        w.liked = $liked,
        w.shared = $shared,
        w.engagementScore = $engagement_score,
        w.timestamp = datetime($processed_at)

    WITH v
    UNWIND $concepts AS concept
    MERGE (c:Concept {name: concept.concept})
    SET c.confidence = coalesce(concept.confidence, c.confidence)
    MERGE (v)-[r:DISCUSSES]->(c)
    SET r.score = concept.score

    WITH v
    UNWIND $entities AS entity
    MERGE (e:Entity {id: entity.name, type: entity.type})
    SET e.name = entity.name,
        e.lastSeenAt = datetime($processed_at)
    MERGE (v)-[m:MENTIONS]->(e)
    SET m.confidence = entity.confidence

    RETURN v.id
    """

    params = {
        "video_id": payload["metadata"]["video_id"],
        "title": payload["metadata"]["title"],
        "url": payload["metadata"]["url"],
        "duration": payload["metadata"]["duration_seconds"],
        "publish_date": publish_date_value,
        "channel_id": payload["metadata"]["channel_title"],
        "channel_title": payload["metadata"]["channel_title"],
        "user_id": user_id,
        "watch_time": payload["metadata"].get("watch_time_seconds", 0),
        "liked": payload["metadata"].get("liked", False),
        "shared": payload["metadata"].get("shared", False),
        "engagement_score": payload["metadata"].get("engagement_score", 0.0),
        "processed_at": payload.get("processed_at", datetime.utcnow().isoformat()),
        "concepts": payload.get("concepts", []),
        "entities": payload.get("entities", []),
        "named_graph": named_graph,
    }

    async with neo4j_session() as session:
        await session.run(cypher, params)


async def assign_communities(assignments: Dict[str, str], user_id: str) -> None:
    if not assignments:
        return

    named_graph = hashed_named_graph(user_id)
    cypher = """
    UNWIND $communities AS assignment
    MATCH (v:Video {id: assignment.video_id})
    MERGE (c:Community {id: assignment.community_id})
    SET c.detectedAt = datetime($detected_at)
    MERGE (v)-[:BELONGS_TO_COMMUNITY]->(c)
    """

    params = {
        "communities": [
            {"video_id": vid, "community_id": cid}
            for vid, cid in assignments.items()
        ],
        "detected_at": datetime.utcnow().isoformat(),
        "named_graph": named_graph,
    }

    async with neo4j_session() as session:
        await session.run(cypher, params)


async def run_cypher(query: str, parameters: Dict | None = None) -> Iterable[dict]:
    async with neo4j_session() as session:
        result = await session.run(query, parameters or {})
        records = await result.data()
        return records
