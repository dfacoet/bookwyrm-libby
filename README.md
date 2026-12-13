# BookWyrm → Libby

Search a BookWyrm CSV export across your Libby libraries and write JSON
results plus a Markdown report with ebook/audiobook availability and links.

## Run

1. Export a CSV from BookWyrm's **Settings → Export book list**.
2. Copy [`libraries.example.toml`](libraries.example.toml) to `libraries.toml`
   and enter your libraries. Use the key from `https://libbyapp.com/library/<key>`.
3. Run:

   ```sh
   uv run bookwyrm-libby bookwyrm-export.csv --shelf to-read
   ```

Omit `--shelf` for all books; it accepts an exact `shelf` or `shelf_name`.
For a list, prepare a CSV subset with the header intact.
Required columns: `title`, `author_text`.

Use `--config path.toml` or `--output directory` to change the defaults.

## Results

Each run replaces `results/results.json` and `results/results.md`.
Wait times are public catalog estimates, not your personal queue position.
Matches may be missed; use the report's manual search links to double-check.
BookWyrm's CSV records only one shelf per book, not every membership.
