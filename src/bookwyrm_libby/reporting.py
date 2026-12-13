"""Render Markdown reports and persist JSON snapshots."""

import json
from dataclasses import asdict
from pathlib import Path
from urllib.parse import quote

from .models import BookResult, FormatResult

STATUS_LABELS = {
    "available": "Available now",
    "waitlist": "Waitlist",
    "unavailable": "Unavailable (not currently holdable)",
    "not_owned": "Not owned",
    "unknown": "Availability unknown",
}


def markdown_text(text: str) -> str:
    text = " ".join(text.split())
    for char in ("\\", "`", "*", "_", "{", "}", "[", "]", "<", ">", "|"):
        text = text.replace(char, "\\" + char)
    return text


def markdown_link(text: str, url: str) -> str:
    safe_url = quote(url, safe=":/?#=&%+@,-._~")
    if not url.startswith(("https://", "http://")):
        return markdown_text(text)
    return f"[{markdown_text(text)}]({safe_url})"


def format_cell(result: FormatResult) -> str:
    if result.status == "error":
        return "Lookup error"
    if not result.editions:
        return "No matching edition found"
    descriptions = []
    for edition in result.editions:
        label = STATUS_LABELS[edition.status]
        if edition.status == "waitlist":
            label += (
                f" (~{edition.estimated_wait_days} days)"
                if edition.estimated_wait_days is not None
                else " (wait unknown)"
            )
        if edition.holds_count is not None:
            label += f"; {edition.holds_count} holds"
        if edition.match_basis == "title_only":
            label += "; title-only match, verify author"
        descriptions.append(markdown_link(label, edition.url))
    return "<br>".join(descriptions)


def render_markdown(results: list[BookResult], generated_at: str) -> str:
    sections = [
        f"""# BookWyrm books on Libby

Checked: {generated_at}

Wait times are catalog estimates, not your personal queue position.
'No matching edition found' is not proof that a library lacks the book.
"""
    ]
    for result in results:
        sections.append(f"""## {markdown_link(result.book.title, result.book.url)}

Author: {markdown_text(result.book.author) or "Not supplied"}

| Library | Ebook | Audiobook |
| --- | --- | --- |""")
        for library in result.libraries:
            sections.append(
                f"| {markdown_link(library.library.name, library.search_url)} "
                f"| {format_cell(library.formats['ebook'])} "
                f"| {format_cell(library.formats['audiobook'])} |"
            )
        sections.append("")
        for library in result.libraries:
            if library.error:
                sections.extend(
                    [
                        f"Lookup error at {markdown_text(library.library.name)}: {markdown_text(library.error)}",
                        "",
                    ]
                )
    return "\n".join(sections)


def write_reports(
    results: list[BookResult],
    output: Path,
    source_csv: Path,
    shelf: str | None,
    generated_at: str,
) -> None:
    snapshot = {
        "schema_version": 1,
        "generated_at": generated_at,
        "source_csv": str(source_csv),
        "shelf": shelf,
        "books": [asdict(result) for result in results],
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "results.json").write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output / "results.md").write_text(
        render_markdown(results, generated_at), encoding="utf-8"
    )
