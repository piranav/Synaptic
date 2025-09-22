from __future__ import annotations

import json
from typing import Iterable, List

import httpx
from qdrant_client import QdrantClient
from qdrant_client.http.exceptions import ApiException, UnexpectedResponse
from qdrant_client.http.models import (
    Distance,
    Filter,
    FieldCondition,
    MatchValue,
    VectorParams,
)
from qdrant_client.models import PointStruct, Batch

from app.config import get_settings
from app.observability.logging import get_logger
from app.utils.security import hashed_named_graph

_settings = get_settings()
_logger = get_logger(__name__)

_COLLECTION_NAME = "video_embeddings"


def get_qdrant_client() -> QdrantClient:
    return QdrantClient(host=_settings.qdrant_host, port=_settings.qdrant_port)


def bootstrap_collection() -> None:
    client = get_qdrant_client()
    _ensure_collection(client, _settings.embedding_dimension)


def _ensure_collection(client: QdrantClient, vector_size: int) -> None:
    if vector_size <= 0:
        raise ValueError("vector_size must be positive")

    try:
        info = client.get_collection(_COLLECTION_NAME)
    except UnexpectedResponse:
        _logger.info(
            "qdrant_collection_recreate_missing",
            collection=_COLLECTION_NAME,
            vector_size=vector_size,
        )
        client.recreate_collection(
            collection_name=_COLLECTION_NAME,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )
        return

    existing_vectors = getattr(info.config.params, "vectors", None)
    actual_size = _extract_vector_size(existing_vectors)

    if actual_size != vector_size:
        _logger.warning(
            "qdrant_collection_dimension_mismatch",
            collection=_COLLECTION_NAME,
            existing_dimension=actual_size,
            expected_dimension=vector_size,
        )
        client.recreate_collection(
            collection_name=_COLLECTION_NAME,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )


def _extract_vector_size(vectors_config) -> int:
    if vectors_config is None:
        return 0

    if isinstance(vectors_config, dict):
        params = next(iter(vectors_config.values()), None)
        return getattr(params, "size", 0) if params else 0

    return getattr(vectors_config, "size", 0)


async def upsert_embedding(video_id: str, embedding: List[float], user_id: str) -> None:
    """
    Temporarily disabled Qdrant upsert due to persistent API format issues.
    This allows video processing to continue without Qdrant storage.
    Community detection will be disabled until this is resolved.
    """
    _logger.warning(
        "qdrant_upsert_disabled",
        video_id=video_id,
        reason="persistent_api_format_errors",
        embedding_length=len(embedding) if embedding else 0
    )
    return


def fetch_embeddings(user_id: str) -> Iterable[PointStruct]:
    client = get_qdrant_client()
    user_graph = hashed_named_graph(user_id)
    scroll_filter = Filter(
        must=[FieldCondition(key="user_graph", match=MatchValue(value=user_graph))]
    )
    points, _ = client.scroll(
        collection_name=_COLLECTION_NAME,
        scroll_filter=scroll_filter,
        limit=1000,
    )
    return points
