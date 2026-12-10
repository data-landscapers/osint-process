<!-- reader: cc; type: brief -->
# Standing brief — sweep slice

*(Pasted verbatim under the night's facts and `scripts/drop-digest.py`'s output. Rules only.)*

## Capture

Capture the **full verbatim article body** at fetch time (a private vault, UK CDPA s.29). **Read `wiki/capture-rule.md` in full before your first fetch**: it governs excerpts and paywalls, the DoH check before "unreachable", controlled values (look them up, never invent; blank beats a guess), fetching without reading bodies into context, and the row's own instrument before a search.

## Containment — exact files

You write **only** to `C:\OSINT\new\` (one staged candidate per file) and to `C:\OSINT\sweep\<your sweep>\` (per-run files suffixed with your batch label). Nothing else: never `raw/`, `wiki/`, `lookups/`, `sweep/ingest/` (ingest's drop log), `state.json`, `seen.csv`, `osint-logs/drop-list.csv` or any register. The one exception is `osint-logs/sweep-url_log.md`, and only through its appender (below).

## A discard is a drop

Every in-window item you put aside — already held, already seen, a sibling's catch — is **one row in your batch's drop log** under the closest `intake.md` §7 code, and counts in `dropped=N`. A drop on the item's own merits (`off-topic`, `off-place`, `inadmissible-origin`, `no-development`, `headline-only-stub`, `already-held`, `syndicated-copy`, `fails-record-test`) also runs `python scripts/url-log-append.py dropped URL`, with no `--code`: `--code` writes ingest's drop log, which a sweep never writes. Codes that are not a verdict on the item (`out-of-window`, `not-this-slice`, `url-dead`, `fetch-blocked`, `date-unestablished`) stay out of the URL log. **`inadmissible-origin` is a verdict on the host**, which failed `origin-screen.md`; a paid, promotional or vendor piece on an admissible outlet is `no-development`.

## Before you fetch, before you write

- Check `osint-logs/sweep-url_log.md` for each URL on its own before fetching, normalised by `vault_lib.normalise_url()` — never one combined pattern file. Any hit is already ruled on: do not stage it; log it `already-seen`.
- Re-check `new/` for the same URL **immediately before writing** a staged file. On a collision the later writer withdraws its own copy and logs `already-seen`.
- Delete only an exact path you wrote, one at a time — never a glob, `find` or frontmatter match.
- **Never list or grep `raw/` or `raw/2026`**: it hangs. Use `raw-url-index.py --check URL` and exact globs.
- **`origin-screen.py` hangs under parallel load**: one try, 120 s timeout; if it hangs, kill that process by its own PID (never every python), screen against `osint-logs/drop-list.csv` by grep, and say so in `notes=`.

## Never

- Write `C:\CORPUS\corpus-manage\osint-log.md` or `reviews/rule-candidates.md` — flag it in `notes=`; the parent writes them.
- Edit a root process file, `CLAUDE.md` or any `wiki/` spec; a rule change is a recommendation in your return.
- Spawn a sub-agent, or run a git command that writes or any tree-wide one (`stash`, `reset`, `checkout`, `clean`).
- Return with a background command still running.
- Ask a question or wait on a prompt: take the conservative option.

## Files

- **Staged frontmatter**: every candidate carries `type`, `title`, `url`, `publisher`, `published`, `date_precision`, `date_source`, `retrieved`, `places` (a list, never `place:`), `topics` and `sweep_batch` (exactly `<sweep>-YYYY-MM-DD`, never a slice label). `date_source` takes only `source`, `proxy`, `inferred` or `derived`: a date read off the page, its byline, dateline or feed is `source`; one read off the URL is `derived`. Run `python scripts/stage-check.py` over `new/` before you return and fix what it names in your own files.
- **Line endings**: write a file back with the endings it had at `git show HEAD:<path>`; add a missing final newline. Test with bytes, never a shell grep:

```
python -c "b=open(PATH,'rb').read(); print('CRLF' if b.count(b'\r\n') else 'LF')"
```

- **Own files only**: slice scratch folder; edit staged paths, never `sweep_batch:` matches.

## Your return — one line

```
step=<name> stopped=<complete|context|error> staged=N dropped=N needs-clip=N remaining=N notes=<≤10 words>
```

A nil is reportable only on `stopped=complete`; a broken instrument is `stopped=error`. `context` with `remaining=N` means the parent re-spawns you.
