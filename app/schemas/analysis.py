from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


Severity = Literal["low", "medium", "high"]
TechnicalPhase = Literal[
    "entry",
    "catch",
    "pull",
    "push",
    "recovery",
    "body_position",
    "breathing",
    "kick",
    "turn",
    "overall",
]


class VideoQuality(BaseModel):
    model_config = ConfigDict(extra="forbid")

    usable: bool
    confidence: float = Field(ge=0.0, le=1.0)
    issues: list[str]


class TechnicalFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    phase: TechnicalPhase
    issue: str
    evidence: str
    severity: Severity
    correction: str


class DrillRecommendation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    objective: str
    instructions: list[str]
    priority: Severity


class AnalysisResponse(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "title": "swim_analysis_response",
            "description": "Structured swimming technique analysis returned to n8n.",
        },
    )

    swimmer_detected: bool
    stroke: str
    overall_summary: str
    confidence: float = Field(ge=0.0, le=1.0)
    video_quality: VideoQuality
    findings: list[TechnicalFinding]
    drills: list[DrillRecommendation]
    safety_notes: list[str]
    next_analysis_suggestions: list[str]

