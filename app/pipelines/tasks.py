from __future__ import annotations

import asyncio

from celery import Celery

from app.config import get_settings
from app.models.schemas import VideoMetadata
from app.observability.logging import get_logger
from app.pipelines.video_processing import process_video

_settings = get_settings()
_logger = get_logger(__name__)

celery_app = Celery(
    "pkg",
    broker=_settings.broker_url,
    backend=_settings.result_backend,
)


@celery_app.task(name="process_video")
def process_video_task(metadata_json: str) -> dict:
    metadata = VideoMetadata.model_validate_json(metadata_json)
    _logger.info("processing_video_task", video_id=metadata.video_id)
    result = asyncio.run(process_video(metadata))
    return result

