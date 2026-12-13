"""Search a BookWyrm CSV export in configured Libby catalogs."""

import argparse
import csv
from datetime import datetime, timezone
from pathlib import Path
import sys
import time

from .catalog import lookup
from .inputs import read_books, read_libraries
from .models import BookResult
from .reporting import write_reports


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="BookWyrm CSV export (or a selected subset)")
    parser.add_argument("--config", type=Path, default=Path("libraries.toml"))
    parser.add_argument("--shelf", help="Exact shelf identifier or shelf_name in the CSV")
    parser.add_argument("--output", type=Path, default=Path("results"), help="Output directory")
    args = parser.parse_args()
    try:
        books = read_books(args.csv, args.shelf)
        libraries = read_libraries(args.config)
        results = []
        for book in books:
            print(f"Checking {book.title}", file=sys.stderr)
            library_results = []
            for library in libraries:
                library_results.append(lookup(library, book))
                time.sleep(0.2)
            results.append(BookResult(book, library_results))
        generated_at = datetime.now(timezone.utc).isoformat()
        write_reports(results, args.output, args.csv, args.shelf, generated_at)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"Error: {error}\n")
    print(f"Wrote {args.output / 'results.json'} and {args.output / 'results.md'}")
    if any(library.error for result in results for library in result.libraries):
        parser.exit(1, "Report saved, but some catalog lookups failed; see report for details.\n")
