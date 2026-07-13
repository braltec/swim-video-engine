from __future__ import annotations

import shutil
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import ORJSONResponse
from pydantic import Field

from app.clients.openai_client import OpenAIAnalysisClient
from app.config import Settings, get_settings
from app.processors.frame_extractor import FFmpegFrameExtractor
from app.processors.frame_selector import UniformFrameSelector
from app.processors.video_validator import FFprobeVideoInspector, VideoValidator
from app.schemas.analysis import AnalysisResponse
from app.services.analysis_service import AnalysisService


router = APIRouter()


def build_analysis_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> AnalysisService:
    inspector = FFprobeVideoInspector(settings=settings)
    validator = VideoValidator(settings=settings, inspector=inspector)
    frame_extractor = FFmpegFrameExtractor(settings=settings)
    frame_selector = UniformFrameSelector()
    openai_client = OpenAIAnalysisClient(settings=settings)
    return AnalysisService(
        settings=settings,
        validator=validator,
        frame_extractor=frame_extractor,
        frame_selector=frame_selector,
        openai_client=openai_client,
    )


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
async def ready() -> ORJSONResponse:
    ffmpeg_path = shutil.which("ffmpeg")
    ffprobe_path = shutil.which("ffprobe")
    ready_status = ffmpeg_path is not None and ffprobe_path is not None
    return ORJSONResponse(
        status_code=200 if ready_status else 503,
        content={
            "status": "ready" if ready_status else "not_ready",
            "ffmpeg": ffmpeg_path,
            "ffprobe": ffprobe_path,
        },
    )


@router.post("/v1/analyze", response_model=AnalysisResponse)
async def analyze_video(
    video: Annotated[UploadFile, File(description="Video file sent by n8n.")],
    frame_count: Annotated[
        int,
        Form(description="Number of final frames to send to the multimodal model."),
        Field(ge=1, le=24),
    ] = 8,
    model: Annotated[
        str,
        Form(description="OpenAI model that supports image input and structured output."),
    ] = "gpt-5.6",
    temperature: Annotated[
        float,
        Form(description="Model sampling temperature."),
        Field(ge=0.0, le=2.0),
    ] = 0.2,
    service: Annotated[AnalysisService, Depends(build_analysis_service)] = None,  # type: ignore[assignment]
) -> ORJSONResponse:
    result = await service.analyze(
        upload=video,
        frame_count=frame_count,
        model=model,
        temperature=temperature,
    )
    return ORJSONResponse(content=result.model_dump(mode="json"))

