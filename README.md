# BookWyrm → Libby

Search a BookWyrm CSV export across your Libby libraries and write JSON
results plus a Markdown report with ebook/audiobook availability and links.
Uses Python 3.15+, `requests`, and [uv](https://docs.astral.sh/uv/).

## Run

1. Export a CSV from BookWyrm's **Settings → Export book list**.
2. Copy [`libraries.example.toml`](libraries.example.toml) to `libraries.toml`
   and enter your libraries. Use the key from `https://libbyapp.com/library/<key>`.
3. Run:

   ```sh
   uv run bookwyrm-libby bookwyrm-export.csv --shelf to-read
   ```

Omit `--shelf` for all books; it accepts an exact `shelf` or `shelf_name`.
For a list, prepare a CSV subset with the header intact. BookWyrm's CSV
records only one shelf per book, so filtering cannot recover every membership.
Required columns: `title`, `author_text`. Optional: `remote_id`, `isbn_10`, `isbn_13`.

Use `--config path.toml` or `--output directory` to change the defaults.
`uv run python -m bookwyrm_libby ...` also works.

## Results and caveats

Each run replaces `results/results.json` and `results/results.md`.
The JSON includes timestamps, matched editions, per-library/format status,
copy and hold counts, wait estimates, and lookup errors. The Markdown shows
all matches and links to editions and manual searches.

- Statuses: `available`, `waitlist`, `unavailable`, `not_owned`, `not_found`,
  `unknown`, or `error`. Format summaries prefer available editions, then holds.
- Matching uses ISBNs within title search results, otherwise normalized title
  and author. Subtitles after `:` are ignored. Missing authors produce labeled
  title-only matches. Different spellings/titles may be missed; verify manually.
- No sign-in is needed. Wait times are public estimates, not your queue position
  or card eligibility. The unofficial OverDrive API may change.
- Requests have a 30-second timeout and a short pause between pages/lookups.
  Failures go to stderr and the reports; partial results are saved with a nonzero exit.
- Default config, export, and output paths are gitignored. Keep reading history private.

## Code

[`cli.py`](src/bookwyrm_libby/cli.py) handles the command line;
[`inputs.py`](src/bookwyrm_libby/inputs.py) reads CSV/TOML;
[`catalog.py`](src/bookwyrm_libby/catalog.py) searches and matches;
[`reporting.py`](src/bookwyrm_libby/reporting.py) writes reports.
Shared data classes are in [`models.py`](src/bookwyrm_libby/models.py).
