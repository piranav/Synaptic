from __future__ import annotations

from typing import Dict

import networkx as nx
import numpy as np
from community import community_louvain

from app.db import neo4j, qdrant
from app.observability.logging import get_logger
from app.observability.metrics import community_refresh_seconds

_logger = get_logger(__name__)


def _cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    denom = np.linalg.norm(vec_a) * np.linalg.norm(vec_b)
    if denom == 0:
        return 0.0
    return float(np.dot(vec_a, vec_b) / denom)


def build_similarity_graph(embeddings: Dict[str, np.ndarray], threshold: float = 0.7) -> nx.Graph:
    graph = nx.Graph()
    video_ids = list(embeddings.keys())
    for idx, vid_a in enumerate(video_ids):
        vec_a = embeddings[vid_a]
        for vid_b in video_ids[idx + 1 :]:
            similarity = _cosine_similarity(vec_a, embeddings[vid_b])
            if similarity >= threshold:
                graph.add_edge(vid_a, vid_b, weight=similarity)
    return graph


def detect_communities(graph: nx.Graph) -> Dict[str, str]:
    if graph.number_of_nodes() == 0:
        return {}
    partition = community_louvain.best_partition(graph)
    return {node: f"community_{community_id}" for node, community_id in partition.items()}


async def refresh_communities(user_id: str) -> None:
    with community_refresh_seconds.time():
        try:
            embeddings = {
                point.id: np.array(point.vector)
                for point in qdrant.fetch_embeddings(user_id)
            }

            if not embeddings:
                _logger.warning("no_embeddings_found_skipping_communities", user_id=user_id)
                return

            graph = build_similarity_graph(embeddings)
            assignments = detect_communities(graph)
            await neo4j.assign_communities(assignments, user_id)
            _logger.info("communities_assigned", user_id=user_id, count=len(assignments))
        except Exception as exc:
            _logger.warning("community_detection_failed", user_id=user_id, error=str(exc))

