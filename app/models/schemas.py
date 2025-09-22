from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, HttpUrl, ConfigDict


class ProcessingStatus(str, Enum):
    PENDING = "pending"
    EXTRACTING = "extracting"
    EMBEDDING = "embedding"
    ENRICHING = "enriching"
    STORING = "storing"
    COMPLETED = "completed"
    FAILED = "failed"


class VideoMetadata(BaseModel):
    model_config = ConfigDict(json_encoders={HttpUrl: str})

    video_id: str = Field(..., description="YouTube video identifier")
    title: str = Field(..., description="Video title")
    channel_title: str = Field(..., description="Channel name")
    url: HttpUrl = Field(..., description="Canonical video URL")
    duration_seconds: int = Field(..., ge=0)
    publish_date: datetime = Field(...)

    # User specific context
    user_id: str = Field(...)
    watch_time_seconds: int = Field(..., ge=0)
    liked: bool = Field(default=False)
    shared: bool = Field(default=False)
    engagement_score: float = Field(..., ge=0.0)


class Transcript(BaseModel):
    text: str
    source: str
    token_count: int


class ConceptScore(BaseModel):
    concept: str
    score: float = Field(..., ge=0.0)
    label: Optional[str] = None
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class EntityAnnotation(BaseModel):
    name: str
    type: str
    confidence: float = Field(..., ge=0.0, le=1.0)


class ProcessedContent(BaseModel):
    metadata: VideoMetadata
    transcript: Transcript
    summary: Optional[str]
    key_points: List[str]
    entities: List[EntityAnnotation]
    concepts: List[ConceptScore]
    embedding: Optional[list[float]]
    community_id: Optional[str]


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1)
    user_id: str = Field(...)


class QueryResponse(BaseModel):
    query: str
    results: list[dict]
    latency_ms: float


class StatusResponse(BaseModel):
    video_id: str
    status: ProcessingStatus
    updated_at: datetime
    message: Optional[str] = None


class OAuthToken(BaseModel):
    access_token: str
    refresh_token: str
    expires_at: datetime
    scope: str


class OAuthState(BaseModel):
    model_config = ConfigDict(json_encoders={HttpUrl: str})

    state: str
    redirect_uri: HttpUrl
    user_id: str


class MCPQuery(BaseModel):
    user_id: str
    natural_language: str
