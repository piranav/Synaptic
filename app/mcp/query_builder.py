from __future__ import annotations

import re
from dataclasses import dataclass

from app.observability.logging import get_logger

_logger = get_logger(__name__)


@dataclass
class LLMClient:
    """Interface for query generation LLM clients."""

    async def generate(self, prompt: str) -> str:  # pragma: no cover - interface contract
        raise NotImplementedError


class QueryBuilder:
    SAFE_PATTERN = re.compile(r"^(MATCH|WITH|RETURN|WHERE|UNWIND|CALL|ORDER BY|LIMIT|\s|:|\{|\}|\(|\)|,|\.|=|<|>|'|\"|\w|\$|-|\[|\])*$", re.IGNORECASE)

    TEMPLATE_PROMPT = (
        "Generate a Cypher query for the multi-tenant personal knowledge graph. "
        "Use named graph placeholder NAMED_GRAPH_PLACEHOLDER. "
        "Disallow destructive operations."
    )

    def __init__(self, llm_client: LLMClient | None = None) -> None:
        self._llm_client = llm_client

    async def build_cypher(self, natural_language: str) -> str:
        if self._llm_client:
            prompt = f"{self.TEMPLATE_PROMPT}\nUser query: {natural_language}"
            response = await self._llm_client.generate(prompt)
            query = response.strip()
        else:
            query = self._heuristic_query(natural_language)

        self._validate(query)
        return query

    def _heuristic_query(self, natural_language: str) -> str:
        lowered = natural_language.lower()
        if "community" in lowered:
            return (
                "MATCH (c:Community)<-[:BELONGS_TO_COMMUNITY]-(v:Video) "
                "RETURN c.id AS community, collect(v.title) AS videos"
            )
        if "concept" in lowered and "last" in lowered:
            return (
                "MATCH (u:User)-[w:WATCHED]->(v:Video)-[:DISCUSSES]->(c:Concept) "
                "WHERE w.timestamp > datetime() - duration('P30D') "
                "RETURN c.name AS concept, count(v) AS frequency ORDER BY frequency DESC"
            )
        return (
            "MATCH (v:Video)-[:DISCUSSES]->(c:Concept) "
            "RETURN v.title AS title, collect(c.name) AS concepts LIMIT 20"
        )

    def _validate(self, query: str) -> None:
        forbid = ["DELETE", "DETACH", "REMOVE", "DROP", "CREATE CONSTRAINT", "CREATE INDEX"]
        upper = query.upper()
        for keyword in forbid:
            if keyword in upper:
                raise ValueError(f"Forbidden Cypher keyword detected: {keyword}")
        if not self.SAFE_PATTERN.match(query):
            raise ValueError("Query failed safety pattern validation")

