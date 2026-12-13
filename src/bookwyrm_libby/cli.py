"""Search a BookWyrm CSV export in configured Libby catalogs."""

import argparse
import csv
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from tqdm import tqdm

from .catalog import lookup
from .inputs import read_books, read_libraries
from .models import BookResult
from .reporting import write_reports


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "csv", type=Path, help="BookWyrm CSV export (or a selected subset)"
    )
    parser.add_argument("--config", type=Path, default=Path("libraries.toml"))
    parser.add_argument(
        "--shelf", help="Exact shelf identifier or shelf_name in the CSV"
    )
    parser.add_argument(
        "--output", type=Path, default=Path("results"), help="Output directory"
    )
    args = parser.parse_args()
    try:
        books = read_books(args.csv, args.shelf)
        libraries = read_libraries(args.config)
        results = []
        with tqdm(books, desc="Books", unit="book", disable=None) as book_bar:
            for book in book_bar:
                library_results = []
                with tqdm(
                    libraries,
                    desc=book.title,
                    unit="library",
                    leave=False,
                    disable=None,
                ) as library_bar:
                    for library in library_bar:
                        result = lookup(library, book)
                        library_results.append(result)
                        if result.error:
                            tqdm.write(
                                f"Lookup failed for {book.title!r} at {library.name}: {result.error}",
                                file=sys.stderr,
                            )
                        time.sleep(0.2)
                results.append(BookResult(book, library_results))
        generated_at = datetime.now(UTC).isoformat()
        write_reports(results, args.output, args.csv, args.shelf, generated_at)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"Error: {error}\n")
    print(f"Wrote {args.output / 'results.json'} and {args.output / 'results.md'}")
    if any(library.error for result in results for library in result.libraries):
        parser.exit(
            1,
            "Report saved, but some catalog lookups failed; see report for details.\n",
        )
