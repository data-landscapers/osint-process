#!/usr/bin/env python3
"""
log-append.py — standing. The only sanctioned writer of `corpus-manage/osint-log.md`.

`corpus-manage/osint-log.md` is newest-at-top and stamped in **UTC**, while the machine clock is UTC+1.
Both facts were prose, and both broke on 2026-08-20: seven sub-agents were handed a local
clock and twelve of their lines landed an hour ahead on tomorrow's date, while the sweeps
appended at the *foot* of the file, where `rotate-log.py` — which truncates from the bottom —
ate all ten of them at the close. Neither was a judgment failure. An agent that must format
a timestamp and choose an insertion point will eventually get one of them wrong, so it does
neither: this script reads the clock itself and inserts at the top.

The entry form is `STATUS.md`'s and is assembled here, never passed in whole:

    YYYY-MM-DD HH:MM · <pass> · <what changed> · revert: <hint>

**Only a process's own result, or a fatal error, earns a line** *(Bill, 2026-09-08)*. Not a
decision — a ruling about how a pass should behave belongs in the commit body beside the diff
that carries it. Not a per-item call, which rides the pass's own line. Not an agent: a slice is
not a process. And **there is no cost field** (`--cost` removed with the run-cost line it fed).

The pass name is written **in bold capitals** — `**WIKI-STATUS**` — normalised here from
whatever the caller passes, so no caller has to remember the convention and the file can be
scanned by eye for one process's history.

Usage:
  python scripts/log-append.py "<pass>" "<what changed>" "<revert hint>"
  python scripts/log-append.py "sweep cycle" "day 1 closed, 76 admitted" "git revert HEAD"
  python scripts/log-append.py ... --at 2026-08-20T23:20     # a measured time, not now
  python scripts/log-append.py --check                       # write nothing, audit the file

`--at` exists for one case only: the parent correcting a nested line against **its own
measurement** (`SWEEP-CYCLE.md`). It takes UTC, and it is never an estimate. **A `--at` ahead of
now is refused** *(2026-08-22, osint-notes 36)*: a measurement is of something that has
already happened, so a future one is a narrated estimate or a local clock read as UTC, and both
are the fault this script exists to remove. A past `--at` is not checked — correcting a nested
line legitimately reaches backwards, sometimes hours.

`--check` audits the file for the same two defects after the fact, whoever wrote the line —
a stamp ahead of now, or an entry sitting more than `--tolerance` hours out of position. It
is **`LINT.md` check #29**, surface-only and nightly: the offset to subtract and the place a
line belongs are both judgment, and a check that silently re-sorted this file would rewrite
CC's own recall.

`--check` no longer reads `osint-logs/ingested_log.md`, retired 2026-09-07 — the future-stamp defect
that check caught there (CORPUS bylines the bulletin off `cycle-manifest.json`'s `collection`
block, and a stamp ahead of now was the one error a reader could not explain away) is now
refused at write time by `cycle-manifest.py --stamp` instead, which is what closes ingest now.
Catching it at the write means there is nothing left here to audit after the fact.

**An entry is capped at 40 words and the cap is refused, not reported** *(strategic review
2026-08-27, task 4)*. One line was the rule and it held; telegraphic was the rule and it did
not — entries averaged 54 words against a form whose worked example runs 19, with one at 429.
The pattern in every long one is self-justification, the reasoning attached to prove the action
was sound, and that reasoning is already in git with the diff it explains. A refused entry is
not a lost one: cut it to counts and objects, and put the argument in the commit body.

`--check` counts over-length entries already in the file but does **not** gate on them. Nothing
rewrites CC's own recall, and nothing needs to: `rotate-log.py` keeps the newest ~400 lines at
every cycle close, so the backlog leaves on its own inside two days.

**The line opens with the week's usage at the pass's start and at its end** *(Bill, 2026-12-11)*:
`(2→5%) 2026-12-04 21:50 [Opus 5.5] · **INGEST** · …`, so what one pass cost is the difference.
`log-append.py --start PASS [PASS ...]` takes the start reading as the pass begins (one reading for
passes launched together) into CORPUS's `corpus-logs/.run-start-osint.json`; the line consumes
it. No start, or an unreadable endpoint, is `?`: `(?→5%)` shows a pass that was never started.
One reading serves every line written within two minutes, through a cache shared with
CORPUS's `log-line.py`: the endpoint refuses a burst (2026-12-12, a dozen close lines all `?`).
Whole percent through `usage-log.py`'s `usage()`, never a refusal, added after the word cap is
counted. Passes run in parallel overlap, so lines do not sum. The model rides in square brackets
from the session's transcript (`[script]` outside a session). Lines before 2026-12-11 carry one
reading, `(12%)`.

**A pass that marks its stages gets one sub-line a stage under its line** *(Bill, 2026-12-08)*:
`  ↳ stage · took · N.N% · NN% of run`, from CORPUS's `scripts/stage-spend.py`, which the
runbook calls with `--start ingest` and `--mark ingest {stage}`; its docstring says how the week
is shared out. Not counted in the cap, never on an `--at` line, and a missing breakdown never
costs the line. `rotate-log.py` keeps sub-lines with their entry, as body.

Exit 0 on success, 1 on a malformed entry or a failed `--check`. Prints the line it wrote.
"""
import argparse
import datetime as dt
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vault_lib as V                                                # noqa: E402

for _s in (sys.stdout, sys.stderr):          # a refusal is read on stderr, arrows and all
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

LOG = r"C:\CORPUS\corpus-manage\osint-log.md"

# STATUS.md -> *The `log.md` entry*. Counted over the assembled line, stamp and revert
# hint included, because that is what a reader reads. The form's own worked example is
# 19 words, and a pass that needs more is writing a commit body in the wrong file.
ENTRY_WORD_CAP = 40

# Same two entry forms rotate-log.py recognises, anchored left so a quoted example inside
# an entry body cannot open a phantom entry.
ENTRY_RE = re.compile(r"^(?:## )?(?:\([^)]*\) )?\d{4}-\d{2}-\d{2} \d{2}:\d{2}\b")
USAGE_RE = re.compile(r"^\([^)]*\) ")  # the leading `(12%) `, from 2026-12-11
AT_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})[T ](\d{2}):(\d{2})$")


def stamp(at=None):
    """UTC, to the minute. Read here so no caller ever formats one."""
    now = dt.datetime.now(dt.timezone.utc)
    if at:
        m = AT_RE.match(at.strip())
        if not m:
            raise ValueError(f"--at must be YYYY-MM-DDTHH:MM (UTC), got {at!r}")
        given = f"{m.group(1)} {m.group(2)}:{m.group(3)}"
        # A measurement is of something that already happened. Ahead of now it is a
        # narration, or a local clock read as UTC -- refuse rather than record it.
        if dt.datetime.strptime(given, "%Y-%m-%d %H:%M") > now.replace(tzinfo=None):
            raise ValueError(
                f"--at {given} is ahead of now ({now:%Y-%m-%d %H:%M}Z) — a measured time "
                f"cannot be in the future. Local clock read as UTC (machine is UTC+1), or "
                f"an estimate? Drop --at and the clock is read here.")
        return given
    return now.strftime("%Y-%m-%d %H:%M")


BANNED_PASS = {"decision", "decisions", "agent", "sub-agent", "slice", "batch"}


def pass_field(name):
    """`**WIKI-STATUS**` from `wiki status`, and a refusal for what earns no line at all."""
    bare = name.strip().strip("*").strip()
    if bare.lower().rstrip("s") in {b.rstrip("s") for b in BANNED_PASS}:
        raise ValueError(
            f"`{bare}` is not a process, so it earns no log line (STATUS.md → *The `log.md` "
            f"entry*). A ruling about how a pass should behave goes in the commit body with "
            f"the diff that carries it; a call about one record rides the pass's own line; a "
            f"slice returns to its parent, which writes the run's single entry.")
    return "**" + re.sub(r"[\s_]+", "-", bare).upper() + "**"


STARTS = r"C:\CORPUS\corpus-logs\.run-start-osint.json"   # gitignored there, never in this tree
STALE_HOURS = 18


# The usage endpoint answers 429 after about four calls in quick succession, and a
# cycle close writes a dozen lines in one minute: on 2026-12-12 every OSINT line from
# 00:12 read `?` at its end. One reading is shared through this file by OSINT's
# log-append.py and CORPUS's log-line.py: reused for USAGE_REUSE_S, and the fallback
# for USAGE_STALE_S when a call fails.
USAGE_CACHE = r"C:\CORPUS\corpus-logs\.usage-cache.json"   # gitignored in CORPUS
USAGE_REUSE_S, USAGE_STALE_S = 120, 1800


def _cached_week(read):
    """`read()` -> percent or None, through USAGE_CACHE; never raises."""
    import json
    import time
    now = time.time()
    try:
        with open(USAGE_CACHE, encoding="utf-8") as fh:
            cached = json.load(fh)
        age = now - float(cached["at"])
    except (OSError, ValueError, KeyError, TypeError):
        cached, age = None, -1.0
    if cached and 0 <= age < USAGE_REUSE_S:
        return cached.get("week")
    try:
        week = read()
    except Exception:  # noqa: BLE001 — a log line is never lost to a usage reading
        week = None
    if week is not None:
        try:
            with open(USAGE_CACHE, "w", encoding="utf-8", newline="\n") as fh:
                json.dump({"at": now, "week": week}, fh)
        except OSError:
            pass
        return week
    if cached and 0 <= age < USAGE_STALE_S:
        return cached.get("week")
    return None


def week_now():
    """The account's weekly usage now, whole percent, or None; never raises."""
    def read():
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "usage_log", os.path.join(os.path.dirname(os.path.abspath(__file__)), "usage-log.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.usage()[0]
    return _cached_week(read)


def _starts():
    import json
    try:
        with open(STARTS, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def mark_start(passes):
    """Record one reading as the start of each pass named; return it."""
    import json
    week = week_now()
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
    starts = _starts()
    for p in passes:
        starts[pass_field(p)] = {"utc": now, "week": week}
    os.makedirs(os.path.dirname(STARTS), exist_ok=True)
    with open(STARTS, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(starts, fh, indent=0)
    return week


def take_start(pass_name):
    """The start reading for this pass, consumed; None if never started or older than a night."""
    import json
    starts = _starts()
    row = starts.pop(pass_field(pass_name), None)
    if row is None:
        return None
    try:
        with open(STARTS, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(starts, fh, indent=0)
    except OSError:
        pass
    began = dt.datetime.strptime(row["utc"], "%Y-%m-%d %H:%M")
    if dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - began > dt.timedelta(hours=STALE_HOURS):
        return None
    return row.get("week")


def usage_span(start, end):
    """`(2→5%)`: the week's usage when the pass started and when its line was written."""
    show = lambda w: "?" if w is None else f"{w:.0f}"  # noqa: E731
    return f"({show(start)}→{show(end)}%)"

def session_model():
    """`[Opus 5.5]`: the model of this Claude Code session's newest reply, read from its transcript
    (`CLAUDE_CODE_SESSION_ID`). `[script]` outside a session, `[?]` when the transcript says nothing."""
    import glob
    import json
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not sid:
        return "[script]"
    try:
        path = glob.glob(os.path.join(os.path.expanduser("~"), ".claude", "projects", "*", sid + ".jsonl"))[0]
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            fh.seek(max(0, fh.tell() - 400_000))
            tail = fh.read().decode("utf-8", "replace").splitlines()
        for line in reversed(tail):
            if '"model"' not in line:
                continue
            try:
                model = (json.loads(line).get("message") or {}).get("model") or ""
            except ValueError:
                continue
            if model.startswith("claude-"):
                parts = model[len("claude-"):].split("-")
                return "[" + parts[0].capitalize() + (" " + ".".join(parts[1:3]) if len(parts) > 1 else "") + "]"
    except (IndexError, OSError):
        pass
    return "[?]"



def compose(pass_name, changed, revert, at=None):
    parts = [stamp(at), pass_field(pass_name), changed.strip()]
    hint = revert.strip()
    if hint.lower().startswith("revert:"):
        hint = hint[len("revert:"):].strip()
    parts.append(f"revert: {hint}")
    line = " · ".join(parts)
    if "\n" in line or "\r" in line:
        raise ValueError("an entry is one line — no newlines. Detail goes in git.")
    n = len(line.split())
    if n > ENTRY_WORD_CAP:
        raise ValueError(
            f"the entry runs {n} words against a cap of {ENTRY_WORD_CAP}. Counts and "
            f"objects, not sentences — the reasoning belongs in the commit body, with "
            f"the diff it explains. Cut it, or split one entry per thing changed.")
    start = None if at else take_start(pass_name)
    return f"{usage_span(start, week_now())} {line[:16]} {session_model()}{line[16:]}"


def stage_sublines(pass_name):
    """The pass's stage sub-lines from CORPUS's stage-spend.py, or [] on any failure."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("stage_spend", r"C:\CORPUS\scripts\stage-spend.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.sublines(pass_name)
    except Exception as e:  # noqa: BLE001
        print(f"log-append: no stage breakdown ({type(e).__name__}: {e})", file=sys.stderr)
        return []


def insert_at_top(line, subs=()):
    """Put the entry above the newest existing one, below the header block."""
    with open(LOG, encoding="utf-8", newline="") as fh:
        lines = fh.read().splitlines(keepends=True)

    nl = "\r\n" if lines and lines[0].endswith("\r\n") else "\n"
    first = next((i for i, ln in enumerate(lines) if ENTRY_RE.match(ln)), len(lines))
    lines[first:first] = [ln + nl for ln in (line, *subs)]

    with open(LOG, "w", encoding="utf-8", newline="") as fh:
        fh.write("".join(lines))


MISPLACED_HOURS = 6


def check(tolerance_hours=MISPLACED_HOURS):
    """Both defects are detectable after the fact, whoever wrote the line.

    A stamp in the future is a local clock read where UTC was wanted, and that one is exact:
    any minute past now is wrong.

    Position is deliberately *not* exact. Several agents writing within the same minute
    invert each other constantly and it costs nothing — `rotate-log.py` truncates from the
    bottom, so what matters is an entry landing a long way from where it belongs, which is
    what ate the 2026-08-20 sweep lines (appended to the foot of a file whose foot was ten
    days old). So an inversion is reported only past `tolerance_hours`; below it, it is
    concurrency, not misplacement.
    """
    with open(LOG, encoding="utf-8") as fh:
        entries = [(i + 1, USAGE_RE.sub("", ln[3:] if ln.startswith("## ") else ln))
                   for i, ln in enumerate(fh.read().split("\n")) if ENTRY_RE.match(ln)]

    def when(line):
        return dt.datetime.strptime(line[:16], "%Y-%m-%d %H:%M")

    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    future = [(n, ln[:16]) for n, ln in entries if when(ln) > now]
    overlong = [(n, len(ln.split())) for n, ln in entries if len(ln.split()) > ENTRY_WORD_CAP]

    misplaced = []
    for k, (n, ln) in enumerate(entries):
        if not k:
            continue
        gap = (when(ln) - when(entries[k - 1][1])).total_seconds() / 3600
        if gap > tolerance_hours:
            misplaced.append((n, ln[:16], entries[k - 1][1][:16], gap))

    if overlong:
        # Counted, never gated, and never listed in full. `compose()` refuses a new one, so
        # what is here is a backlog with an expiry: rotate-log.py keeps ~400 lines, so it
        # clears itself inside two days. A check that printed 324 unfixable findings would
        # be skimmed by its second run, which is the failure a check exists to prevent.
        worst = max(w for _, w in overlong)
        print(f"  {len(overlong)} of {len(entries)} entries exceed the {ENTRY_WORD_CAP}-word "
              f"cap, longest {worst} — not a defect to fix: log-append refuses new ones and "
              f"rotate-log.py ages these out. Reported, not gated.")

    if not future and not misplaced:
        print(f"corpus-manage/osint-log.md: {len(entries)} entries, newest first within {tolerance_hours}h, "
              f"no stamp ahead of {now:%Y-%m-%d %H:%M}Z — clean.")
        return 0

    for n, s in future:
        print(f"  line {n}: stamped {s} — ahead of now ({now:%Y-%m-%d %H:%M}Z); "
              f"a local clock read as UTC?")
    for n, s, prev, gap in misplaced:
        print(f"  line {n}: {s} sits below {prev}, {gap:,.0f}h out of place — the file is "
              f"newest-at-top and rotate-log.py truncates from the bottom")
    print(f"corpus-manage/osint-log.md: {len(future)} future-stamped, {len(misplaced)} misplaced by more "
          f"than {tolerance_hours}h, of {len(entries)} entries.")
    return 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("pass_name", metavar="PASS", nargs="?",
                    help="the process name, or 'decision' for a process-level ruling")
    ap.add_argument("changed", metavar="WHAT-CHANGED", nargs="?",
                    help="telegraphic — counts and objects, not sentences")
    ap.add_argument("revert", metavar="REVERT", nargs="?",
                    help="what to undo: a commit, a file, a register line. Wrote nothing -> 'none'")
    ap.add_argument("--at", help="UTC 'YYYY-MM-DDTHH:MM' — a measured time, never an estimate")
    ap.add_argument("--start", nargs="+", metavar="PASS",
                    help="take the week's usage now as these passes' start; write no line")
    ap.add_argument("--check", action="store_true",
                    help="verify log.md is newest-first with no future stamps; write nothing")
    ap.add_argument("--tolerance", type=float, default=MISPLACED_HOURS, metavar="HOURS",
                    help=f"--check: hours of inversion to treat as concurrency (default {MISPLACED_HOURS})")
    a = ap.parse_args()

    if not os.path.exists(LOG):
        print("corpus-manage/osint-log.md: not present — nothing to append to.", file=sys.stderr)
        return 1

    if a.check:
        return check(a.tolerance)

    if a.start:
        week = mark_start(a.start)
        print(f"log-append: started {', '.join(pass_field(p) for p in a.start)} at "
              f"{'?' if week is None else f'{week:.0f}'}% of the week")
        return 0

    if not (a.pass_name and a.changed and a.revert):
        ap.error("PASS, WHAT-CHANGED and REVERT are all required (or use --check)")

    try:
        line = compose(a.pass_name, a.changed, a.revert, a.at)
    except ValueError as e:
        print(f"log-append: {e}", file=sys.stderr)
        return 1

    subs = [] if a.at else stage_sublines(a.pass_name)
    insert_at_top(line, subs)
    if LOG.startswith(r"C:\CORPUS"):
        V.commit_manage(LOG, f"OSINT log: {a.pass_name}")
    print(line)
    for sub in subs:
        print(sub)
    return 0


if __name__ == "__main__":
    sys.exit(main())
