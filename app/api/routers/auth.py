from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse

from app.api.dependencies import get_settings_dependency
from app.models.schemas import OAuthToken
from app.services import oauth

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/google/login")
async def google_login(request: Request, user_id: str, settings=Depends(get_settings_dependency)):
    return await oauth.generate_authorize_redirect(request, user_id)


@router.get("/google/callback")
async def google_callback(request: Request):
    try:
        user_id, token = await oauth.exchange_token(request)
    except Exception as exc:  # pragma: no cover - defensive
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    payload = token.model_dump(mode="json")
    payload["user_id"] = user_id
    return JSONResponse(payload)
