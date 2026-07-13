from pathlib import Path

import pytest

from app.exceptions import VideoValidationError
from app.processors.frame_extractor import ExtractedFrame
from app.processors.frame_selector import UniformFrameSelector


def _frames(count: int) -> list[ExtractedFrame]:
    return [ExtractedFrame(path=Path(f"frame_{index}.jpg"), index=index) for index in range(1, count + 1)]


def test_uniform_selector_keeps_temporal_coverage() -> None:
    selected = UniformFrameSelector().select(_frames(10), 4)

    assert [frame.index for frame in selected] == [1, 4, 7, 10]


def test_uniform_selector_returns_middle_frame_when_one_is_requested() -> None:
    selected = UniformFrameSelector().select(_frames(9), 1)

    assert [frame.index for frame in selected] == [5]


def test_uniform_selector_rejects_empty_frame_list() -> None:
    with pytest.raises(VideoValidationError):
        UniformFrameSelector().select([], 3)

