from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_oauth_token
from app.models.schemas import ProcessingStatus, StatusResponse, VideoMetadata
from app.observability.logging import get_logger
from app.pipelines.sync import sync_youtube_history
from app.pipelines.tasks import process_video_task

router = APIRouter(prefix="/ingest", tags=["ingestion"])
_logger = get_logger(__name__)


@router.post("/video", response_model=StatusResponse)
async def ingest_video(payload: VideoMetadata) -> StatusResponse:
    try:
        process_video_task.delay(payload.model_dump_json())
    except Exception as exc:  # pragma: no cover - defensive
        _logger.error("failed_queue_video", video_id=payload.video_id, error=str(exc))
        raise HTTPException(status_code=500, detail="Failed to queue video") from exc
    return StatusResponse(
        video_id=payload.video_id,
        status=ProcessingStatus.PENDING,
        updated_at=datetime.now(timezone.utc),
        message="Queued for processing",
    )


@router.post("/youtube/sync")
async def trigger_youtube_sync(user_id: str, token=Depends(get_oauth_token)) -> dict:
    await sync_youtube_history(user_id, token.access_token)
    return {"status": "sync_started"}

