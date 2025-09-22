from __future__ import annotations

import asyncio

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from app.config import get_settings
from app.db import neo4j, qdrant
from app.observability.logging import configure_logging, get_logger
from app.api.routers import auth, ingestion, query, health

settings = get_settings()
configure_logging()
logger = get_logger(__name__)

app = FastAPI(title="Personal Knowledge Graph API", version="0.1.0")

app.add_middleware(SessionMiddleware, secret_key=settings.token_encryption_key)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(ingestion.router)
app.include_router(query.router)


@app.on_event("startup")
async def startup_event() -> None:
    logger.info("startup_initializing")
    await neo4j.bootstrap_constraints()
    qdrant.bootstrap_collection()


@app.on_event("shutdown")
async def shutdown_event() -> None:
    logger.info("shutdown")


@app.get("/")
async def root() -> dict:
    return {"message": "Personal Knowledge Graph API"}


@app.get("/metrics", response_class=PlainTextResponse)
async def metrics() -> PlainTextResponse:
    data = generate_latest()
    return PlainTextResponse(data, media_type=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.api.main:app", host=settings.api_host, port=settings.api_port, reload=False)
