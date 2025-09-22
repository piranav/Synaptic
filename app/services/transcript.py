from __future__ import annotations

import asyncio
import shutil
import tempfile
from pathlib import Path
from typing import Dict, Optional, Tuple

import httpx
from openai import AsyncOpenAI
from openai import OpenAIError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential
from youtube_transcript_api import (
    NoTranscriptFound,
    TranscriptsDisabled,
    YouTubeTranscriptApi,
)
from yt_dlp import YoutubeDL

from app.config import get_settings
from app.observability.logging import get_logger
from app.utils.youtube_cookies import YouTubeCookieError, ensure_cookies

_settings = get_settings()
_logger = get_logger(__name__)


class TranscriptService:
    def __init__(self) -> None:
        self._openai_client: Optional[AsyncOpenAI] = None
        self._preferred_languages = _settings.youtube_transcript_languages or ["en"]
        if _settings.youtube_cookies_file:
            raw_path = Path(_settings.youtube_cookies_file).expanduser()
            if raw_path.is_absolute():
                resolved = raw_path
            else:
                resolved = _settings.root_path / raw_path
            self._cookies_file = resolved
        else:
            self._cookies_file = None
        if (
            self._cookies_file
            and _settings.youtube_cookies_auto_export
            and not self._cookies_file.exists()
        ):
            browser = _settings.youtube_cookies_browser or "chrome"
            try:
                ensure_cookies(
                    browser=browser,
                    destination=self._cookies_file,
                    yt_dlp_binary=_settings.youtube_cookies_yt_dlp,
                )
                _logger.info(
                    "youtube_cookies_auto_exported",
                    path=str(self._cookies_file),
                    browser=browser,
                )
            except YouTubeCookieError as exc:
                _logger.warning(
                    "youtube_cookies_auto_export_failed",
                    path=str(self._cookies_file),
                    browser=browser,
                    error=str(exc),
                    hint="Run scripts/setup_youtube_cookies.py on the host or mount the cookie file into the container.",
                )

    async def fetch(
        self, video_id: str, access_token: Optional[str] = None
    ) -> Tuple[str, str, int]:
        transcript_result = await self._try_youtube_transcript(video_id)
        if transcript_result is not None:
            return transcript_result

        if access_token:
            api_result = await self._fetch_with_youtube_api(video_id, access_token)
            if api_result is not None:
                return api_result

        _logger.info("transcript_missing", video_id=video_id, reason="fallback_openai")
        return await self._fetch_with_openai(video_id)

    async def _try_youtube_transcript(self, video_id: str) -> Optional[Tuple[str, str, int]]:
        loop = asyncio.get_event_loop()
        try:
            transcripts = await loop.run_in_executor(
                None, YouTubeTranscriptApi.list_transcripts, video_id
            )
        except TranscriptsDisabled:
            return None
        except NoTranscriptFound:
            return None
        except Exception as exc:  # pragma: no cover - defensive network call
            _logger.warning(
                "transcript_fetch_error",
                video_id=video_id,
                error=str(exc),
            )
            return None

        languages = self._preferred_languages or ["en"]
        transcript = None
        try:
            transcript = transcripts.find_transcript(languages)
        except NoTranscriptFound:
            pass

        if transcript is None:
            for candidate in transcripts:
                if candidate.language_code in languages:
                    transcript = candidate
                    break

        if transcript is None and languages:
            target = languages[0]
            for candidate in transcripts:
                if getattr(candidate, "is_translatable", False):
                    try:
                        transcript = candidate.translate(target)
                        break
                    except Exception:  # pragma: no cover - translation failure
                        continue

        if transcript is None:
            return None

        data = await loop.run_in_executor(None, transcript.fetch)
        text = " ".join(segment.get("text", "") for segment in data).strip()
        token_count = len(text.split())
        return text, "youtube", token_count

    async def _fetch_with_openai(self, video_id: str) -> Tuple[str, str, int]:
        if not _settings.openai_api_key:
            raise RuntimeError(
                "OpenAI API key is not configured; set OPENAI_API_KEY to enable transcription fallback"
            )
        if self._openai_client is None:
            self._openai_client = AsyncOpenAI(api_key=_settings.openai_api_key)

        audio_path, metadata = await self._download_audio(video_id)
        try:
            text = await self._transcribe_audio_with_openai(audio_path)
            text = text.strip()
            token_count = len(text.split())
            return text, "openai", token_count
        except OpenAIError as exc:
            description = metadata.get("description") if metadata else ""
            if description:
                _logger.warning(
                    "openai_transcription_failed_using_description",
                    video_id=video_id,
                    error=str(exc),
                )
                text = description.strip()
                return text, "youtube_description", len(text.split())
            _logger.error(
                "openai_transcription_failed",
                video_id=video_id,
                error=str(exc),
            )
            raise
        finally:
            Path(audio_path).unlink(missing_ok=True)
            shutil.rmtree(Path(audio_path).parent, ignore_errors=True)

    async def _fetch_with_youtube_api(
        self, video_id: str, access_token: str
    ) -> Optional[Tuple[str, str, int]]:
        headers = {"Authorization": f"Bearer {access_token}"}
        params = {"part": "snippet", "videoId": video_id, "maxResults": 50}
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(
                    "https://www.googleapis.com/youtube/v3/captions",
                    headers=headers,
                    params=params,
                )
            response.raise_for_status()
        except Exception as exc:  # pragma: no cover - network layer
            _logger.debug(
                "youtube_captions_list_failed",
                video_id=video_id,
                error=str(exc),
            )
            return None

        data = response.json()
        items = data.get("items", [])
        if not items:
            return None

        languages = self._preferred_languages or ["en"]
        chosen: Optional[dict] = None
        for lang in languages:
            for item in items:
                snippet = item.get("snippet", {})
                if snippet.get("language") == lang:
                    chosen = item
                    break
            if chosen:
                break

        if chosen is None:
            chosen = items[0]

        caption_id = chosen.get("id")
        if not caption_id:
            return None

        download_params = {"tfmt": "vtt"}
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                download_resp = await client.get(
                    f"https://www.googleapis.com/youtube/v3/captions/{caption_id}",
                    headers=headers,
                    params=download_params,
                )
            download_resp.raise_for_status()
            text = download_resp.text.strip()
        except Exception as exc:  # pragma: no cover - network layer
            _logger.debug(
                "youtube_captions_download_failed",
                video_id=video_id,
                caption_id=caption_id,
                error=str(exc),
            )
            return None

        if not text:
            return None

        token_count = len(text.split())
        return text, "youtube_api", token_count

    async def _transcribe_audio_with_openai(self, audio_path: str) -> str:
        assert self._openai_client is not None  # for type checkers

        async def _call() -> str:
            with open(audio_path, "rb") as audio_file:
                response = await self._openai_client.audio.transcriptions.create(
                    model=_settings.openai_transcription_model,
                    file=audio_file,
                    response_format="text",
                )
            return response if isinstance(response, str) else response.text

        return await _call()

    @retry(
        retry=retry_if_exception_type(Exception),
        wait=wait_exponential(multiplier=2, min=2, max=10),
        stop=stop_after_attempt(3),
        reraise=True,
    )
    async def _download_audio(self, video_id: str) -> Tuple[str, Dict]:
        tmp_dir = Path(tempfile.mkdtemp(prefix="pkg-yt-"))
        output_path = tmp_dir / f"{video_id}.m4a"

        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": str(output_path),
            "quiet": True,
            "no_warnings": True,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "m4a",
                    "preferredquality": "192",
                }
            ],
        }
        if self._cookies_file and self._cookies_file.exists():
            ydl_opts["cookiefile"] = str(self._cookies_file)
        elif self._cookies_file:
            _logger.warning(
                "youtube_cookies_missing",
                path=str(self._cookies_file),
            )

        def _download() -> Tuple[str, dict]:
            with YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(
                    f"https://www.youtube.com/watch?v={video_id}", download=True
                )
            return str(output_path), info or {}

        return await asyncio.get_event_loop().run_in_executor(None, _download)
