from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Tuple

from authlib.integrations.starlette_client import OAuth
from fastapi import Request
from fastapi.responses import RedirectResponse

from app.config import get_settings
from app.db import redis_cache
from app.models.schemas import OAuthToken
from app.utils.security import EncryptionManager

_settings = get_settings()
_oauth = OAuth()
_oauth.register(
    name="google",
    client_id=_settings.google_client_id,
    client_secret=_settings.google_client_secret,
    access_token_url="https://oauth2.googleapis.com/token",
    authorize_url="https://accounts.google.com/o/oauth2/v2/auth",
    api_base_url="https://www.googleapis.com/",
    client_kwargs={
        "scope": " ".join(
            [
                "https://www.googleapis.com/auth/youtube.readonly",
                "https://www.googleapis.com/auth/youtube.force-ssl",
            ]
        )
    },
)

_encryption_manager = EncryptionManager(_settings.token_encryption_key)


async def generate_authorize_redirect(request: Request, user_id: str) -> RedirectResponse:
    state = secrets.token_urlsafe(32)
    redis_client = await redis_cache.get_redis_client()
    await redis_client.set(f"oauth_state:{state}", user_id, ex=600)
    redirect_uri = str(_settings.google_redirect_uri)
    return await _oauth.google.authorize_redirect(request, redirect_uri, state=state)


async def exchange_token(request: Request) -> Tuple[str, OAuthToken]:
    state = request.query_params.get("state")
    if not state:
        raise ValueError("Missing OAuth state")
    redis_client = await redis_cache.get_redis_client()
    user_id = await redis_client.get(f"oauth_state:{state}")
    if not user_id:
        raise ValueError("OAuth state expired or unknown")
    token = await _oauth.google.authorize_access_token(request)
    expires_in = int(token.get("expires_in", 3600))
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
    oauth_token = OAuthToken(
        access_token=token["access_token"],
        refresh_token=token.get("refresh_token", ""),
        expires_at=expires_at,
        scope=token.get("scope", ""),
    )
    encrypted = _encryption_manager.encrypt(oauth_token.model_dump())
    await redis_client.set(f"oauth_token:{user_id}", encrypted, ex=expires_in)
    return user_id, oauth_token


async def fetch_token(user_id: str) -> OAuthToken | None:
    redis_client = await redis_cache.get_redis_client()
    encrypted = await redis_client.get(f"oauth_token:{user_id}")
    if not encrypted:
        return None
    token_dict = _encryption_manager.decrypt(encrypted)
    return OAuthToken(**token_dict)
