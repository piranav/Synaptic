from __future__ import annotations

import asyncio
from datetime import datetime, timezone

from app.db import redis_cache
from app.models.schemas import ProcessingStatus, VideoMetadata
from app.observability.logging import get_logger
from app.pipelines.tasks import process_video_task
from app.services.youtube import YouTubeService

_logger = get_logger(__name__)


def _iso_duration_to_seconds(duration: str) -> int:
    import isodate

    return int(isodate.parse_duration(duration).total_seconds())


async def sync_youtube_history(user_id: str, access_token: str) -> None:
    service = YouTubeService(access_token)
    redis_client = await redis_cache.get_redis_client()
    try:
        history = await service.list_watch_history()
        for item in history:
            video_id = item.get("id")
            snippet = item.get("snippet", {})
            details = item.get("contentDetails", {})
            metadata = VideoMetadata(
                video_id=video_id,
                title=snippet.get("title", ""),
                channel_title=snippet.get("channelTitle", ""),
                url=f"https://www.youtube.com/watch?v={video_id}",
                duration_seconds=_iso_duration_to_seconds(details.get("duration", "PT0S")),
                publish_date=datetime.fromisoformat(snippet.get("publishedAt", datetime.now(timezone.utc).isoformat()).replace("Z", "+00:00")),
                user_id=user_id,
                watch_time_seconds=0,
                liked=True,
                shared=False,
                engagement_score=1.0,
            )
            await redis_cache.set_status(
                redis_client,
                f"status:{video_id}",
                ProcessingStatus.PENDING.value,
                ttl=3600,
            )
            process_video_task.delay(metadata.model_dump_json())
    finally:
        await service.close()
        await redis_client.close()

