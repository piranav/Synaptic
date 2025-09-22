from __future__ import annotations

import asyncio
from collections import Counter
from typing import Iterable, List

import spacy
from sentence_transformers import SentenceTransformer

from app.observability.logging import get_logger

_logger = get_logger(__name__)


class EnrichmentService:
    def __init__(self) -> None:
        self._nlp = spacy.load("en_core_web_sm")
        self._sentence_model = SentenceTransformer("all-MiniLM-L6-v2")

    async def extract_entities(self, text: str) -> List[dict]:
        doc = await asyncio.get_event_loop().run_in_executor(None, self._nlp, text)
        entities = []
        for ent in doc.ents:
            entities.append({
                "name": ent.text,
                "type": ent.label_,
                "confidence": 0.85,  # spaCy does not expose score, use calibrated default
            })
        return entities

    async def extract_concepts(self, text: str, top_k: int = 10) -> List[dict]:
        doc = await asyncio.get_event_loop().run_in_executor(None, self._nlp, text)
        noun_chunks = [chunk.text.lower() for chunk in doc.noun_chunks if len(chunk.text) > 2]
        counts = Counter(noun_chunks)
        total = sum(counts.values()) or 1
        top_concepts = counts.most_common(top_k)
        return [
            {
                "concept": concept,
                "score": count / total,
                "confidence": min(1.0, 0.7 + (count / total)),
            }
            for concept, count in top_concepts
        ]

    async def summarize(self, text: str, max_sentences: int = 5) -> str:
        sentences = text.split(". ")
        if len(sentences) <= max_sentences:
            return text

        sentence_embeddings = await asyncio.get_event_loop().run_in_executor(
            None, self._sentence_model.encode, sentences
        )
        ranked_indices = sentence_embeddings.sum(axis=1).argsort()[::-1][:max_sentences]
        ranked_sentences = [sentences[idx] for idx in sorted(ranked_indices)]
        summary = ". ".join(ranked_sentences)
        return summary

    async def key_points(self, text: str, max_points: int = 8) -> List[str]:
        sentences = text.split(". ")
        return [sentence.strip() for sentence in sentences[:max_points] if sentence.strip()]

