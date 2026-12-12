<!-- reader: cc; type: runbook -->
# INGEST.md — the ingest pass

Trigger: **"run ingest"**. Drains `new/`, **the only door into the base**. Never `new-budget/`.

**Four dispositions**, one per item: **1. `raw/`** (admitted); **2. contradiction** — a brief (step 7), item deleted; **3. acquisition** — a line (step 8), item deleted; **4. delete**. A source may *also* spawn either; leaving `new/` is not admission.

**Budget documents** are admitted as companion records (`source_tier: budget-document`); a bare budget artefact is catalogued at once per `BUDGET-COLLECT.md` steps 2–3.

Schemas: `layout.md`, `schemas.md` §4–5, `intake.md` §6–7; reasoning: `wiki/ingest-judgment.md`. **Step numbers are permanent handles** — never renumber.

---

## The shape, the slicing, and a dead slice

**Ingest never opens a place hub** (`hub_line`, 4a; `HUB-COMPILE.md` at the close). **Phase A decides per item; Phase B** (steps 5, 6, 9, 10, draining `osint-logs/ingest-pending-writes.md`) **is `WIKI-SYNC.md`'s**.

Above ~15 items, **slice Phase A into sub-agents of ~10** on explicit file lists, **in parallel batches**; each slice gets `wiki/brief-ingest.md` and returns its tally and delta lines **verbatim, never a summary**. No slice writes `C:\CORPUS\corpus-manage\osint-log.md` or spawns another.

**In a parallel run a slice writes only `osint-logs/sweep-url_log.md`, through its locking appender**; its URL- and md5-index, pending-write and acquisition rows go to a slice-named file, which the parent appends and reconciles before Phase B (`ingest-judgment.md` §1). Run alone, a slice writes the registers directly; register and deletion rules are the brief's.

**The drop check** *(Bill, 2026-12-11)*: slices hold their deletions for Opus (`wiki/brief-drop-check.md`).

**A dead slice is requeued**: re-dispatch what remains in `new/`, in smaller slices; never reconcile `new/` against `raw/`.

**Mark the stages** *(Bill, 2026-12-08)*:

```
python scripts/log-append.py --start INGEST                     before the first slice: the line's start reading
python C:/CORPUS/scripts/stage-spend.py --start ingest          before the first slice
python C:/CORPUS/scripts/stage-spend.py --mark ingest slices    all slices returned
python C:/CORPUS/scripts/stage-spend.py --mark ingest rows      rows files appended and reconciled
python scripts/log-append.py --start FINANCE-COMPILE            if it runs, then HUB-COMPILE the same as it opens
python C:/CORPUS/scripts/stage-spend.py --mark ingest finance   FINANCE-COMPILE, if run
python C:/CORPUS/scripts/stage-spend.py --mark ingest hubs      HUB-COMPILE
```

## Two lanes

**The backfill lane skips exactly the three rows below.** It opens on `update wiki backfill` and on the cycle's Phase A over `C:\OSINT\osint-new-queue\` batches and `C:\OSINT\prepared\maturity-study-*\` studies; `python scripts/ingest-lane.py` assigns it off `sweep_batch:`, and **the parent names the lane in every spawn prompt** — a slice not told is news.

| Step | News lane | Backfill lane |
|---|---|---|
| 1 origin | script, then per-item adjudication where no `sweep_batch:` | script only |
| 2 dedup | tiers 1–3 | **tier 1 only**, no model judgment |
| 4a hub line | authored, or a recorded refusal | `hub_line_none: <date>  # backfill lane — baseline, not news` |

**`catalogue_hero` (3a) is written in both lanes.** **Skipping tier 3 does not license admitting a twin step 3's read makes visible** — `CLAUDE.md` → *Duplicates* disposes of it, a `FLAG-SLUG` included; check the target `raw/YYYY/` path for a same-slug file before the move.

---

# Phase A — decide (per item)

## 1. Intake screen (first)

- **`python scripts/origin-screen.py` first**; **`DROP`/`WATCH` is the gate, `NOVEL` a report.**
- An item without `sweep_batch:` gets a per-item origin adjudication (lint #17).
- **Second-hand or AI synthesis**: stage its cited primaries and **delete the synthesis**.
- **Out of scope** (`CLAUDE.md` → *The material*): reject and delete; **in doubt, admit** *(Bill, 2026-12-04)*.
- **Undated or unattributed but load-bearing**: a provenance hunt in `reviews/contradictions/open/`; delete the item.

## 2. Deduplication — three tiers, cheapest first

**Tier 1, mechanical, never skipped, before any body is read**: `grep -F` the normalised URL in `osint-logs/sweep-url_log.md` **and** run `python scripts/raw-url-index.py --check URL`; neither substitutes for the other. A prior adjudication, `DUP-EXACT`, `DUP-SLUG` or `REJECTED`: **drop, log one line, never read the body** — unless the held record is a landing page, an excerpt or a cap-truncated capture, when **the arrival is its completion**: overwrite the held body in place, no second record, no citation rewired (`schemas.md` §4). `FLAG-SLUG` goes to tier 3. Not an adjudication: an `acquisition` line, or **a sweep's same-night `dropped` row on a URL a sibling staged** — that copy is read on its merits. **A budget record dedups on `deal_id`**, a hit merges.

**A clean tier 1 settles nothing** (`ingest-judgment.md` §2): where step 3's read makes a twin or completion visible, `CLAUDE.md` → *Duplicates* governs, including retiring the held record; grep `raw/` by title and identity, never opening a body.

**Tier 2, narrow**: `raw/` filenames near `published` sharing a place or entity. **Tier 3, one judgment on titles and ledes, drop-by-default**: match event + entities + date, **drop unless clearly a new event** — except an institution's primary of a held secondary (*Replace*) and an arrival with a dated figure, named party or primary link the held record lacks (*keep both*). Sources that **disagree** are a contradiction (step 7), never a duplicate.

## 2a. Finance branch

`finance.new` or `finance.mou` runs `wiki/finance-news-driver.md` first: its five-fact test decides merge, a new deal record into `new/`, or an ordinary source stating the failed fact unestablished. `finance.budget` runs no driver. A deal record gets no hub bullet or place delta; FINANCE-COMPILE carries it.

## 2b. Amendment branch

An item that **amends, supersedes, repeals, replaces or postpones** a named instrument: grep the corpus for its name, number and superseded value; **add every page stating the old value to step 11's deltas**; correct as supersession — new value dated, at most one dated prior, no brief.

## 3. Create the source page

Frontmatter per `schemas.md` §4, **`catalogue_hero:` included** (3a), facets per `facets.md` §1, **full verbatim body**. `body_completeness:` is `full`, `paywalled` (free lede only) or `excerpt` (truncated or unavailable: **flag, never retry**).

- **Check every `topics:` value against `lookups/taxonomy.md`**: truncate a compound to its valid prefix, correct or drop anything else. Bilateral aid, donor funding and project finance are `finance.*`, never `geopol.*`.
- **Staged `published:`, `places:`, `topics:` and `body_completeness:` are guesses: check them against the document's own imprint**, which wins; a disagreement goes in `note:` (`ingest-judgment.md` §3).
- **Read the body against its title**: another document, navigation or a stub is not the source; nor is a fetch-failure note an `excerpt`.
- **Download the primary document** an item announces or links, as artefact plus companion (`layout.md` §3); one attempt, then step 8's line naming the document.
- **Authors** (`schemas.md` §4): `scripts/author-meta.py --apply <file>`; exit 2 wants a `lookups/publications.csv` row.

## 3a. Write the catalogue hero

**Every source gets a `catalogue_hero:`, gated by nothing, never refused** — contract `schemas.md` §4. A slice writes them with `scripts/catalogue-hero-set.py`.

## 4a. Author the hub line

**`hub_line:` is one plain sentence** — a bolded claim, then dated specifics and topic wikilinks. **No `hub_line`, no bullet**; a refusal is recorded, never blank: `hub_line_none: <date>  # <reason>`.

**One event, several accounts**: before `HUB-COMPILE.md` (sliced runs: the parent), group by **place + event against the held corpus** (`lint-duplicate-sources.py --max-gap`); one carrier keeps `hub_line:`, the rest go in its `hub_line_sources:` **and each gets `hub_line_none:`**. Grouping, and who gets none: `ingest-judgment.md` §4.

## 4. Entities — tag, never page

Tag actors (`CLAUDE.md` → *Entities*); bold names, never `[[wikilink]]`. **Reuse a held slug: `scripts/entity-slugs.py --find NAME`.** Two for one body: use the commoner, name the split in the return.

## 7. Flag contradictions

**The pass judges whether a conflict is genuine** (not trajectory or superset). **File, never research or silently overwrite**: `needs-review` on affected pages and one brief per conflict in `reviews/contradictions/open/` — the claim, each value and who asserts it, the URLs held, an instruction to investigate and date each.

## 8. Absences

A wanted **document** not held is a line in `reviews/acquisitions.md`; ingest never searches for gaps. A document only a hand-clip could get (login, subscription) earns no line: its absence is stated in the delta, dated and named (`CLAUDE.md` → *Working the base*). **Only the run's first ingest writes acquisition lines**; later ones write a horizon. An ingest is the first unless its prompt states otherwise (`UPDATE-WIKI.md`).

## 11. Move the item out of `new/` — its last step

Move it to **`raw/YYYY/`**, prefixed `YYYY-MM-DD` from `published`; an artefact shares its companion's prefix. **A staged name with an empty slug** (a non-Latin title) **gets a short English slug from the title before the move.**

**Append its deltas to `osint-logs/ingest-pending-writes.md`**, one line per affected **subject**, exactly `` - `subject` — [[slug]] — what to write `` (em dashes; `status.py` and `WIKI-SYNC.md` count only that shape). **A delta never asserts an absence the slice has not just checked**: re-grep `raw/` and the URL index by document identity first; say what was checked and when.

**At disposition, per item, never batched**: `url-log-append.py {admitted|dropped|contradiction|acquisition} URL`; an admission adds `--ingest`, `raw-url-index.py --append URL FILE PUBLISHED` and, for a binary, `artefact-md5-index.py --append <artefact>`. **A drop carries its code and batch** — `url-log-append.py dropped --code CODE --batch <sweep_batch:> URL`, the code from `intake.md` §7. **Bill's picks** (`C:\CORPUS\corpus-manage\bill-picks.csv`) also get `bill-picks.py --settle FILENAME OUTCOME`, `--held <slug>` on a duplicate.

# Ending the run

**Run `FINANCE-COMPILE.md` if any finance record was admitted, then `HUB-COMPILE.md` scoped to the places touched** — whatever invoked ingest. Every adjudicated item has its URL-log line.

**Write the run's one `C:\CORPUS\corpus-manage\osint-log.md` line**, folding every slice's tally, **then stamp the collection window**: `python scripts/cycle-manifest.py --stamp --sweep-closed <> --ingest-started <> --last-admission <that line's stamp>` (`intake.md` §6a). **Report `STATUS.md` → *The close report*.** **Then Phase B, same sitting, no stop** *(Bill, 2026-10-10)*: commit Phase A and run `WIKI-SYNC.md` Phase B. Only inside `SWEEP-CYCLE.md`, whose lint stage runs Phase B, does ingest end at Phase A.
