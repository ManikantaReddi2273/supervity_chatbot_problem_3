"""Splits FAQ markdown into chunks (## sections, recursive fallback if too long)."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

from .loader import LoadedDocument

HEADING_RE = re.compile(r"(?m)^(#{2,3})\s+(.+)$")


@dataclass(frozen=True)
class Chunk:
    id: str
    text: str
    source: str
    category: str
    heading: str


def chunk_documents(
    documents: list[LoadedDocument],
    *,
    max_section_chars: int = 1200,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
) -> list[Chunk]:
    """
    Hybrid chunking:
    1) Primary: split on Markdown ## / ### sections
    2) Fallback: recursive character split only if a section is too long
    """
    chunks: list[Chunk] = []
    for doc in documents:
        for heading, body in _split_by_markdown_headings(doc.text):
            section_text = _format_section(heading, body)
            if len(section_text) <= max_section_chars:
                pieces = [section_text]
            else:
                pieces = _recursive_character_split(
                    section_text,
                    chunk_size=chunk_size,
                    chunk_overlap=chunk_overlap,
                )

            for i, piece in enumerate(pieces):
                cleaned = piece.strip()
                if len(cleaned) < 40:
                    continue
                chunk_id = _make_chunk_id(doc.source, heading, i, cleaned)
                chunks.append(
                    Chunk(
                        id=chunk_id,
                        text=cleaned,
                        source=doc.source,
                        category=doc.category,
                        heading=heading or "Introduction",
                    )
                )
    return chunks


def _split_by_markdown_headings(text: str) -> list[tuple[str, str]]:
    matches = list(HEADING_RE.finditer(text))
    if not matches:
        return [("Introduction", text.strip())]

    sections: list[tuple[str, str]] = []

    # Content before the first ## / ###
    preface = text[: matches[0].start()].strip()
    if preface:
        sections.append(("Introduction", preface))

    for idx, match in enumerate(matches):
        heading = match.group(2).strip()
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        sections.append((heading, body))

    return sections


def _format_section(heading: str, body: str) -> str:
    if heading and heading != "Introduction":
        return f"## {heading}\n\n{body}".strip()
    return body.strip()


def _recursive_character_split(
    text: str,
    *,
    chunk_size: int,
    chunk_overlap: int,
) -> list[str]:
    """LangChain-style recursive splitter without LangChain."""
    separators = ["\n\n", "\n", " ", ""]
    return _split_recursive(text, separators, chunk_size, chunk_overlap)


def _split_recursive(
    text: str,
    separators: list[str],
    chunk_size: int,
    chunk_overlap: int,
) -> list[str]:
    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    separator = separators[0]
    next_separators = separators[1:] if len(separators) > 1 else [""]

    if separator == "":
        return _split_by_size(text, chunk_size, chunk_overlap)

    parts = text.split(separator)
    chunks: list[str] = []
    current = ""

    for part in parts:
        candidate = part if not current else f"{current}{separator}{part}"
        if len(candidate) <= chunk_size:
            current = candidate
            continue

        if current:
            chunks.append(current)
            current = ""

        if len(part) > chunk_size:
            chunks.extend(
                _split_recursive(part, next_separators, chunk_size, chunk_overlap)
            )
        else:
            current = part

    if current:
        chunks.append(current)

    return _merge_with_overlap(chunks, chunk_size, chunk_overlap)


def _split_by_size(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    step = max(chunk_size - chunk_overlap, 1)
    return [text[i : i + chunk_size] for i in range(0, len(text), step)]


def _merge_with_overlap(
    chunks: list[str],
    chunk_size: int,
    chunk_overlap: int,
) -> list[str]:
    if not chunks:
        return []

    merged: list[str] = []
    buffer = chunks[0]

    for next_chunk in chunks[1:]:
        candidate = f"{buffer}\n\n{next_chunk}".strip()
        if len(candidate) <= chunk_size:
            buffer = candidate
            continue
        merged.append(buffer)
        if chunk_overlap > 0 and len(buffer) > chunk_overlap:
            tail = buffer[-chunk_overlap:]
            buffer = f"{tail}\n\n{next_chunk}".strip()
        else:
            buffer = next_chunk

    merged.append(buffer)
    return merged


def _make_chunk_id(source: str, heading: str, index: int, text: str) -> str:
    raw = f"{source}|{heading}|{index}|{text[:64]}"
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]
    safe_source = re.sub(r"[^a-zA-Z0-9_-]+", "-", source.replace(".md", ""))
    return f"{safe_source}-{digest}"
