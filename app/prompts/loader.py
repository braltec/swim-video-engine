from __future__ import annotations

from pathlib import Path


class PromptLoader:
    def __init__(self, *, prompt_dir: Path | None = None) -> None:
        self._prompt_dir = prompt_dir or Path(__file__).resolve().parent

    def load_master_prompt(self) -> str:
        return (self._prompt_dir / "master_prompt.md").read_text(encoding="utf-8")

