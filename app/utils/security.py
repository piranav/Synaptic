from __future__ import annotations

import base64
import hashlib
import json
from datetime import datetime
from typing import Any

from cryptography.fernet import Fernet, InvalidToken
from pydantic import BaseModel


class EncryptionManager:
    """Handles symmetric encryption for sensitive payloads."""

    def __init__(self, secret: str):
        digest = hashlib.sha256(secret.encode()).digest()
        key = base64.urlsafe_b64encode(digest)
        self._fernet = Fernet(key)

    def encrypt(self, payload: dict[str, Any]) -> str:
        token = self._fernet.encrypt(
            json.dumps(payload, default=_json_encoder).encode("utf-8")
        )
        return token.decode("utf-8")

    def decrypt(self, token: str) -> dict[str, Any]:
        try:
            decrypted = self._fernet.decrypt(token.encode("utf-8"))
        except InvalidToken as exc:  # pragma: no cover - protective guard
            raise ValueError("Invalid encryption token") from exc
        return json.loads(decrypted.decode("utf-8"))


def hashed_named_graph(user_id: str) -> str:
    """Return deterministic named graph identifier for a user."""

    digest = hashlib.sha256(user_id.encode("utf-8")).hexdigest()[:16]
    return f"user_graph_{digest}"


class TokenEnvelope(BaseModel):
    token: str
    updated_at: datetime


def _json_encoder(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    raise TypeError(f"Object of type {value.__class__.__name__} is not JSON serializable")
