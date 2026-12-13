"""Read and validate BookWyrm CSV exports and library configuration."""

import csv
import re
import tomllib
from pathlib import Path

from .catalog import normalize
from .models import Book, Library


def read_books(path: Path, shelf: str | None = None) -> list[Book]:
    books: dict[tuple[str, str], Book] = {}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        headers = set(reader.fieldnames or [])
        if "title" not in headers or "author_text" not in headers:
            raise ValueError(
                "CSV must contain BookWyrm's title and author_text columns."
            )
        if shelf and not headers.intersection({"shelf", "shelf_name"}):
            raise ValueError("--shelf requires a shelf or shelf_name CSV column.")
        for line, row in enumerate(reader, 2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Malformed CSV row at line {line}.")
            if shelf and shelf not in (row.get("shelf"), row.get("shelf_name")):
                continue
            title = row["title"].strip()
            author = row["author_text"].strip()
            if not title:
                raise ValueError(f"Missing book title at CSV line {line}.")
            url = row.get("remote_id", "").strip()
            identity = (url, "") if url else (normalize(title), normalize(author))
            if identity in books:
                continue
            isbns = [
                normalize(row.get(column, ""))
                for column in ("isbn_10", "isbn_13")
                if row.get(column, "").strip()
            ]
            books[identity] = Book(title, author, url, isbns)
    if not books:
        raise ValueError("No books selected; check the CSV and --shelf filter.")
    return list(books.values())


def read_libraries(path: Path) -> list[Library]:
    with path.open("rb") as handle:
        config = tomllib.load(handle)
    entries = config.get("libraries")
    if not isinstance(entries, list) or not entries:
        raise ValueError("Config must contain at least one [[libraries]] entry.")
    if any(
        not isinstance(entry, dict)
        or not isinstance(entry.get("name"), str)
        or not entry["name"].strip()
        or not isinstance(entry.get("key"), str)
        or not re.fullmatch(r"[a-z0-9-]+", entry["key"])
        for entry in entries
    ):
        raise ValueError(
            "Libraries need a name and a key using lowercase letters, digits, or hyphens."
        )
    libraries = [Library(entry["name"].strip(), entry["key"]) for entry in entries]
    if len({library.key for library in libraries}) != len(libraries):
        raise ValueError("Duplicate library keys in config.")
    return libraries
