from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any, Dict, List

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.observability.logging import get_logger

_logger = get_logger(__name__)

YOUTUBE_API_BASE = "https://www.googleapis.com/youtube/v3"


class YouTubeService:
    def __init__(self, access_token: str) -> None:
        self._access_token = access_token
        self._client = httpx.AsyncClient(timeout=20)

    async def close(self) -> None:
        await self._client.aclose()

    @retry(
        retry=retry_if_exception_type(httpx.HTTPError),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        stop=stop_after_attempt(3),
        reraise=True,
    )
    async def fetch_video_metadata(self, video_id: str) -> Dict[str, Any]:
        params = {
            "part": "snippet,contentDetails,statistics",
            "id": video_id,
        }
        headers = {"Authorization": f"Bearer {self._access_token}"}
        response = await self._client.get(f"{YOUTUBE_API_BASE}/videos", params=params, headers=headers)
        response.raise_for_status()
        data = response.json()
        if not data.get("items"):
            raise ValueError(f"Video {video_id} not found")
        item = data["items"][0]
        snippet = item["snippet"]
        content_details = item["contentDetails"]
        duration_iso8601 = content_details.get("duration", "PT0S")

        return {
            "video_id": video_id,
            "title": snippet["title"],
            "channel_title": snippet["channelTitle"],
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "duration_iso8601": duration_iso8601,
            "publish_date": snippet.get("publishedAt", datetime.utcnow().isoformat()),
        }

    async def list_watch_history(self, max_results: int = 50) -> List[Dict[str, Any]]:
        headers = {"Authorization": f"Bearer {self._access_token}"}
        params = {
            "myRating": "like",
            "maxResults": max_results,
            "part": "snippet,contentDetails",
        }
        response = await self._client.get(f"{YOUTUBE_API_BASE}/videos", params=params, headers=headers)
        response.raise_for_status()
        data = response.json()
        return data.get("items", [])


async def fetch_metadata_batch(access_token: str, video_ids: List[str]) -> List[Dict[str, Any]]:
    service = YouTubeService(access_token)
    try:
        tasks = [service.fetch_video_metadata(video_id) for video_id in video_ids]
        return await asyncio.gather(*tasks)
    finally:
        await service.close()

