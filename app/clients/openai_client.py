from __future__ import annotations

import base64
import json
import logging
from pathlib import Path
from typing import Any

from openai import AsyncOpenAI, OpenAIError
from pydantic import ValidationError

from app.config import Settings
from app.exceptions import AIResponseValidationError, OpenAIAnalysisError
from app.processors.frame_extractor import ExtractedFrame
from app.schemas.analysis import AnalysisResponse


logger = logging.getLogger(__name__)


class OpenAIAnalysisClient:
    def __init__(self, *, settings: Settings) -> None:
        if not settings.openai_api_key:
            raise OpenAIAnalysisError(
                "OPENAI_API_KEY is required to analyze videos.",
                details={"environment_variable": "OPENAI_API_KEY"},
            )
        self._settings = settings
        self._client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            timeout=settings.openai_timeout_seconds,
        )

    async def analyze_frames(
        self,
        *,
        frames: list[ExtractedFrame],
        prompt: str,
        response_model: type[AnalysisResponse],
        model: str,
        temperature: float,
    ) -> AnalysisResponse:
        if not frames:
            raise OpenAIAnalysisError("At least one frame is required for analysis.")

        content: list[dict[str, Any]] = [{"type": "input_text", "text": prompt}]
        content.extend(
            {
                "type": "input_image",
                "image_url": self._image_to_data_url(frame.path, frame.mime_type),
            }
            for frame in frames
        )

        schema = response_model.model_json_schema()
        try:
            response = await self._client.responses.create(
                model=model,
                input=[
                    {
                        "role": "user",
                        "content": content,
                    }
                ],
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "swim_analysis_response",
                        "strict": True,
                        "schema": schema,
                    }
                },
                temperature=temperature,
                max_output_tokens=self._settings.openai_max_output_tokens,
            )
        except OpenAIError as exc:
            raise OpenAIAnalysisError(
                "OpenAI API request failed.",
                details={"openai_error": str(exc)},
            ) from exc

        if getattr(response, "status", None) == "incomplete":
            raise OpenAIAnalysisError(
                "OpenAI response was incomplete.",
                details={"incomplete_details": str(getattr(response, "incomplete_details", None))},
            )

        output_text = getattr(response, "output_text", None)
        if not output_text:
            raise AIResponseValidationError("OpenAI response did not contain output_text.")

        try:
            payload = json.loads(output_text)
        except json.JSONDecodeError as exc:
            raise AIResponseValidationError(
                "OpenAI response was not valid JSON.",
                details={"output_preview": output_text[:500]},
            ) from exc

        try:
            result = response_model.model_validate(payload)
        except ValidationError as exc:
            raise AIResponseValidationError(
                "OpenAI JSON did not match the analysis schema.",
                details={"validation_errors": exc.errors()},
            ) from exc

        logger.info(
            "openai_analysis_completed",
            extra={
                "model": model,
                "frame_count": len(frames),
                "response_id": getattr(response, "id", None),
            },
        )
        return result

    @staticmethod
    def _image_to_data_url(path: Path, mime_type: str) -> str:
        encoded = base64.b64encode(path.read_bytes()).decode("utf-8")
        return f"data:{mime_type};base64,{encoded}"

