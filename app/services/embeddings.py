from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncIterator, Optional

import numpy as np
import torch
from sentence_transformers import SentenceTransformer, __version__ as st_version
from transformers import AutoModel, AutoTokenizer

from app.config import get_settings
from app.observability.metrics import embedding_generation_seconds
from app.observability.logging import get_logger

_settings = get_settings()
_logger = get_logger(__name__)


class GemmaEmbeddingManager:
    """Context manager that loads Gemma embeddings on demand and disposes afterwards."""

    def __init__(self) -> None:
        self._model: Optional[AutoModel] = None
        self._tokenizer: Optional[AutoTokenizer] = None
        self._sentence_model: Optional[SentenceTransformer] = None
        self._device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self._hf_token = _settings.huggingface_token
        self._use_sentence_transformers = "embedding" in _settings.gemma_model

    async def __aenter__(self) -> "GemmaEmbeddingManager":
        await asyncio.get_event_loop().run_in_executor(None, self._load)
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await asyncio.get_event_loop().run_in_executor(None, self._dispose)

    def _load(self) -> None:
        if self._sentence_model or (self._model and self._tokenizer):
            return
        _logger.info("loading_gemma_model", model=_settings.gemma_model, device=str(self._device))

        token_kwargs = {}
        if self._hf_token:
            token_kwargs["token"] = self._hf_token

        try:
            if self._use_sentence_transformers:
                version_parts = tuple(int(part) for part in st_version.split(".") if part.isdigit())
                if version_parts < (5, 1, 0):
                    raise RuntimeError(
                        "sentence-transformers >= 5.1.0 is required for google/embeddinggemma-300m. "
                        f"Current version: {st_version}. Update your dependencies."
                    )
                st_kwargs = {"device": str(self._device)}
                if self._hf_token:
                    st_kwargs["use_auth_token"] = self._hf_token
                self._sentence_model = SentenceTransformer(_settings.gemma_model, **st_kwargs)
            else:
                self._tokenizer = AutoTokenizer.from_pretrained(
                    _settings.gemma_model,
                    **token_kwargs,
                )
                self._model = AutoModel.from_pretrained(
                    _settings.gemma_model,
                    **token_kwargs,
                )
                self._model.to(self._device)
                self._model.eval()
        except OSError as exc:  # pragma: no cover - hub access issues
            if "gated" in str(exc).lower() or "401" in str(exc):
                raise RuntimeError(
                    "Access to the configured Gemma model is restricted. Set HUGGINGFACE_TOKEN with permissions for the repository."
                ) from exc
            raise

    def _dispose(self) -> None:
        if self._sentence_model:
            _logger.info("disposing_gemma_sentence_model")
            self._sentence_model = None
        if self._model:
            _logger.info("disposing_gemma_model")
            del self._model
            self._model = None
        if self._tokenizer:
            del self._tokenizer
            self._tokenizer = None
        if torch.cuda.is_available():  # pragma: no cover - depends on runtime
            torch.cuda.empty_cache()

    def _embed_sync(self, text: str, prompt_name: str) -> np.ndarray:
        if self._sentence_model:
            embedding = self._sentence_model.encode(
                text,
                convert_to_numpy=True,
                normalize_embeddings=True,
                prompt_name=prompt_name,
            )
            return embedding

        if not self._model or not self._tokenizer:
            raise RuntimeError("Gemma model not loaded")

        if prompt_name == "query":
            prefix = _settings.gemma_query_prompt or ""
        else:
            prefix = _settings.gemma_document_prompt or ""
        formatted_text = f"{prefix}{text}" if prefix else text

        inputs = self._tokenizer(
            formatted_text,
            return_tensors="pt",
            truncation=True,
            max_length=512,
        ).to(self._device)
        with torch.no_grad():
            outputs = self._model(**inputs)
            embeddings = outputs.last_hidden_state.mean(dim=1)
        normalized = torch.nn.functional.normalize(embeddings, p=2, dim=1)
        return normalized.cpu().numpy()[0]

    async def embed(self, text: str, kind: str = "document") -> list[float]:
        with embedding_generation_seconds.time():
            vector = await asyncio.get_event_loop().run_in_executor(
                None, self._embed_sync, text, kind
            )
        return vector.tolist()


@asynccontextmanager
async def gemma_embedder() -> AsyncIterator[GemmaEmbeddingManager]:
    manager = GemmaEmbeddingManager()
    await manager.__aenter__()
    try:
        yield manager
    finally:
        await manager.__aexit__(None, None, None)
