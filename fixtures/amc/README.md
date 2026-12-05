# AMC parser fixtures

One real, public monthly portfolio disclosure file per AMC adapter, under
`/fixtures/amc/<amc-slug>/`, with:

- the original file, unchanged
- `SOURCE.md`: the URL it was downloaded from, the download date and its SHA-256
- `golden.json`: the adapter's expected output, checked by the parser tests

Added in M3.
