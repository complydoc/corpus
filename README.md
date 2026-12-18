# complydoc-corpus

Real-world, synthetic, and demo documents used to test [complydoc](https://github.com/complydoc/complydoc) against regressions, edge cases, and false positives without bloating the main repository or PyPI package.

## Rules for contributing documents

Before opening a pull request, every submitted document must satisfy all three rules:

1. **No real personal or confidential data.** Only synthetic, redacted, or demo documents are accepted. Do not upload real customer invoices, contracts, IDs, or credentials.
2. **Clear permission to redistribute publicly.** State the document origin and license (e.g. `CC0-1.0`, `MIT`, or explicit owner permission for public test use) in `case.yaml`.
3. **Reasonable file size.** Keep each document under 10 MB (ideally under 2 MB).

## Directory layout

```text
cases/
├── _template/
│   └── case.yaml
└── <category>/          # e.g. invoices, contracts, scans, hidden-text
    └── <case-id>/       # e.g. INV-01
        ├── <document>   # e.g. INV-01.pdf
        └── case.yaml
```

Each folder under `cases/<category>/<case-id>/` holds one document and a `case.yaml` describing what happened and what is expected.

## `case.yaml` schema

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | yes | Unique case identifier, matching the folder name (e.g. `INV-01`). |
| `file` | yes | Document filename inside the case folder (e.g. `INV-01.pdf`). |
| `origin` | yes | Where the document came from (e.g. `synthetic demo invoice shared by author`). |
| `license` | yes | Redistribution license (e.g. `CC0-1.0`, `MIT`). |
| `status` | yes | `active` (must pass) or `xfail` (known bug not fixed yet). |
| `observed_version` | no | `complydoc` version or commit where the issue was observed. |
| `issue` | no | Link to the tracking issue in `complydoc/complydoc`. |
| `notes` | no | Short description of observed vs expected behaviour. |
| `expect` | no | Machine-checked assertions evaluated against `cd.load(...)`. |

Supported keys under `expect`:

- `verdict`: expected `doc.verdict` (`ready`, `careful`, `stop`, or `unread`)
- `min_chars`: minimum character count of cleaned `doc.text`
- `min_removed` / `max_removed`: bounds on `doc.removed`
- `instruction`: expected boolean for `doc.instruction`
- `unread_none`: `true` to assert `doc.unread is None`
- `must_contain`: list of substrings that must remain in `doc.text`
- `must_not_contain`: list of substrings that must be masked or removed from `doc.text`

See [cases/_template/case.yaml](cases/_template/case.yaml) for a copyable starting point.

## Running locally

Validate all `case.yaml` files and file sizes (no `complydoc` install needed):

```bash
uv run pytest tests/test_validate.py
```

Run the corpus against an installed `complydoc` (for example from a local checkout):

```bash
uv run --with /path/to/complydoc pytest tests/test_corpus.py
```

Cases marked `status: xfail` report as expected failures until fixed; once fixed in `complydoc`, switch them to `status: active` so regressions fail CI.
