from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Iterable


BLOCK_TAG_RE = re.compile(r"(?is)<(script|style|noscript|svg|figure|img|picture|video|audio).*?>.*?</\1>")
TAG_RE = re.compile(r"(?is)<[^>]+>")
LINE_BREAK_RE = re.compile(r"(?is)</(p|div|li|h1|h2|h3|h4|h5|h6|tr|section|article|ul|ol|table)>|<br\s*/?>")
MULTI_BLANK_RE = re.compile(r"\n{3,}")
MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")

NOISE_PATTERNS = [
    re.compile(r"^back to", re.IGNORECASE),
    re.compile(r"we welcome your feedback", re.IGNORECASE),
    re.compile(r"publication feedback", re.IGNORECASE),
    re.compile(r"migrationstatsenquiries@", re.IGNORECASE),
    re.compile(r"read more about what we do", re.IGNORECASE),
    re.compile(r"official.sensitive", re.IGNORECASE),
]


def html_to_text(raw_html: str) -> str:
    if not raw_html:
        return ""

    text = BLOCK_TAG_RE.sub(" ", raw_html)
    text = LINE_BREAK_RE.sub("\n", text)
    text = TAG_RE.sub(" ", text)
    text = html.unescape(text)

    lines: list[str] = []
    for line in text.splitlines():
        line = MULTI_SPACE_RE.sub(" ", line).strip()
        if not line:
            continue
        if any(pattern.search(line) for pattern in NOISE_PATTERNS):
            continue
        lines.append(line)

    cleaned = "\n".join(lines)
    return MULTI_BLANK_RE.sub("\n\n", cleaned).strip()


def convert_records(records: Iterable[dict], min_chars: int) -> Iterable[dict]:
    for record in records:
        raw_html = record.get("content") or ""
        text = html_to_text(raw_html)
        if len(text) < min_chars:
            continue

        output_record = {
            "title": record.get("title"),
            "url": record.get("url"),
            "type": record.get("type"),
            "category_id": record.get("category_id"),
            "text": text,
            "text_length": len(text),
            "created_at": record.get("created_at"),
            "updated_at": record.get("updated_at"),
        }

        if "level" in record:
            output_record["level"] = record.get("level")

        yield output_record


def read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def write_jsonl(path: Path, rows: Iterable[dict]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
            count += 1
    return count


def convert_html_jsonl_to_text(input_path: Path, output_path: Path, min_chars: int = 120) -> dict:
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    source_rows = read_jsonl(input_path)
    output_rows = convert_records(source_rows, min_chars=min_chars)
    kept = write_jsonl(output_path, output_rows)
    return {
        "input_path": str(input_path),
        "output_path": str(output_path),
        "input_records": len(source_rows),
        "output_records": kept,
    }

