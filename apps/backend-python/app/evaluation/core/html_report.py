from __future__ import annotations

from html import escape
from typing import Any


def render_html_report(tables: dict[str, list[dict[str, Any]]]) -> str:
    sections = []
    for title, rows in tables.items():
        sections.append(f"<section><h2>{escape(title)}</h2>{render_table(rows)}</section>")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Chapter 5 Thesis Evaluation</title>
<style>
body{{font-family:Arial,sans-serif;max-width:1180px;margin:0 auto;padding:28px;color:#17202a;background:#f7f8fa}}
section{{background:#fff;border:1px solid #d8dee8;border-radius:8px;padding:18px;margin:18px 0}}
table{{border-collapse:collapse;width:100%;font-size:14px}}
th,td{{border:1px solid #d8dee8;padding:8px;text-align:right;vertical-align:top}}
th:first-child,td:first-child{{text-align:left}}
h1,h2{{margin-top:0}}
.note{{color:#5f6b7a}}
</style>
</head>
<body>
<h1>Chapter 5 Thesis Evaluation</h1>
<p class="note">Tables are ordered to match the thesis evaluation architecture.</p>
{''.join(sections)}
</body>
</html>"""


def render_table(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "<p>No data.</p>"
    fields = list(rows[0])
    head = "".join(f"<th>{escape(field)}</th>" for field in fields)
    body = []
    for row in rows:
        cells = "".join(f"<td>{escape(display(row.get(field)))}</td>" for field in fields)
        body.append(f"<tr>{cells}</tr>")
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def display(value: Any) -> str:
    if value is None:
        return "N/A"
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)

