from __future__ import annotations

from pathlib import Path


class KnowledgeBase:
    def __init__(self, *, knowledge_dir: Path | None = None) -> None:
        self._knowledge_dir = knowledge_dir or Path(__file__).resolve().parent

    def load(self) -> str:
        sections: list[str] = []
        for path in sorted(self._knowledge_dir.glob("*.md")):
            sections.append(path.read_text(encoding="utf-8"))
        return "\n\n".join(sections)

