from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.core.vectorization.chunker import Chunker


HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$")


@dataclass(frozen=True)
class MarkdownChunk:
    content: str
    section_title: str
    section_path: list[str] = field(default_factory=list)
    section_level: int | None = None
    split_index: int = 0


@dataclass
class MarkdownSection:
    title: str
    path: list[str]
    level: int | None
    heading_prefix: str
    lines: list[str] = field(default_factory=list)

    def markdown(self) -> str:
        body = "\n".join(self.lines).strip()
        if self.heading_prefix and body:
            return f"{self.heading_prefix}\n\n{body}"
        return body or self.heading_prefix


class MarkdownChunker:
    """Chunk Markdown while preserving GOV.UK heading context."""

    def __init__(self, chunk_size: int, chunk_overlap: int):
        self.chunk_size = chunk_size
        self._fallback_chunker = Chunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap)

    def chunk(self, text: str, document_title: str) -> list[MarkdownChunk]:
        sections = self._split_sections(text=text, document_title=document_title)
        chunks: list[MarkdownChunk] = []

        for section in sections:
            markdown = section.markdown()
            if not markdown:
                continue
            if len(markdown) <= self.chunk_size:
                chunks.append(
                    MarkdownChunk(
                        content=markdown,
                        section_title=section.title,
                        section_path=section.path,
                        section_level=section.level,
                    )
                )
                continue

            for split_index, split in enumerate(self._fallback_chunker.chunk(markdown)):
                chunk_text = self._ensure_heading_context(split=split, section=section)
                chunks.append(
                    MarkdownChunk(
                        content=chunk_text,
                        section_title=section.title,
                        section_path=section.path,
                        section_level=section.level,
                        split_index=split_index,
                    )
                )

        return chunks

    def _split_sections(self, text: str, document_title: str) -> list[MarkdownSection]:
        sections: list[MarkdownSection] = []
        heading_stack: list[tuple[int, str]] = []
        current = MarkdownSection(
            title=document_title,
            path=[],
            level=None,
            heading_prefix="",
        )

        def flush() -> None:
            markdown = current.markdown()
            if markdown:
                sections.append(
                    MarkdownSection(
                        title=current.title,
                        path=list(current.path),
                        level=current.level,
                        heading_prefix=current.heading_prefix,
                        lines=list(current.lines),
                    )
                )

        for raw_line in text.splitlines():
            line = raw_line.rstrip()
            heading_match = HEADING_RE.match(line)
            if heading_match:
                flush()
                level = len(heading_match.group(1))
                title = heading_match.group(2).strip()
                heading_stack = [(item_level, item_title) for item_level, item_title in heading_stack if item_level < level]
                heading_stack.append((level, title))
                current = MarkdownSection(
                    title=title,
                    path=[item_title for _, item_title in heading_stack],
                    level=level,
                    heading_prefix=self._build_heading_prefix(heading_stack),
                )
                continue
            current.lines.append(line)

        flush()
        return sections

    def _ensure_heading_context(self, split: str, section: MarkdownSection) -> str:
        split = split.strip()
        if not section.heading_prefix or split.startswith(section.heading_prefix):
            return split
        return f"{section.heading_prefix}\n\n{split}"

    def _build_heading_prefix(self, heading_stack: list[tuple[int, str]]) -> str:
        return "\n\n".join(f"{'#' * level} {title}" for level, title in heading_stack)
