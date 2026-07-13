from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from pathlib import Path

from app.config import Settings
from app.exceptions import ExternalProcessError
from app.processors.video_validator import FFprobeVideoInspector
from app.utils.process import run_process


logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class ExtractedFrame:
    path: Path
    index: int
    mime_type: str = "image/jpeg"


class FFmpegFrameExtractor:
    def __init__(self, *, settings: Settings) -> None:
        self._settings = settings
        self._inspector = FFprobeVideoInspector(settings=settings)

    async def extract_frames(
        self,
        video_path: Path,
        output_dir: Path,
        *,
        requested_frame_count: int,
    ) -> list[ExtractedFrame]:
        output_dir.mkdir(parents=True, exist_ok=True)
        probe = await self._inspector.inspect(video_path)
        extraction_count = min(
            max(requested_frame_count * self._settings.frame_extract_multiplier, requested_frame_count),
            self._settings.max_extracted_frames,
        )
        fps = self._calculate_sampling_fps(probe.duration_seconds, extraction_count)
        output_pattern = output_dir / "frame_%05d.jpg"

        vf_filter = f"fps={fps:.6f},scale={self._settings.extracted_frame_width}:-2"
        result = await run_process(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(video_path),
                "-an",
                "-vf",
                vf_filter,
                "-q:v",
                "3",
                str(output_pattern),
            ],
            timeout_seconds=self._settings.ffmpeg_timeout_seconds,
        )
        if result.returncode != 0:
            raise ExternalProcessError(
                "FFmpeg could not extract frames.",
                details={"stderr": result.stderr.strip()},
            )

        frames = [
            ExtractedFrame(path=path, index=index)
            for index, path in enumerate(sorted(output_dir.glob("frame_*.jpg")), start=1)
        ]
        if not frames:
            raise ExternalProcessError("FFmpeg did not produce any frames.")

        logger.info(
            "frames_extracted",
            extra={
                "requested_frame_count": requested_frame_count,
                "extracted_frames": len(frames),
                "sampling_fps": fps,
            },
        )
        return frames

    @staticmethod
    def _calculate_sampling_fps(duration_seconds: float, extraction_count: int) -> float:
        safe_duration = max(duration_seconds, 1.0)
        fps = extraction_count / safe_duration
        return max(min(fps, 10.0), 0.05)

