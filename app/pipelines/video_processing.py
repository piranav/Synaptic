from __future__ import annotations

import asyncio
from datetime import datetime, timezone

from app.db import neo4j, qdrant, redis_cache
from typing import Dict, Any
from app.models.schemas import ProcessedContent, ProcessingStatus, Transcript, VideoMetadata
from app.observability.logging import get_logger
from app.observability.metrics import processing_duration_seconds, videos_processed_total
from app.services.embeddings import gemma_embedder
from app.services.enrichment import EnrichmentService
from fastapi.encoders import jsonable_encoder
from app.services import oauth
from app.services.transcript import TranscriptService

_logger = get_logger(__name__)


class VideoProcessingPipeline:
    def __init__(self) -> None:
        self._transcript_service = TranscriptService()
        self._enrichment_service = EnrichmentService()

    async def process(self, metadata: VideoMetadata) -> Dict[str, Any]:
        redis_client = await redis_cache.get_redis_client()

        async def _set_status(status: ProcessingStatus) -> None:
            await redis_cache.set_status(
                redis_client,
                key=f"status:{metadata.video_id}",
                value=status.value,
                ttl=3600,
            )

        try:
            await _set_status(ProcessingStatus.EXTRACTING)

            with processing_duration_seconds.time():
                oauth_token = await oauth.fetch_token(metadata.user_id)
                access_token = oauth_token.access_token if oauth_token else None

                transcript_text, source, token_count = await self._transcript_service.fetch(
                    metadata.video_id, access_token
                )
                transcript_model = Transcript(
                    text=transcript_text,
                    source=source,
                    token_count=token_count,
                )

                await _set_status(ProcessingStatus.EMBEDDING)
                async with gemma_embedder() as embedder:
                    embedding = await embedder.embed(transcript_text)

                await _set_status(ProcessingStatus.ENRICHING)
                entities_task = asyncio.create_task(
                    self._enrichment_service.extract_entities(transcript_text)
                )
                concepts_task = asyncio.create_task(
                    self._enrichment_service.extract_concepts(transcript_text)
                )
                summary_task = asyncio.create_task(
                    self._enrichment_service.summarize(transcript_text)
                )
                key_points_task = asyncio.create_task(
                    self._enrichment_service.key_points(transcript_text)
                )

                entities, concepts, summary, key_points = await asyncio.gather(
                    entities_task, concepts_task, summary_task, key_points_task
                )

                processed_payload = jsonable_encoder({
                    "metadata": metadata.model_dump(mode="json"),
                    "transcript": transcript_model.model_dump(mode="json"),
                    "summary": summary,
                    "key_points": key_points,
                    "entities": entities,
                    "concepts": concepts,
                    "embedding": embedding,
                    "processed_at": datetime.now(timezone.utc).isoformat(),
                })

                await _set_status(ProcessingStatus.STORING)
                await neo4j.write_processed_video(processed_payload, metadata.user_id)
                await qdrant.upsert_embedding(metadata.video_id, embedding, metadata.user_id)

            await _set_status(ProcessingStatus.COMPLETED)
            videos_processed_total.inc()

            result = ProcessedContent(
                metadata=metadata,
                transcript=transcript_model,
                summary=summary,
                key_points=key_points,
                entities=entities,
                concepts=concepts,
                embedding=embedding,
                community_id=None,
            )

            # Convert to dict to ensure JSON serialization works for Celery
            return result.model_dump(mode="json")
        finally:
            await redis_client.close()


async def process_video(metadata: VideoMetadata) -> Dict[str, Any]:
    pipeline = VideoProcessingPipeline()
    return await pipeline.process(metadata)
