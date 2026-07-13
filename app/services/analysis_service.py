from __future__ import annotations

import logging
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Protocol
from uuid import uuid4

from fastapi import UploadFile

from app.config import Settings
from app.exceptions import VideoValidationError
from app.knowledge.library import KnowledgeBase
from app.processors.frame_extractor import ExtractedFrame
from app.prompts.loader import PromptLoader
from app.schemas.analysis import AnalysisResponse


logger = logging.getLogger(__name__)


class VideoValidatorProtocol(Protocol):
    async def validate_upload_metadata(self, upload: UploadFile) -> None: ...

    async def validate_file(self, video_path: Path) -> None: ...


class FrameExtractorProtocol(Protocol):
    async def extract_frames(
        self,
        video_path: Path,
        output_dir: Path,
        *,
        requested_frame_count: int,
    ) -> list[ExtractedFrame]: ...


class FrameSelectorProtocol(Protocol):
    def select(self, frames: list[ExtractedFrame], frame_count: int) -> list[ExtractedFrame]: ...


class OpenAIAnalysisClientProtocol(Protocol):
    async def analyze_frames(
        self,
        *,
        frames: list[ExtractedFrame],
        prompt: str,
        response_model: type[AnalysisResponse],
        model: str,
        temperature: float,
    ) -> AnalysisResponse: ...


class AnalysisService:
    def __init__(
        self,
        *,
        settings: Settings,
        validator: VideoValidatorProtocol,
        frame_extractor: FrameExtractorProtocol,
        frame_selector: FrameSelectorProtocol,
        openai_client: OpenAIAnalysisClientProtocol,
        prompt_loader: PromptLoader | None = None,
        knowledge_base: KnowledgeBase | None = None,
    ) -> None:
        self._settings = settings
        self._validator = validator
        self._frame_extractor = frame_extractor
        self._frame_selector = frame_selector
        self._openai_client = openai_client
        self._prompt_loader = prompt_loader or PromptLoader()
        self._knowledge_base = knowledge_base or KnowledgeBase()

    async def analyze(
        self,
        *,
        upload: UploadFile,
        frame_count: int,
        model: str,
        temperature: float,
    ) -> AnalysisResponse:
        normalized_frame_count = self._normalize_frame_count(frame_count)
        await self._validator.validate_upload_metadata(upload)

        self._settings.tmp_root.mkdir(parents=True, exist_ok=True)
        request_tmp_prefix = f"swim-analysis-{uuid4()}"

        with TemporaryDirectory(prefix=request_tmp_prefix, dir=self._settings.tmp_root) as tmp_dir_name:
            tmp_dir = Path(tmp_dir_name)
            video_path = tmp_dir / self._safe_video_filename(upload.filename)
            frames_dir = tmp_dir / "frames"
            frames_dir.mkdir(parents=True, exist_ok=True)

            try:
                await self._persist_upload(upload, video_path)
                await self._validator.validate_file(video_path)
                extracted_frames = await self._frame_extractor.extract_frames(
                    video_path,
                    frames_dir,
                    requested_frame_count=normalized_frame_count,
                )
                selected_frames = self._frame_selector.select(
                    extracted_frames,
                    normalized_frame_count,
                )
                prompt = self._build_prompt()
                return await self._openai_client.analyze_frames(
                    frames=selected_frames,
                    prompt=prompt,
                    response_model=AnalysisResponse,
                    model=model or self._settings.openai_default_model,
                    temperature=temperature,
                )
            finally:
                await upload.close()

    def _normalize_frame_count(self, frame_count: int) -> int:
        if frame_count < self._settings.min_frame_count:
            raise VideoValidationError(
                "frame_count is below the configured minimum.",
                details={"min_frame_count": self._settings.min_frame_count},
            )
        if frame_count > self._settings.max_frame_count:
            raise VideoValidationError(
                "frame_count is above the configured maximum.",
                details={"max_frame_count": self._settings.max_frame_count},
            )
        return frame_count

    async def _persist_upload(self, upload: UploadFile, destination: Path) -> None:
        bytes_written = 0
        with destination.open("wb") as file:
            while chunk := await upload.read(1024 * 1024):
                bytes_written += len(chunk)
                if bytes_written > self._settings.max_upload_size_bytes:
                    raise VideoValidationError(
                        "Video exceeds the configured upload size limit.",
                        details={
                            "max_upload_size_mb": self._settings.max_upload_size_mb,
                        },
                    )
                file.write(chunk)

        if bytes_written == 0:
            raise VideoValidationError("Uploaded video is empty.")

        logger.info(
            "upload_persisted",
            extra={
                "bytes_written": bytes_written,
                "suffix": destination.suffix.lower(),
            },
        )

    def _build_prompt(self) -> str:
        master_prompt = self._prompt_loader.load_master_prompt()
        knowledge = self._knowledge_base.load()
        return f"{master_prompt}\n\n## Knowledge base\n{knowledge}"

    @staticmethod
    def _safe_video_filename(filename: str | None) -> str:
        suffix = Path(filename or "upload.mp4").suffix.lower() or ".mp4"
        return f"input{suffix}"

    @staticmethod
    def cleanup_path(path: Path) -> None:
        if path.exists():
            shutil.rmtree(path, ignore_errors=True)

