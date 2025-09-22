from __future__ import annotations

from datetime import datetime, timezone

from fastapi import Depends, HTTPException, status

from app.config import get_settings
from app.models.schemas import OAuthToken
from app.observability.logging import get_logger
from app.services import oauth

_settings = get_settings()
_logger = get_logger(__name__)


async def get_oauth_token(user_id: str) -> OAuthToken:
    token = await oauth.fetch_token(user_id)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OAuth token missing")
    if token.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="OAuth token expired")
    return token


async def get_settings_dependency():
    return _settings

