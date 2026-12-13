"""Book, library, and search result data."""

from dataclasses import dataclass, field


@dataclass
class Book:
    title: str
    author: str
    url: str = ""
    isbns: list[str] = field(default_factory=list)


@dataclass
class Library:
    name: str
    key: str


@dataclass
class Edition:
    id: str
    title: str
    author: str
    url: str
    match_basis: str
    status: str
    estimated_wait_days: int | None
    holds_count: int | None
    owned_copies: int | None
    available_copies: int | None


@dataclass
class FormatResult:
    status: str
    editions: list[Edition] = field(default_factory=list)


@dataclass
class LibraryResult:
    library: Library
    search_url: str
    formats: dict[str, FormatResult]
    error: str | None = None


@dataclass
class BookResult:
    book: Book
    libraries: list[LibraryResult]
