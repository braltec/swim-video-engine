from __future__ import annotations

from typing import Any


class VideoEngineError(Exception):
    code = "video_engine_error"

    def __init__(
        self,
        message: str,
        *,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class VideoValidationError(VideoEngineError):
    code = "video_validation_error"


class ExternalProcessError(VideoEngineError):
    code = "external_process_error"


class OpenAIAnalysisError(VideoEngineError):
    code = "openai_analysis_error"


class AIResponseValidationError(VideoEngineError):
    code = "ai_response_validation_error"

