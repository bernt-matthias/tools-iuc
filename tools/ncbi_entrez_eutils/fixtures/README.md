# Recorded NCBI responses for the ELink tests

`ncbi_eutils_elink` calls a live external API. Its tests replay recorded
responses from this directory instead, so `planemo test` needs no network access,
no NCBI rate limit budget, and cannot be broken by NCBI dropping a link name or
letting a history server session expire.

## How a test selects a fixture

Each test sets the tool's hidden `test_fixture` parameter to a file name here.
`elink.py` then passes it to `eutils.Client`, which replays the recorded bodies
in order and never opens a connection. Without the parameter the tool queries
NCBI exactly as before, so nothing about the production path changes.

The parameter is `type="hidden"`, but a user can still set hidden parameters
through the API, so the value is treated as untrusted: `eutils.load_fixture()`
accepts a bare file name only, rejects path separators, and re-checks that the
resolved path stays inside this directory.

## Fixture format

JSON, one file per recorded request:

```json
{
    "_comment": "what this is, for humans",
    "request": { "dbfrom": "gene", "db": "nuccore", "cmd": "neighbor", "retmode": "xml", "linkname": "gene_nuccore_refseqrna", "id": "118502329" },
    "responses": [ "<raw response body, exactly as NCBI returned it>" ]
}
```

`responses` is a list because one tool invocation can send several requests
(ELink sends one per input history); they are replayed in order. The body is
recorded *before* the tool's own conversion, so replaying still exercises the
`uilist`/JSON/XML handling in `elink.py` — only the request is skipped.

NCBI `WebEnv` values name a transient history server session, so they are stored
as the placeholder `MCID_000000000000000000000000`. That is what makes the
`neighbor_history` goldens byte-stable; the old live tests needed
`lines_diff="2"` to tolerate them.

## Re-recording

```
python3 fixtures/record_elink_fixtures.py
```

The script holds the request behind each fixture, fetches all of them before
writing any file (NCBI answers HTTP 200 with an `<ERROR>` element when one of its
back ends is unhappy, so it retries), scrubs `WebEnv`, and rewrites this
directory. Refresh a fixture when a test needs data it does not have, then
re-check the recorded body before committing: it is live third party content and
may contain a changed link set, not just the IDs the test expects.

The fixtures are shipped to job destinations with
`<include path="fixtures/" type="prefix"/>` in `elink.xml`, which is what makes
fixture replay work under remote execution as well as locally.
