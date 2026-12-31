<!-- reader: cc; type: runbook -->
# SWEEP-CYCLE.md — the nightly sweep orchestrator

Trigger: **"run the sweep cycle"**, opened 20:00–01:00 by `scripts/poll-loop.py` (`OSINT-POLL` tab), or by hand. Each run works **one numbered day** from the rotation in `osint-logs/sweep-cycle_log.md`; **no step checks a clock.** This file is **only the wiring**; the rules live in the processes it calls (every sweep screens origins against [`wiki/origin-screen.md`](wiki/origin-screen.md) itself, lint #17), and the reasoning in `wiki/sweep-cycle-notes.md`.

## Execution model

One CC run; the parent is a **thin loop** — it selects the day, runs its processes one at a time, holds only the tallies they return and keeps the log. It reads this file and the cycle log, never a delegated process file and never a body (`ls new/` for a count, never `cat`).

### Why the parent owns the spawn

**One level of sub-agent; the parent owns every spawn**, synchronously, never a background agent or `SendMessage`. A non-batching step (`INGEST` Phase A, `LINT`) is one sub-agent; a batching step is N, **~8–10 rows or countries each**, at most **20 running at once**. Each batch suffixes every per-run file it writes; **a sweep's persistent state (`state.json`, `seen.csv`) is the parent's to write** once all batches return.

**The parent never ends a turn while work is outstanding**: it holds it with a bounded foreground wait on the work's own files, re-run until the step returns; a turn ended on a waiting line reads as the run stopping to ask. Its tab bypasses permissions, bars `AskUserQuestion`, loads CORPUS's delete hook.

### Model

**Everything runs on Sonnet but ingest's drop check** *(Bill, 2026-12-11)*: Phase A failed its Sonnet trial on false drops, so slices hold their deletions for Opus (`INGEST.md` → *The drop check*). The session starts on `--model sonnet`; **only the drop check names `opus` on the spawn.**

### Budget and usage

**Above 70 % seven-day usage at open, the maturity-study pulls wait a night; sweeps, news ingest, lint and rules never do** *(Bill, R148, 2026-10-27)*. The test is `usage-log.py --opened-above 70` on the night's `start` reading; no reading, no stand-down. `python scripts/usage-log.py` reads the plan's usage into a git-ignored buffer the manifest reads: `--reset --stage start` first, `--stage <name>` after each stage boundary, `--stage end` after the last commit.

### What every sub-agent prompt carries

**Every spawn is `subagent_type: reader`**; the drop check adds `model: opus`.

**A slice's brief is its template verbatim** ([`wiki/brief-sweep.md`](wiki/brief-sweep.md), [`wiki/brief-ingest.md`](wiki/brief-ingest.md)) under the night's facts, **written once per step to `sweep/_<step>-brief-<date>.md`**, which the spawn prompt names and the slice reads first: for a sweep the window, high-water mark and **`drop-digest.py`'s output**; for ingest the lane, iteration, lists and origin tally. **A rule goes into the template, never a night's copy.** **A run on a date an earlier run used suffixes it with the next letter in every per-run name** (`<date>b`, `<date>c`); `sweep_batch:` keeps the bare date. **A list the parent writes for a slice is LF**: a carriage return rides into every path read under bash.

**`python scripts/stall-watch.py --quiet-minutes 25`** under `Monitor` from step 0, **re-armed at each 30-minute expiry until the manifest**; on `STALL`, `TaskStop` and re-spawn it once. `sweep-watchdog.py` resumes cycles silent 40 minutes.

**A sub-agent returns one line**: `step=<name> stopped=<complete|context|error> staged=N dropped=N needs-clip=N remaining=N notes=<≤10 words>`. `context` with `remaining=N` means re-spawn; a broken instrument is `stopped=error`, never a clean nil; **an `error` step is re-spawned once** before it is recorded.

## Commit at boundaries

**Commit at each stage boundary, never once at the end**, each preceded by `python scripts/assert-containment.py --stage <stage>`, never piped (its exit code gates) — exit 1 means do not commit; `--allow-extra <path>` commits outside a stage's set and is named in the log line. **`python scripts/stage-check.py --apply` runs over `new/` before the sweep commit**; what it reports and cannot fix, the parent fixes where the record shows the answer or leaves for ingest — a finding never holds the night.

```
usage-log.py --reset --stage start
log-append.py --start SWEEP-CYCLE                  # every pass below opens with its own --start (STATUS.md)
pull-new-queue.py --apply --hold-above 70           # § Pulling C:\OSINT\osint-new-queue\; studies wait above 70 %

Exa canary, retried every 2 min, 5 attempts — on the fifth failure skip every line marked [exa]; the rest of the night runs
arm stall-watch.py under Monitor, to the manifest
select day D; New-Start = now                                                      [exa]
window from D's (old) Start                                                        [exa]

log-append.py --start SWEEP-DAILY-LIST SWEEP-DAILY-OFFLIST SWEEP-CITATIONS <D's Jobs>   # one reading, launched together   [exa]
SWEEP-DAILY-LIST, SWEEP-DAILY-OFFLIST              stage-only, batched             [exa]
SWEEP-CITATIONS                                    one sub-agent; writes C:\CORPUS\corpus-manage\citations.csv, not new/   [exa]
D's unprefixed Jobs, in order                      stage-only, batched; unbuilt -> "Day D: <NAME> not built" in C:\CORPUS\corpus-manage\osint-log.md   [exa]
stage-check.py --apply
assert-containment.py --stage sweep ; git commit ; usage-log.py --stage sweep

INGEST Phase A, once, lean form, both lanes open, sonnet; then its drop check, opus   compile-hubs.py and FINANCE-COMPILE fire from it, scoped
cycle-manifest.py --stamp                           parent-measured sweep_closed/ingest_started   [exa]
bill-picks.py --fill                                settles Bill's root picks ingest left blank
assert-containment.py --stage ingest ; git commit ; usage-log.py --stage ingest

D's @-prefixed Jobs, in order                                                     [exa]
log-append.py --start QUICK-LINT, then RECONCILE, ACQUIRE, WIKI-SYNC, FULL-LINT, RULES each as it opens
quick lint ; RECONCILE if open/ has items [exa] ; ACQUIRE if acquisitions.md has open lines [exa]
usage-log.py --opened-above 70 && wiki/drop-audit.md   # 10 of tonight's judged drops read blind; admits staged [exa]
INGEST Phase A (sonnet, then its opus drop check) over any catch reconcile/acquire/drop-audit staged, before Phase B
drop-audit.py --candidates <night> --apply          # confirmed misses -> reviews/rule-candidates.md
WIKI-SYNC: Phase B if osint-logs/ingest-pending-writes.md is non-empty, then the rotation (R191)
usage-log.py --opened-above 70 && wiki/blind-classify.md   # 30 of tonight's admissions read blind (R189)
full lint's batched checks ; prune-dated.py --apply --today <New-Start's date>   # never the clock: a night runs past midnight
assert-containment.py --stage lint ; git commit ; usage-log.py --stage lint

status-acquire.py --absorb                          # any pulled status-acquire batch
sweep-stats.py --night <New-Start's date> --day D   # -> osint-logs/sweep-stats.csv   [exa]
prune sweep-url_log.md before D's (old) Start (skip if blank) [exa] ; rotate-log.py --apply
close D: Prev Duration = Duration; Duration = now - New-Start (H:MM); Start = New-Start; End = now; clear New-Start   [exa]
assert-containment.py --stage close --allow-extra lookups/rejected-urls.csv ; git commit ; usage-log.py --stage close

RULES.md over reviews/rule-candidates.md — the parent's own work, no sub-agent
assert-containment.py --stage rules --allow-extra <each process file amended> ; git commit ; usage-log.py --stage rules

reader-visible change tonight (a new sweep list, source type or country, a taxonomy change, a bulk correction)? -> add the entry to C:\CORPUS\content\changelog.md (Corpus CLAUDE.md -> The change log), then commit it there by path and push
usage-log.py --stage end                            # after the night's LAST commit
cycle-manifest.py --pass "sweep cycle" --usage --drops --hygiene --count items_in=N --count admitted=N --count dropped=N --count screened=N --count screen_dropped=N --count pages_over_line=N
git push
export-process-mirror.py                            # a refusal goes on the closing line, never blocks
inventory.py                                        # C:\CORPUS\corpus-manage\inventory\inventory-osint.csv + .html, never edited; never blocks
```

## Step 0 — the Exa canary

**First act after the queue pull**: `ToolSearch("select:mcp__claude_ai_Exa__web_search_exa")`, then one search: `"data protection Africa"`, `numResults: 1`, `objective: "confirm the search tool returns a result"`. **A failure is retried every two minutes, five attempts in all** *(Bill, 2026-11-16)*. **After the fifth, the poll reopens the night once, freshly, after the close** (`poll-loop.py`), which is not Bill's to act on, so **a first opening sends no message** *(Bill, 2026-12-04)*. **Only a reopen** (its prompt ends `(reopen)`) **whose canary also fails tells Bill**: a block in `C:\CORPUS\corpus-manage\bill-notes.md` and a `PushNotification`, each carrying the error as returned. **Then the collecting half does not run and the processing half does** *(Bill, 2026-09-08)*: every `[exa]` line skips. **No fallback tool, no reduced sweep, no rotation move, no `--stamp`.** The fatal line, error verbatim: `**SWEEP-CYCLE** · FATAL: Exa canary <the error> after 5 attempts — sweeps skipped`.

## Pulling the queue, absorbing

**`python scripts/pull-new-queue.py --apply --hold-above 70`, unconditional**: every `C:\OSINT\osint-new-queue\` folder carrying `READY` moves flat into `new/`, and so does every `C:\OSINT\prepared\maturity-study-*\` folder carrying one, its `BRIEF.md` left for CORPUS, held above 70 % (*Budget and usage*); delivery is not admission, and Phase A adjudicates it. It commits nothing of its own.

**`python scripts/status-acquire.py --absorb` at the close, unconditional**: closes a pulled country's rows into `C:\CORPUS\corpus-manage\acquire-done.csv` and writes permanent negatives to `lookups/rejected-urls.csv` (hence the close's `--allow-extra`). `STATUS-ACQUIRE.md` holds the rest.

## Ingest, once, at the close

**One `INGEST` Phase A pass drains the whole night's catch**, lean form; volume is handled by its own slicing, never by splitting the pass. **The parent measures the window**: `sweep_closed` is the **sweep-stage commit**, `ingest_started` the **first Phase A slice's spawn**, stamped with `cycle-manifest.py --stamp` at ingest's close. A catch reconcile or acquire staged is ingested before Phase B with the same two values, so only `last_admission` moves. **A close that skips `--stamp` is a defect**: CORPUS bylines from it with no fall-back.

## Reconcile and acquire

**Lint runs only here.** **Quick lint every night** — `LINT.md`'s nightly bands plus the incremental checks over the records this run admitted; **full lint's batched checks every night** at the close. `RECONCILE`, `ACQUIRE` and `WIKI-SYNC` Phase B each run **only if their queue has items**, inside the lint stage's write-set. `REPORT-LINT` runs elsewhere. **The catch ingest starts after quick lint returns**: its index checks need `raw/` and the indexes still; reconcile and acquire may run beside it.

## The nightly close

**Full lint, then the rules pass (`RULES.md`), with rules last** — every other pass reads the rules it writes, so none may run after it. Both run on a canary failure. **No housekeeping job is worked here**: the one register, `C:\CORPUS\corpus-manage\corpus-housekeeping.md`, is drained by Corpus's `/cycle` after the manifest *(CORPUS housekeeping 111)*. An empty candidate queue says `no rule candidates` on the closing line. **The tail — change-log entry, manifest, `usage-log.py`, push, process export — is the only push in this file.**

## The cycle manifest

**`cycle-manifest.py --pass "sweep cycle" …` after the night's last commit and before the push** writes `cycle-manifest.json`, the whole of what CORPUS reads about a run: the night's last commit, the collection window, the rotation's newest close and the night's counts. **Counts are passed in, never inferred**: `items_in`/`admitted`/`dropped` from ingest; `screened` (staged + dropped + needs-clip) and `screen_dropped` summed from every sweep step's return; `pages_over_line` from full lint #8. `--drops` and `--hygiene` are defined in `wiki/sweep-cycle-notes.md` → *The manifest*.

## No mirror

**Retired 2026-12-02**: this vault is the master on CORPUS's laptop, `bill-vivobook`, and CORPUS reads `C:\OSINT` in place. There is no copy to make; the manifest is written before the push and CORPUS's poll reads it there.

## The process mirror

`python scripts/export-process-mirror.py` after the final push copies the process layer to `data-landscapers/osint-process`. A refusal's ruling is a rules act, or a job in `C:\CORPUS\corpus-manage\corpus-housekeeping.md`.

## The cycle log

`osint-logs/sweep-cycle_log.md` is boss: its header defines the columns, `Skip`, the `@` prefix and duration ageing. **Its times, `New-Start` included, are local wall-clock (`date`), as are the collection stamp's; only `C:\CORPUS\corpus-manage\osint-log.md` is UTC.** **Past midnight a night keeps New-Start's date as its label** (names, `--today` on prune and lint); records' own stamps take the clock. **Selection**: oldest `Start`, blank counting oldest and two blanks tie-breaking on the lower `Day`; a `Skip` row passes to the next-oldest, `Start` untouched, named on the closing line. **No row due**: run the common prefix and the close, and say `no day due`.

**Window**: rotation sweeps look back **60h**, daily and off-list **36h**. `window_start` = the date of `New-Start − 60h`, or of old `Start − 12h` if earlier; `window_end = today`. Daily and off-list keep their own high-water (`SWEEP-DAILY-LIST.md`). `Start` advances only at the close, so a re-run sweeps the same window.

**A day whose jobs are all unbuilt, or all `error` after their one re-spawn, does not close**: leave `Start`, `Duration` and `Prev Duration` unadvanced and say why on the closing line. **A populated `New-Start` is the interrupted-run signal**: the day re-runs from scratch.

## Concurrency and logging

One cycle at a time; no other session writes the vault. Each process logs its own line; the cycle adds one closing line, then `STATUS.md`'s count line on screen.
