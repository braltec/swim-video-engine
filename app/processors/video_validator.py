from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fastapi import UploadFile

from app.config import Settings
from app.exceptions import ExternalProcessError, VideoValidationError
from app.utils.process import run_process


logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class VideoStreamInfo:
    codec_name: str | None
    width: int | None
    height: int | None
    avg_frame_rate: str | None


@dataclass(frozen=True, slots=True)
class VideoProbeResult:
    duration_seconds: float
    size_bytes: int
    format_name: str | None
    video_streams: tuple[VideoStreamInfo, ...]

    @property
    def has_video_stream(self) -> bool:
        return len(self.video_streams) > 0


class FFprobeVideoInspector:
    def __init__(self, *, settings: Settings) -> None:
        self._settings = settings

    async def inspect(self, video_path: Path) -> VideoProbeResult:
        result = await run_process(
            [
                "ffprobe",
                "-v",
                "error",
                "-print_format",
                "json",
                "-show_format",
                "-show_streams",
                str(video_path),
            ],
            timeout_seconds=self._settings.ffprobe_timeout_seconds,
        )
        if result.returncode != 0:
            raise ExternalProcessError(
                "FFprobe could not inspect the video.",
                details={"stderr": result.stderr.strip()},
            )

        try:
            payload = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise ExternalProcessError("FFprobe returned invalid JSON.") from exc

        return self._parse_probe_result(payload)

    @staticmethod
    def _parse_probe_result(payload: dict[str, Any]) -> VideoProbeResult:
        format_info = payload.get("format") or {}
        raw_duration = format_info.get("duration") or 0
        raw_size = format_info.get("size") or 0

        video_streams: list[VideoStreamInfo] = []
        for stream in payload.get("streams", []):
            if stream.get("codec_type") != "video":
                continue
            video_streams.append(
                VideoStreamInfo(
                    codec_name=stream.get("codec_name"),
                    width=_int_or_none(stream.get("width")),
                    height=_int_or_none(stream.get("height")),
                    avg_frame_rate=stream.get("avg_frame_rate"),
                )
            )

        return VideoProbeResult(
            duration_seconds=float(raw_duration),
            size_bytes=int(raw_size),
            format_name=format_info.get("format_name"),
            video_streams=tuple(video_streams),
        )


class VideoValidator:
    def __init__(self, *, settings: Settings, inspector: FFprobeVideoInspector) -> None:
        self._settings = settings
        self._inspector = inspector

    async def validate_upload_metadata(self, upload: UploadFile) -> None:
        suffix = Path(upload.filename or "").suffix.lower()
        if suffix not in self._settings.allowed_extensions:
            raise VideoValidationError(
                "Unsupported video extension.",
                details={
                    "extension": suffix,
                    "allowed_extensions": list(self._settings.allowed_extensions),
                },
            )

        content_type = (upload.content_type or "").lower()
        if content_type and content_type not in self._settings.allowed_content_types:
            raise VideoValidationError(
                "Unsupported video content type.",
                details={
                    "content_type": content_type,
                    "allowed_content_types": list(self._settings.allowed_content_types),
                },
            )

    async def validate_file(self, video_path: Path) -> VideoProbeResult:
        if not video_path.exists():
            raise VideoValidationError("Uploaded video file was not persisted.")

        file_size = video_path.stat().st_size
        if file_size > self._settings.max_upload_size_bytes:
            raise VideoValidationError(
                "Video exceeds the configured upload size limit.",
                details={"max_upload_size_mb": self._settings.max_upload_size_mb},
            )

        probe = await self._inspector.inspect(video_path)
        if not probe.has_video_stream:
            raise VideoValidationError("Uploaded file does not contain a video stream.")

        if probe.duration_seconds < self._settings.min_duration_seconds:
            raise VideoValidationError(
                "Video duration is below the configured minimum.",
                details={"min_duration_seconds": self._settings.min_duration_seconds},
            )

        if probe.duration_seconds > self._settings.max_duration_seconds:
            raise VideoValidationError(
                "Video duration is above the configured maximum.",
                details={"max_duration_seconds": self._settings.max_duration_seconds},
            )

        logger.info(
            "video_validated",
            extra={
                "duration_seconds": round(probe.duration_seconds, 3),
                "size_bytes": probe.size_bytes,
                "format_name": probe.format_name,
                "video_streams": len(probe.video_streams),
            },
        )
        return probe


def _int_or_none(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None

