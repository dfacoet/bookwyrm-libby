import re
import time
import unicodedata
from collections.abc import Iterator
from typing import Any
from urllib.parse import quote

import requests

from .models import Book, Edition, FormatResult, Library, LibraryResult

API_URL = "https://thunder.api.overdrive.com/v2"
FORMATS = ("ebook", "audiobook")


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).casefold()
    return "".join(char for char in text if char.isalnum())


def search(library: Library, book: Book) -> Iterator[dict[str, Any]]:
    page, received = 1, 0
    while True:
        with requests.get(
            f"{API_URL}/libraries/{library.key}/media",
            params={
                "title": book.title.split(":")[0].strip(),
                "perPage": 24,
                "page": page,
            },
            headers={"User-Agent": "bookwyrm-libby/0.1", "Accept": "application/json"},
            timeout=30,
        ) as response:
            response.raise_for_status()
            data = response.json()
        batch, total = data["items"], data["totalItems"]
        if not isinstance(batch, list) or type(total) is not int or total < 0:
            raise ValueError(
                "Catalog response needs items and a non-negative totalItems."
            )
        yield from batch
        received += len(batch)
        if received >= total:
            return
        if not batch:
            raise ValueError("Catalog pagination ended before totalItems was reached.")
        page += 1
        time.sleep(0.2)


def match_basis(book: Book, item: dict[str, Any]) -> str | None:
    for media_format in item.get("formats", []):
        isbns = [media_format.get("isbn", "")]
        isbns.extend(
            identifier.get("value", "")
            for identifier in media_format.get("identifiers", [])
            if identifier.get("type") in ("ISBN", "LibraryISBN")
        )
        if set(book.isbns).intersection(normalize(isbn) for isbn in isbns):
            return "isbn"
    title = item["title"]
    author = item.get("firstCreatorName", "")
    # BookWyrm may include the subtitle in title, unlike OverDrive.
    if normalize(book.title.split(":")[0]) != normalize(title.split(":")[0]):
        return None
    if not book.author:
        return "title_only"
    authors = re.split(r"\s*[,;]\s*|\s+and\s+|\s+&\s+", book.author)
    if normalize(author) and any(
        normalize(candidate) == normalize(author) for candidate in authors
    ):
        return "title_author"
    return None


def edition_status(item: dict[str, Any]) -> str:
    for key in ("isOwned", "isAvailable", "isHoldable"):
        if item.get(key) is not None and type(item[key]) is not bool:
            raise ValueError(f"Invalid catalog {key}: expected a boolean.")
    if item.get("isOwned") is False:
        return "not_owned"
    if item.get("isAvailable") is True:
        return "available"
    if item.get("isHoldable") is True:
        return "waitlist"
    if item.get("isAvailable") is False:
        return "unavailable"
    return "unknown"


def lookup(library: Library, book: Book) -> LibraryResult:
    search_url = f"https://libbyapp.com/library/{library.key}/search/query-{quote(book.title, safe='')}"
    result = LibraryResult(
        library, search_url, {name: FormatResult("not_found") for name in FORMATS}
    )
    try:
        seen: set[str] = set()
        for item in search(library, book):
            basis = match_basis(book, item)
            if basis is None:
                continue
            kind = item["type"]["id"]
            if kind not in FORMATS:
                continue
            title_id = item["id"]
            if title_id in seen:
                continue
            seen.add(title_id)
            status = edition_status(item)
            counts = {
                key: item.get(key)
                for key in ("holdsCount", "ownedCopies", "availableCopies")
            }
            counts["estimatedWaitDays"] = (
                item.get("estimatedWaitDays") if status == "waitlist" else None
            )
            if any(
                value is not None and (type(value) is not int or value < 0)
                for value in counts.values()
            ):
                raise ValueError(
                    "Catalog copy, hold, and wait counts must be non-negative integers."
                )
            result.formats[kind].editions.append(
                Edition(
                    id=title_id,
                    title=item["title"],
                    author=item.get("firstCreatorName", ""),
                    url=f"https://libbyapp.com/library/{library.key}/title/{quote(title_id, safe='')}",
                    match_basis=basis,
                    status=status,
                    estimated_wait_days=counts["estimatedWaitDays"],
                    holds_count=counts["holdsCount"],
                    owned_copies=counts["ownedCopies"],
                    available_copies=counts["availableCopies"],
                )
            )
        priority = ("available", "waitlist", "unavailable", "unknown", "not_owned")
        for format_result in result.formats.values():
            statuses = {edition.status for edition in format_result.editions}
            format_result.status = next(
                (status for status in priority if status in statuses), "not_found"
            )
    except (
        requests.RequestException,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
    ) as error:
        result.error = str(error)
        result.formats = {name: FormatResult("error") for name in FORMATS}
    return result
