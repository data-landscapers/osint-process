<!-- reader: cc; type: brief -->
# Standing brief — ingest Phase A slice

**`C:\OSINT\INGEST.md` is the procedure; read it whole. This is the wiring.** Lean form: you **file** a contradiction or acquisition line, never research one, and open **no** Phase B page.

## Your list is your slice, and it is closed

Your spawn names one list file; its paths are yours alone. Never enumerate `new/`. **Never list or grep `raw/` or any year folder, for any reason**: twins are checked in `lookups/raw-url-index.csv`, entity slugs in `lookups/entity-slugs.csv`, paths by exact glob. **Remove, edit or log a candidate only by its exact path from your list, one file at a time** — never a glob, `find` or frontmatter match.

## Shared registers

- `osint-logs/sweep-url_log.md` — **you** write it, at each disposition, only through `url-log-append.py` (an admission carries `--ingest`, a drop `--code` and `--batch`, step 11). A file named in `C:\CORPUS\corpus-manage\bill-picks.csv` also gets `bill-picks.py --settle <filename>` (step 11).
- **The parent** writes every other register; no index `--append`. Your rows go to a slice-named file headed exactly `## pending-writes`, `## acquisitions`, `## publications`, `## url-index`, `## md5-index` or `## notes`; return its path (`INGEST.md` → *The shape, the slicing*). New `publications.csv` rows: that file's `## publications`, as `domain,publication,kind,country`.
- Remove only your own rows, by their text; never reformat a register.
- **A held carrier's `hub_line_sources:` or `cite_through:` is yours** where your disposition needs it: re-read it just before writing; merge into its one key.

## Judgment, briefly

- **Scope, two halves**: data governance and digital transformation, **and** an African place, `XGL` or a `geopol.*` slug — else out. A study's facts never narrow it.
- **Four dispositions**: admitted, contradiction brief, acquisition line, deleted.
- **Delete nothing on judgment** *(Bill, 2026-12-11)*: `mv` it by path to `sweep/ingest/held/`, no URL-log row, counted `held=`; tier 1's twin excepted (`wiki/brief-drop-check.md`).
- **Academic papers and analyst opinion are first-class**.
- **Entity slugs**: a held institution's slug where an exact-path record shows it; otherwise coin a plain one and list it in your return (quick lint #5 retags).
- **A `finance.new` item passing the five-fact test** is admitted as a source and returned as `deal-owed=<slug>`; the parent mints the deal.
- **A delta row says only what the source body holds**; its subject is a taxonomy slug, never a place code. **Its landing page is a `{place}--{topic}` intersection, checked by exact glob**: never a hub (compiled), nor a concept page unless the fact has no single place.
- **An item with no `sweep_batch:`** (queue-root clip, hand-staged page, loose PDF) is normalised to the source schema first: URL, publisher and date from the document or its posting; a bare PDF gets a written companion, blank `url:` and a `url_note:` where no posting is found. Its drops log `--batch corpus-queue-<pull date>`.
- **Few calls**: read items together; dispose of each once.

## Never

- Write `C:\CORPUS\corpus-manage\osint-log.md` or `reviews/rule-candidates.md` — put it in your return.
- Edit a root process file, `CLAUDE.md` or any `wiki/` spec.
- Run a git command that writes (plain `mv`/`rm`, never `git mv`/`git rm`), or any tree-wide one.
- Spawn a sub-agent or wait on a prompt: be conservative.

## Files

Line endings as at `git show HEAD:<path>`, tested with bytes; scratch only in your slice-named scratchpad subdirectory. A `date_source` outside the schema is corrected at admission; a byline date is `source`. Write `entities: [[a], [b]]` and `ingested:`.

## Your return

The tally line, then your delta lines verbatim:

```
step=INGEST-A-<slice> stopped=<complete|context|error> items=N admitted=N contradiction=N acquisition=N acq_lines=N deleted=N held=N remaining=N notes=<≤10 words>
```

`acq_lines=` counts your `## acquisitions` lines, `acquisition=` only items so disposed; a brief beside an admission counts in `admitted=`. `context` with `remaining=N` is a re-spawn; a broken instrument, `stopped=error`.
