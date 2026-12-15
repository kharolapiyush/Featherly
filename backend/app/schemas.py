"""Response shapes. They mirror web/src/types/bird.ts and web/API_CONTRACT.md."""

from typing import Literal

from pydantic import BaseModel, Field


class PredictionOut(BaseModel):
    bird_id: int | None = Field(None, description="Species id for GET /birds/{id}")
    class_name: str
    common_name: str
    scientific_name: str | None = None
    confidence: float = Field(..., ge=0, le=1)


class PredictResponse(BaseModel):
    status: Literal["identified", "uncertain", "unrecognized"]
    predictions: list[PredictionOut]
    bird: dict | None = Field(None, description="Full BirdDetail of the top prediction when identified")
    model_version: str


class HealthResponse(BaseModel):
    status: Literal["ok", "model_not_loaded"]
    model_loaded: bool
    model_version: str | None
    num_classes: int | None
    confidence_threshold: float | None
