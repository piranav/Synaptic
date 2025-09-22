from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.mcp.server import execute_query
from app.models.schemas import QueryRequest, QueryResponse

router = APIRouter(prefix="/query", tags=["query"])


@router.post("/mcp", response_model=QueryResponse)
async def query_graph(payload: QueryRequest) -> QueryResponse:
    try:
        return await execute_query(payload.query, payload.user_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

