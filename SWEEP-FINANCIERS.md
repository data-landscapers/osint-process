<!-- reader: cc; type: runbook -->
# Sweep — financiers (procedure)

**Financier-scoped deep research, one loop.** One Exa Agent brief per financier in `lookups/sweep-financiers.csv` (maintained by Bill), hunting what the money is doing — commitments, plans, reviews and their critique — from the *financier's* side.

Run by `SWEEP-CYCLE.md` on its rotating day; also runnable standalone ("**run the financiers sweep**"); its day is in `osint-logs/sweep-cycle_log.md` (§9).

## 0. Purpose and the overlap it accepts

**Every other finance instrument is scoped by the recipient; this one walks the funder.**

**Re-surfaced material is expected**, **managed at staging, not avoided** (§5) and settled at ingest — `CLAUDE.md` → *Duplicates*, plus `wiki/finance-record-spec.md` → *Merging later reporting into a record*. **No value judgement at staging**: the bar is scope, not novelty (`SWEEP-REGIONAL.md` §0).

## 1. Shape — one loop

The **parent** loads both lookup files at run-time and hands each sub-agent its rows inline (§7).

- **`lookups/sweep-financiers.csv`** is a bare list of financier slugs, one per line, and **is the rotation's subject list**.
- **The quiet ones run weekly.** A slug also in `lookups/sweep-financiers-weekly.csv` is briefed only on the week's first Day 2 (the row's old `Start` falls in an earlier ISO week), with `window_start` nine days back. On other nights the parent leaves it out, and it is not a nil.
- **Slugs in, names out.** `lookups/financier-names.csv` maps `financier_slug,canonical_name` for every slug in the sweep list. **The parent passes the name to the brief**, never the slug. Keep the sweep list as slugs (the finance compile groups on `financier_slug`).
- **A slug with no row in `financier-names.csv` is a run-time error, not a silent skip** — the parent notes it in the closing line and skips that financier.
- **Output:** candidate source files in `new/` only. Never `raw/`, never a `wiki/` page — ingest is the only door (§5).

## 2. Target

| Drives the loop | Per-item scope | Seek |
|---|---|---|
| `lookups/sweep-financiers.csv`, resolved through `lookups/financier-names.csv` | entity = the financier | the financier brief (§4) |

## 3. Method — an Agent brief, not a query

`SWEEP-REGIONAL.md` §3 unchanged: **Exa Agent** (`agent_run`, `effort: "medium"`), one brief per item, exclusions stated in the brief and enforced at staging. Hand the Agent §4's Intent with `{financier}` **as the canonical name**; the window (§6), stated **as applying to the publication date** (§6a); §4's report fields; and **prefer primary and official sources** — the financier's own newsroom, board papers, country strategies, evaluation and audit units, and the recipient's own announcements.

### 3a. The Agent returns leads, never bodies — fetch every one

`SWEEP-REGIONAL.md` §3a in full: **nothing the Agent writes is ever staged**; every candidate reaches `new/` as **the source's own full verbatim body** (`wiki/capture-rule.md`); **never trust the Agent's dates**. Staging shape: flat to `new/YYYY-MM-DD-slug.md`, best-effort frontmatter, `sweep_batch: financiers-YYYY-MM-DD`. This sweep carries *two* dates: §6a.

### 3b. What the sweep does *not* build

**This sweep stages sources. It does not build deal records.** Every candidate, however clear the deal, is an **ordinary candidate source**; the finance record is built at ingest by `wiki/finance-news-driver.md` in capture mode (`INGEST.md` step 2a), against `wiki/finance-record-spec.md`. A sweep may write only `new/` and its own `sweep/` folder (`intake.md` §7).

**The report fields are a head-start, not a record.** Carry what the Agent returned and the fetched page states into the candidate's frontmatter `note:`, never the body (`wiki/capture-rule.md`) — place, topic, recipient organisation, the pledge/commitment/disbursement figure in the announcing party's own currency, and the date of the deal. Ingest verifies it against the body; it is not evidence and nothing downstream may cite it.

### 3c. There is no amount gate at staging

**A financier item without a figure is fully in scope.** The five-fact test is **ingest's routing rule, not this sweep's admission rule** (`finance-record-spec.md` → *Failing the test is a routing decision, not a rejection*).

## 4. The search — one brief per financier

*Topic head-starts follow `SWEEP-REGIONAL.md` §4: real Level-2 slugs (`taxonomy.md`), dominant subject first.*

### Financier brief — scoped to `{financier}`

- **Intent:** Every development **published within the window** on `{financier}`'s actual, proposed, planned or possible **financial investments in Africa**, **within the wiki's scope — data governance and digital transformation**.
- **The brief states two bounds explicitly: Africa, and our subject** — connectivity and data infrastructure, data governance and protection, digital public infrastructure and digital ID/payments, digital government and services, digital skills and the digital economy. Health, agriculture, energy, transport and trade-in-goods financing is **not** our subject even when the financier calls it a digital programme.
- **Seek:**
  - new commitments, approvals, signatures, guarantees, MoUs and disbursements;
  - **the pipeline** — proposed, planned or possible investments, calls for proposals, country strategies and programme frameworks;
  - **future intentions, including negative ones** — a cut, a pause, a wind-down, a withdrawal, a change of priority or of instrument;
  - **the financier's own reviews of what it has already funded** — evaluations, audits, completion and results reports, portfolio reviews;
  - **third-party critique and citizen feedback** — civil-society analysis, academic assessment, parliamentary or audit-office scrutiny, recipient-side complaint about conditions, procurement or outcomes.
- **Report per item:** URL; title; publisher; **publication date**; **place** (recipient country or region); **topic**; **recipient organisation** where named; **the pledge, commitment or disbursement** with figure and currency as the source states them, or explicitly *none stated*; **the date of the deal** where reported; and one line on why it matters.
- **Topic head-start:** entity = the financier, plus the recipient where named; place = the recipient ISO-3, or the region code where genuinely regional, and **`XAF` only where the item really is Africa-wide** — a global announcement mentioning Africa in passing is out of scope. A `finance.*` slug first (`finance.new` for a commitment, `finance.mou` for an MoU or framework; never `finance.budget`, which is domestic-state); `gov.*` first where the item is a strategy, policy or critique carrying no money.

## 5. Boundaries — the firewall (`intake.md` §7)

`SWEEP-REGIONAL.md` §5 applies whole — the origin screen [`wiki/origin-screen.md`](wiki/origin-screen.md) on every candidate, URL dedup against `osint-logs/sweep-url_log.md`, `new/` and the `raw/` index, conceptual overlap left to ingest. Two differences:

- **The drop log is `sweep/financiers/drop-log-YYYY-MM-DD.csv`**, with the financier as a column. Nothing discarded silently.
- **Scope drops both what is not our subject (`off-topic`) and what is not about Africa.** The brief's two bounds (§4) leak; the drop filter is what holds. Every drop takes a code from `intake.md` §7 — that table is closed; never invent one.

**A low admit rate is not a fault**; if `new/` load bottlenecks ingest, the lever is the **brief's bounds** or the **cadence** (§9), never a judgement call at staging.

## 6. Window — supplied by the caller

`SWEEP-REGIONAL.md` §6 applies whole: **no state of its own**, the window passed in by the caller, a failed run re-running the **same** window, nothing written back. Note the wall-clock start for §8's line.

### 6a. The window screens the *report*, not the *deal* — and both dates are kept

**The window applies to the publication date.** A report published inside the window about a commitment signed years earlier **is in scope** — this sweep watches **the financier disclosing something**.

- **The publication date** screens; it comes **from the fetched page**, never the Agent's report, and is the candidate's **`published:`**. Never back-date a candidate to its deal year: the filename prefix orders `new/`.
- **The date of the deal** is the event date, goes in the frontmatter `note:` (§3b), and becomes the finance record's `published` at ingest if a record is built (`finance-record-spec.md` → *Dates*).

**Not a licence to admit old news** — `CLAUDE.md` → *Currency*: an older source arriving late is a **baseline, not news**, and a re-report of a held deal is a duplicate settled at ingest.

## 7. Delegation — batches of ~8–10 financiers

`SWEEP-REGIONAL.md` §7 applies — the parent owns list-loading and every spawn, **no sub-agent spawns another**, each returns **only a terse tally**. The parent passes literal `slug, Canonical Name` rows; batches of **~8–10 financiers, one sub-agent each**, labelled **`financiers 1/N`** … **`financiers N/N`**. The five lines every spawn carries are `SWEEP-CYCLE.md` → *What every sub-agent prompt carries*.

## 8. Finishing

`SWEEP-REGIONAL.md` §8: **stage-only, never `update wiki`**; one terse line to `C:\CORPUS\corpus-manage\osint-log.md` from the sweep, not each sub-agent; post-run notes numbered; end on the standing status line (`CLAUDE.md` → *Reporting*, `STATUS.md`). The log line:

```
YYYY-MM-DD hh:mm — financiers sweep, window <start>→<end>, took <Nm>; N financiers, staged N, dropped N (off-topic N, non-Africa N, origin N, dup N).
```

**A financier returning nil twice running** and **a slug that failed to resolve** (§1) are row health: `sweep/row-health.csv` — `nil-in-window` and `unreachable` respectively — named on the sweep's own log line. **Neither is a post-run note**: that file takes `[CRITICAL]` alone (`CLAUDE.md` → *Reporting*).

## 9. Cadence

- **Cost:** one `medium` `agent_run` a financier briefed, about $0.10 at list. A slug that yields five records or fewer in six weeks goes on the weekly list; one that yields more comes off it.
- **Cadence is settled on §8's line.** Watch the **drop ratio**: scope drops dominating means tighter brief bounds (§4), not a cadence change.
- The rotation row is in `osint-logs/sweep-cycle_log.md`; moving or renaming the day is a log edit, not an edit to this file.
