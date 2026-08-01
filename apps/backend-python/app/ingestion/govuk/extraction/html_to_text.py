from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from lxml import etree
from lxml import html as lxml_html

from app.domain.immigration.taxonomy import detect_category

BLOCK_TAG_RE = re.compile(r"(?is)<(script|style|noscript|svg|figure|img|picture|video|audio).*?>.*?</\1>")
TAG_RE = re.compile(r"(?is)<[^>]+>")
LINE_BREAK_RE = re.compile(r"(?is)</(p|div|li|h1|h2|h3|h4|h5|h6|tr|section|article|ul|ol|table)>|<br\s*/?>")
MULTI_BLANK_RE = re.compile(r"\n{3,}")
MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")
MARKDOWN_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$")

NOISE_PATTERNS = [
    re.compile(r"^back to", re.IGNORECASE),
    re.compile(r"we welcome your feedback", re.IGNORECASE),
    re.compile(r"publication feedback", re.IGNORECASE),
    re.compile(r"migrationstatsenquiries@", re.IGNORECASE),
    re.compile(r"read more about what we do", re.IGNORECASE),
    re.compile(r"official.sensitive", re.IGNORECASE),
]

TOPIC_SLUGS = {
    "what-you-need-to-do",
    "tourist-short-stay-visas",
    "work-visas",
    "student-visas",
    "family-visas",
    "eu-eea-swiss",
    "ukrainian-nationals",
    "commonwealth-british-nationals-overseas",
    "settle-in-the-uk",
    "asylum",
    "immigration-appeals",
    "arriving-in-the-uk",
}


@dataclass
class StructuredTextResult:
    text: str
    sections: list[dict] = field(default_factory=list)


def html_to_text(raw_html: str) -> str:
    return html_to_structured_text(raw_html).text


def html_to_structured_text(raw_html: str) -> StructuredTextResult:
    if not raw_html:
        return StructuredTextResult(text="")

    root = _parse_html_fragment(raw_html)
    if root is None:
        return StructuredTextResult(text=_legacy_html_to_text(raw_html))

    _drop_noise_elements(root)
    blocks = _render_children(root)
    text = _clean_markdown_blocks(blocks)
    return StructuredTextResult(text=text, sections=_extract_sections(text))


def _legacy_html_to_text(raw_html: str) -> str:
    """Regex fallback for malformed fragments lxml cannot parse."""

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


def _parse_html_fragment(raw_html: str) -> etree._Element | None:
    try:
        fragments = lxml_html.fragments_fromstring(raw_html)
    except (etree.ParserError, ValueError):
        try:
            return lxml_html.fromstring(raw_html)
        except (etree.ParserError, ValueError):
            return None

    root = etree.Element("div")
    for fragment in fragments:
        if isinstance(fragment, str):
            if fragment.strip():
                child = etree.Element("p")
                child.text = fragment
                root.append(child)
            continue
        root.append(fragment)
    return root


def _drop_noise_elements(root: etree._Element) -> None:
    for element in list(root.iter()):
        tag = _tag_name(element)
        if tag in {"script", "style", "noscript", "svg", "figure", "img", "picture", "video", "audio"}:
            parent = element.getparent()
            if parent is not None:
                parent.remove(element)


def _render_children(element: etree._Element, list_depth: int = 0) -> list[str]:
    blocks: list[str] = []
    if element.text and element.text.strip():
        blocks.append(_clean_inline_text(element.text))

    for child in element:
        blocks.extend(_render_element(child, list_depth=list_depth))
        if child.tail and child.tail.strip():
            blocks.append(_clean_inline_text(child.tail))

    return blocks


def _render_element(element: etree._Element, list_depth: int = 0) -> list[str]:
    tag = _tag_name(element)

    if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
        title = _inline_text(element)
        if not title:
            return []
        level = int(tag[1])
        return [f"{'#' * level} {title}"]

    if tag in {"p", "address"}:
        text = _inline_text(element)
        return [text] if _keep_line(text) else []

    if tag in {"ul", "ol"}:
        return _render_list(element, ordered=(tag == "ol"), list_depth=list_depth)

    if tag == "li":
        return _render_list_item(element, bullet="-", list_depth=list_depth)

    if tag == "table":
        return _render_table(element)

    if tag == "br":
        return []

    if tag in {"div", "section", "article", "main", "tbody", "thead", "blockquote"}:
        child_blocks = _render_children(element, list_depth=list_depth)
        if element.get("role") == "note" and child_blocks:
            return _prefix_note(child_blocks)
        return child_blocks

    if tag in {"tr", "td", "th"}:
        text = _inline_text(element)
        return [text] if _keep_line(text) else []

    text = _inline_text(element)
    child_blocks = _render_children(element, list_depth=list_depth)
    if child_blocks:
        return child_blocks
    return [text] if _keep_line(text) else []


def _render_list(element: etree._Element, ordered: bool, list_depth: int) -> list[str]:
    blocks: list[str] = []
    item_index = 1
    for child in element:
        if _tag_name(child) != "li":
            blocks.extend(_render_element(child, list_depth=list_depth))
            continue
        bullet = f"{item_index}." if ordered else "-"
        blocks.extend(_render_list_item(child, bullet=bullet, list_depth=list_depth))
        item_index += 1
    return blocks


def _render_list_item(element: etree._Element, bullet: str, list_depth: int) -> list[str]:
    inline_parts: list[str] = []
    nested_blocks: list[str] = []

    if element.text and element.text.strip():
        inline_parts.append(element.text)

    for child in element:
        child_tag = _tag_name(child)
        if child_tag in {"ul", "ol"}:
            nested_blocks.extend(_render_element(child, list_depth=list_depth + 1))
        else:
            inline_parts.append(_inline_text(child))
        if child.tail and child.tail.strip():
            inline_parts.append(child.tail)

    item_text = _clean_inline_text(" ".join(part for part in inline_parts if part))
    indent = "  " * list_depth
    blocks = [f"{indent}{bullet} {item_text}".rstrip()] if _keep_line(item_text) else []
    blocks.extend(nested_blocks)
    return blocks


def _render_table(element: etree._Element) -> list[str]:
    rows: list[tuple[list[str], bool]] = []
    for row in element.xpath(".//tr"):
        row_cells = row.xpath("./th|./td")
        cells = [_escape_markdown_table_cell(_inline_text(cell)) for cell in row_cells]
        cells = [cell for cell in cells if cell]
        if cells:
            rows.append((cells, any(_tag_name(cell) == "th" for cell in row_cells)))
    if not rows:
        return []

    width = max(len(cells) for cells, _ in rows)
    normalized_rows = [_pad_table_row(cells, width) for cells, _ in rows]
    header_index = next((index for index, (_, has_header) in enumerate(rows) if has_header), None)
    if header_index is None:
        header = [f"Column {index}" for index in range(1, width + 1)]
        body_rows = normalized_rows
    else:
        header = normalized_rows[header_index]
        body_rows = [
            row
            for index, row in enumerate(normalized_rows)
            if index != header_index
        ]

    return [
        _format_markdown_table_row(header),
        _format_markdown_table_row(["---"] * width),
        *[_format_markdown_table_row(row) for row in body_rows],
    ]


def _escape_markdown_table_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ").strip()


def _pad_table_row(row: list[str], width: int) -> list[str]:
    return [*row, *([""] * (width - len(row)))]


def _format_markdown_table_row(row: list[str]) -> str:
    return "| " + " | ".join(row) + " |"


def _prefix_note(blocks: list[str]) -> list[str]:
    if not blocks:
        return []
    first, *rest = blocks
    return [f"Note: {first}", *rest]


def _inline_text(element: etree._Element) -> str:
    text = element.text_content() if hasattr(element, "text_content") else "".join(element.itertext())
    return _clean_inline_text(text)


def _clean_inline_text(value: str) -> str:
    value = html.unescape(value)
    value = value.replace("\xa0", " ")
    value = MULTI_SPACE_RE.sub(" ", value)
    value = re.sub(r"\s+\.", ".", value)
    value = re.sub(r"\s+,", ",", value)
    value = re.sub(r"\(\s+", "(", value)
    value = re.sub(r"\s+\)", ")", value)
    return value.strip()


def _clean_markdown_blocks(blocks: Iterable[str]) -> str:
    cleaned_blocks: list[str] = []
    previous_was_table = False

    for block in blocks:
        line = _clean_inline_text(block)
        if not _keep_line(line):
            continue

        current_is_list = _is_list_line(line)
        current_is_table = _is_table_line(line)
        if cleaned_blocks and not (current_is_list or (current_is_table and previous_was_table)):
            cleaned_blocks.append("")

        cleaned_blocks.append(line)
        previous_was_table = current_is_table

    text = "\n".join(cleaned_blocks)
    return MULTI_BLANK_RE.sub("\n\n", text).strip()


def _extract_sections(text: str) -> list[dict]:
    sections: list[dict] = []
    heading_stack: list[tuple[int, str]] = []
    current: dict | None = None
    body_lines: list[str] = []

    def flush_current() -> None:
        nonlocal current, body_lines
        if current is None:
            return
        section_text = "\n".join(line for line in body_lines if line.strip()).strip()
        if section_text:
            current["text"] = section_text
            current["text_length"] = len(section_text)
            sections.append(current)
        current = None
        body_lines = []

    for line in text.splitlines():
        heading_match = MARKDOWN_HEADING_RE.match(line)
        if heading_match:
            flush_current()
            level = len(heading_match.group(1))
            title = heading_match.group(2).strip()
            heading_stack = [(item_level, item_title) for item_level, item_title in heading_stack if item_level < level]
            heading_stack.append((level, title))
            current = {
                "level": level,
                "title": title,
                "path": [item_title for _, item_title in heading_stack],
            }
            continue
        if current is not None:
            body_lines.append(line)

    flush_current()
    return sections


def _keep_line(line: str) -> bool:
    if not line:
        return False
    return not any(pattern.search(line) for pattern in NOISE_PATTERNS)


def _is_list_line(line: str) -> bool:
    stripped = line.lstrip()
    return stripped.startswith("- ") or bool(re.match(r"\d+\.\s+", stripped))


def _is_table_line(line: str) -> bool:
    stripped = line.strip()
    return stripped.startswith("|") and stripped.endswith("|")


def _tag_name(element: etree._Element) -> str:
    tag = element.tag
    if not isinstance(tag, str):
        return ""
    return tag.rsplit("}", 1)[-1].lower()


def build_category_paths(categories: Iterable[dict]) -> dict[int, dict]:
    categories_by_id = {
        int(category["_id"]): category
        for category in categories
        if category.get("_id") is not None
    }
    topics_by_slug = {
        _url_slug(category.get("url") or ""): {
            "topic_id": int(category["_id"]),
            "topic_name": category.get("name"),
            "topic_slug": _url_slug(category.get("url") or ""),
        }
        for category in categories_by_id.values()
        if category.get("parent_id") is None and _url_slug(category.get("url") or "") in TOPIC_SLUGS
    }

    def resolve_path(category_id: int) -> tuple[list[str], list[int]]:
        category = categories_by_id.get(category_id)
        if not category:
            return [], []

        parent_id = category.get("parent_id")
        if parent_id is None:
            return [category.get("name") or ""], [category_id]

        parent_names, parent_ids = resolve_path(int(parent_id))
        return [*parent_names, category.get("name") or ""], [*parent_ids, category_id]

    paths: dict[int, dict] = {}
    for category_id, category in categories_by_id.items():
        path, path_ids = resolve_path(category_id)
        paths[category_id] = {
            "category_id": category_id,
            "category_name": category.get("name"),
            "category_level": category.get("level"),
            "parent_category_id": category.get("parent_id"),
            "topic_id": path_ids[0] if path_ids else None,
            "topic_name": path[0] if path else None,
            "topic_slug": _url_slug(categories_by_id.get(path_ids[0], {}).get("url") or "") if path_ids else None,
            "category_path": [item for item in path if item],
            "category_path_ids": path_ids,
            "_topics_by_slug": topics_by_slug,
        }
    return paths


def apply_topic_override(record: dict, category_info: dict) -> dict:
    topics_by_slug = category_info.get("_topics_by_slug") or {}
    clean_category_info = {key: value for key, value in category_info.items() if not key.startswith("_")}
    detected_slug = detect_category(f"{record.get('title') or ''} {record.get('url') or ''}")
    detected_topic = topics_by_slug.get(detected_slug or "")
    if not detected_topic:
        return clean_category_info

    original_path = list(clean_category_info.get("category_path") or [])
    original_path_ids = list(clean_category_info.get("category_path_ids") or [])
    category_path = [detected_topic["topic_name"], *original_path[1:]]
    category_path_ids = [detected_topic["topic_id"], *original_path_ids[1:]]
    parent_category_id = (
        category_path_ids[-2]
        if len(category_path_ids) > 1
        else None
    )

    return {
        **clean_category_info,
        "topic_id": detected_topic["topic_id"],
        "topic_name": detected_topic["topic_name"],
        "topic_slug": detected_topic["topic_slug"],
        "parent_category_id": parent_category_id,
        "category_level": len(category_path_ids),
        "category_path": [item for item in category_path if item],
        "category_path_ids": [item for item in category_path_ids if item is not None],
    }


def _url_slug(url: str) -> str:
    return url.rstrip("/").rsplit("/", 1)[-1]


def default_categories_path(input_path: Path) -> Path:
    return input_path.with_name(input_path.stem + "_categories.jsonl")


def convert_records(
    records: Iterable[dict],
    min_chars: int,
    categories_by_id: dict[int, dict] | None = None,
) -> Iterable[dict]:
    for record in records:
        raw_html = record.get("content") or ""
        structured = html_to_structured_text(raw_html)
        text = structured.text
        if len(text) < min_chars:
            continue

        output_record = {
            "title": record.get("title"),
            "url": record.get("url"),
            "type": record.get("type"),
            "category_id": record.get("category_id"),
            "text": text,
            "text_length": len(text),
            "text_format": "markdown",
            "created_at": record.get("created_at"),
            "updated_at": record.get("updated_at"),
        }
        category_id = record.get("category_id")
        if categories_by_id and category_id is not None:
            category_info = categories_by_id.get(int(category_id), {})
            output_record.update(apply_topic_override(record=record, category_info=category_info))
        if structured.sections:
            output_record["sections"] = structured.sections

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
    categories_path = default_categories_path(input_path)
    categories_by_id = build_category_paths(read_jsonl(categories_path)) if categories_path.exists() else {}
    output_rows = convert_records(source_rows, min_chars=min_chars, categories_by_id=categories_by_id)
    kept = write_jsonl(output_path, output_rows)
    return {
        "input_path": str(input_path),
        "output_path": str(output_path),
        "categories_path": str(categories_path) if categories_path.exists() else None,
        "input_records": len(source_rows),
        "output_records": kept,
    }
