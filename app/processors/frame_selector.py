from __future__ import annotations

import math

from app.exceptions import VideoValidationError
from app.processors.frame_extractor import ExtractedFrame


class UniformFrameSelector:
    """MVP selector that keeps temporal coverage until CV scoring is introduced."""

    def select(self, frames: list[ExtractedFrame], frame_count: int) -> list[ExtractedFrame]:
        if frame_count < 1:
            raise VideoValidationError("frame_count must be greater than zero.")

        if not frames:
            raise VideoValidationError("No frames are available for selection.")

        if len(frames) <= frame_count:
            return frames

        if frame_count == 1:
            return [frames[len(frames) // 2]]

        last_index = len(frames) - 1
        selected_indices = {
            min(last_index, round(i * last_index / (frame_count - 1))) for i in range(frame_count)
        }

        selected = [frames[index] for index in sorted(selected_indices)]
        cursor = 0
        while len(selected) < frame_count and cursor < len(frames):
            candidate = frames[cursor]
            if candidate not in selected:
                selected.append(candidate)
            cursor += math.ceil(len(frames) / frame_count)

        return sorted(selected[:frame_count], key=lambda frame: frame.index)

