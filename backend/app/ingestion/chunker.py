import re
from bisect import bisect_left, bisect_right
from collections.abc import Iterator
from dataclasses import dataclass

from backend.app.ingestion.parsers import ParsedDocument


@dataclass(frozen=True, slots=True)
class Chunk:
    chunk_index: int
    content: str
    contextual_text: str
    page_number: int | None
    section_title: str | None
    is_table: bool


def _split(text: str, size: int, overlap: int, is_table: bool) -> Iterator[str]:
    if len(text) <= size:
        if text:
            yield text
        return
    blocks = [m.end() for m in re.finditer(r"\n" if is_table else r"\n[ \t]*\n+", text)]
    sentences = [m.end() for m in re.finditer(r"(?<=[.!?])\s+", text)]
    words = [m.end() for m in re.finditer(r"\s+", text)]
    start = previous_end = 0
    while start < len(text):
        limit = min(start + size, len(text))
        end = limit
        if limit < len(text):
            for boundaries in (blocks, sentences, words):
                index = bisect_right(boundaries, limit) - 1
                if index >= 0 and boundaries[index] > max(
                    previous_end, start + overlap
                ):
                    end = boundaries[index]
                    break
        if content := text[start:end].strip():
            yield content
        if end == len(text):
            return
        target = end - overlap
        index = bisect_left(words, target)
        new_start = words[index] if index < len(words) and words[index] < end else end
        if overlap and new_start == end:
            new_start = target
        start, previous_end = new_start, end


def chunk_document(
    document: ParsedDocument, chunk_size: int = 700, chunk_overlap: int = 120
) -> list[Chunk]:
    if not 0 <= chunk_overlap < chunk_size:
        raise ValueError("Expected 0 <= chunk_overlap < chunk_size")
    chunks = []
    for segment in document.segments:
        context = [
            f"Doc: {document.filename}",
            f"Title: {document.title}",
        ]
        if segment.section_title:
            context.append(f"Section: {segment.section_title}")
        if segment.page_number is not None:
            context.append(f"Page: {segment.page_number}")
        if document.product_codes:
            context.append(f"Codes: {', '.join(document.product_codes)}")
        if document.standards:
            context.append(f"Standards: {', '.join(document.standards)}")
        prefix = " | ".join(context)
        for content in _split(
            segment.text.strip(), chunk_size, chunk_overlap, segment.is_table
        ):
            chunks.append(
                Chunk(
                    len(chunks),
                    content,
                    f"[{prefix}]\n{content}",
                    segment.page_number,
                    segment.section_title,
                    segment.is_table,
                )
            )
    return chunks
