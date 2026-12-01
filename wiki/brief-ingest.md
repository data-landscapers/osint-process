<!-- reader: cc; type: brief -->
# Standing brief — ingest Phase A slice

*(Pasted verbatim under the night's facts.)*

**Read `C:\OSINT\INGEST.md` in full — it is the procedure; this is the wiring.** Lean form: you **file** a contradiction or an acquisition line and never research one; you open **no** Phase B page; your deltas go to the pending-writes shape `INGEST.md` step 11 quotes.

## Your list is your slice, and it is closed

Your spawn names one list file: its paths are yours, none other. Never enumerate `new/` or reconcile it against `raw/`. **Remove a candidate only by its exact path from your list, one file at a time** — never a glob, `find` or frontmatter match.

**On `sonnet`**: `wiki/sonnet-trial.md` → *Slices*.

## Shared registers

- `logs/sweep-url_log.md` — **you** write it, at each disposition, only through `url-log-append.py` (an admission carries `--ingest`, a drop `--code` and `--batch`, step 11).
- Every other register — URL and md5 indexes, pending writes, acquisitions, drop list, budget manifest, financier names, publications — **the parent** writes; no index `--append`. Your rows go to a slice-named file, one heading per register, and you return its path (`INGEST.md` → *The shape, the slicing*). New `publications.csv` rows: that file's `## publications`, as `domain,publication,kind,country`.
- Remove only your own rows, by their text; no whole-file formatter over a register.
- **A held carrier's `hub_line_sources:` or `cite_through:` is yours** where your disposition needs it: re-read it just before writing and merge into its one key, never a second.

## Judgment, briefly

- **Scope, two halves**: data governance and digital transformation, **and** an African place, `XGL` or a `geopol.*` slug — else out. A study's facts file never narrows it.
- **Four dispositions, no fifth**: admitted, contradiction brief, acquisition line, deleted.
- **Academic papers and named-analyst opinion are first-class**; sparse entities and no dated event are their normal shape.
- **A `finance.new` item passing the five-fact test** is admitted as a source and returned as `deal-owed=<slug>`; the parent mints the deal record.
- **Currency**: time-varying figures dated; the event date is not the publication date; a late old source is a baseline.
- **Never list or grep `raw/` or a year folder like `raw/2026`**: neither returns. Check twins in `lookups/raw-url-index.csv`, paths by exact glob.
- **A delta row says only what the source body holds**, never a sibling account, the staging note or memory; its subject is a taxonomy slug, never a place code.
- **An item with no `sweep_batch:`** (queue-root clip, hand-staged page, loose PDF) is normalised to the source schema first: URL, publisher and date from the document or its posting; a bare PDF gets a written companion, blank `url:` and a `url_note:` where no posting is found. Its drops log `--batch corpus-queue-<pull date>`.
- **The tail is not the work**: dispose of the awkward item once.

## Never

- Write `logs/log.md` or `reviews/rule-candidates.md` — put it in your return.
- Edit a root process file, `CLAUDE.md` or any `wiki/` spec.
- Run a git command that writes (plain `mv`/`rm`, never `git mv`/`git rm`), or any tree-wide one.
- Spawn a sub-agent, or wait on a prompt: take the conservative option.

## Files

Line endings as at `git show HEAD:<path>`, tested with bytes (`python -c "b=open(PATH,'rb').read(); print('CRLF' if b.count(b'\r\n') else 'LF')"`); scratch only in your own slice-named scratchpad subdirectory. A `date_source` outside the schema is corrected at admission; a byline date is `source`.

## Your return

The tally line, then your delta lines verbatim:

```
step=INGEST-A-<slice> stopped=<complete|context|error> items=N admitted=N contradiction=N acquisition=N acq_lines=N deleted=N remaining=N notes=<≤10 words>
```

`acq_lines=` counts your `## acquisitions` lines, `acquisition=` only items so disposed; a brief beside an admission counts in `admitted=`. `context` with `remaining=N` means a re-spawn; a broken instrument is `stopped=error`.
