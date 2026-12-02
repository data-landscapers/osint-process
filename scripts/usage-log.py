#!/usr/bin/env python3
r"""
usage-log.py — read the weekly and 5-hour plan limits used, and record the reading: a row at the top of `logs/usage-log.csv`, a per-stage reading in `logs/usage-stages.jsonl`, or both.

**Why it exists.** Bill wants the cost of a night visible against the plan's token limits (2026-09-13). `SWEEP-CYCLE.md` writes a CSV row twice a night — first act, and after the night's last commit — so a night's cost is the difference between its two rows. **Since 2026-09-17 (strategic review 4 R4) it also reads at every stage boundary** of the night, into a buffer that `cycle-manifest.py --usage` writes into the manifest's `usage` block at the close, so a stage's cost is the difference between its reading and the one before it.

**Where the numbers come from.** The same endpoint Claude Code's `/usage` reads, `api.anthropic.com/api/oauth/usage`, authorised by the login in `~/.claude/.credentials.json`; the fields are `seven_day.utilization` and `five_hour.utilization`. The endpoint is undocumented, so a failure never blocks the cycle: the reading is written as `n/a` (CSV) or `null` (buffer) and the script exits 0.

**A silent n/a is an unarmed gate** *(strategic review 8 R197, 2026-11-26)*: from 31 October to 22 November every reading was n/a and nothing said so. When a CSV row is the second n/a in a row, the script writes a fatal line through `log-append.py` and one block to `C:\corpus-osint-xfer\bill-notes.md`, then carries on. It fires once per outage, on the second n/a, never on the rows after; `logs/log.md` alone would not do, since it is truncated at every close.

Usage:
  python scripts/usage-log.py                               a CSV row only (the original call)
  python scripts/usage-log.py --stage sweep                 a buffer reading only
  python scripts/usage-log.py --reset --stage start --csv   empty the buffer, then both, from one reading
  python scripts/usage-log.py --opened-above 70             exit 1 if tonight's `start` reading is over 70 %

**The stand-down test** *(Bill, R148, 2026-10-27, rescinding the 2026-09-08 ruling that no step checks a budget)*: `--opened-above PCT` reads the buffer's `start` line, not the endpoint, so every step that asks gets the same answer all night. Over `PCT`: exit 1, `stand down`. At or under, unreadable, or a `start` line more than 18 hours old: exit 0, `run` — a reading that cannot be had never stands work down. `pull-new-queue.py --hold-above` imports the same test.

CSV columns: `Date`, `Time (UTC)`, `7d usage`, `Session usage`, whole percentages. `Session usage` is the row's `7d usage` less the row below's — D2 = C2 − C3 — recomputed for every row at each write, blank on the oldest row or beside an `n/a`; where the weekly limit reset between the two it is the row's own reading *(Bill, 2026-09-22, replacing the 5-hour column)*. Newest row first, directly under the header; creates the file if absent, and rewrites an older header to the current one.

Buffer: one JSON object a line, `{"stage", "time_utc", "seven_day", "five_hour"}`, percentages to one decimal place — a stage costs a point or two, which whole percentages would round away. Git-ignored; emptied by `--reset` at the night's first act, never by the manifest, so a rewritten manifest reads the same night again.
"""
import argparse
import csv
import datetime as dt
import json
import pathlib
import re
import subprocess
import sys
import urllib.request

REPO = pathlib.Path(__file__).resolve().parent.parent
LOG = REPO / "logs" / "usage-log.csv"
STAGES = REPO / "logs" / "usage-stages.jsonl"
CREDS = pathlib.Path.home() / ".claude" / ".credentials.json"
URL = "https://api.anthropic.com/api/oauth/usage"
HEADER = ["Date", "Time (UTC)", "7d usage", "Session usage"]
NOTES = pathlib.Path("C:/corpus-osint-xfer/bill-notes.md")
SHARE_COPY = pathlib.Path("C:/corpus-osint-xfer/documentation/usage-osint.csv")
MARKER = "<!-- newest first: a new block goes directly below this line -->"


def usage():
    """(seven_day, five_hour) utilisation as floats, or (None, None) on any failure."""
    try:
        token = json.loads(CREDS.read_text(encoding="utf-8"))["claudeAiOauth"]["accessToken"]
        req = urllib.request.Request(URL, headers={"Authorization": f"Bearer {token}", "anthropic-beta": "oauth-2025-04-20"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
        def util(key):
            # A window the plan does not report comes back null: read it as n/a, never
            # let it void the other (2026-11-22: five_hour null voided a valid seven_day).
            block = data.get(key)
            return float(block["utilization"]) if block and block.get("utilization") is not None else None
        week, five = util("seven_day"), util("five_hour")
        if week is None and five is None:
            raise ValueError("no seven_day or five_hour utilization in response")
        return week, five
    except Exception as e:
        print(f"usage-log: could not read usage ({type(e).__name__}: {e}); writing n/a", file=sys.stderr)
        return None, None


def session(week, prior):
    """This row's weekly reading less the row below it, in whole points; blank where either is unreadable or there is no row below. A negative difference means the weekly limit reset in between, so the reading itself is the usage since."""
    pct = lambda v: int(v.rstrip("%")) if v.rstrip("%").isdigit() else None
    w, p = pct(week), pct(prior or "")
    if w is None or p is None:
        return ""
    return f"{w - p if w >= p else w}%"


def write_csv(now, week, five):
    cell = lambda v: "n/a" if v is None else f"{v:.0f}%"
    rows = []
    if LOG.exists():
        with LOG.open(newline="", encoding="utf-8") as f:
            rows = [r for r in csv.reader(f) if r][1:]
    rows = [[now.strftime("%Y-%m-%d"), now.strftime("%H:%M"), cell(week)]] + [(r + [""] * 3)[:3] for r in rows]
    rows = [r + [session(r[2], rows[i + 1][2] if i + 1 < len(rows) else None)] for i, r in enumerate(rows)]
    with LOG.open("w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows([HEADER] + rows)
    # CORPUS reads only the share, never logs/: copy the CSV there for the combined usage table (osint-notes 378).
    try:
        SHARE_COPY.write_bytes(LOG.read_bytes())
    except OSError as e:
        print(f"usage-log: share copy failed ({e}); the night carries on", file=sys.stderr)
    return rows


def outage_began(rows):
    """True when the newest two rows are n/a and the one below them is not: the second n/a of an outage, so the alarm fires once per outage, not on every row after."""
    na = lambda i: i < len(rows) and rows[i][2] == "n/a"
    return na(0) and na(1) and not na(2)


def raise_alarm(now):
    """R197: a fatal log line and one block in `C:\\corpus-osint-xfer\\bill-notes.md`. Either failing is reported on stderr and never fails the night."""
    what = "FATAL: two n/a usage readings in a row; R140's stand-down gate is unarmed, Bill messaged"
    try:
        subprocess.run([sys.executable, str(REPO / "scripts" / "log-append.py"), "sweep cycle", what, "none (nothing changed)"], check=True)
    except Exception as e:
        print(f"usage-log: alarm log line failed ({type(e).__name__}: {e})", file=sys.stderr)
    try:
        text = NOTES.read_text(encoding="utf-8")
        nl = "\r\n" if "\r\n" in text else "\n"
        n = int(re.search(r"Next message takes \*\*(\d+)\*\*", text).group(1))
        block = (f"## {n} · {now:%Y-%m-%d %H:%M} · OSINT usage log (R197){nl}{nl}"
                 f"- The plan-usage reading has come back n/a twice in a row, so R140's gate cannot stand work down above 70 % and nights run regardless. "
                 f"Nothing is stopped. The endpoint is undocumented; `usage-log.py` and `logs/usage-log.csv` show the first missing reading.{nl}{nl}")
        if MARKER not in text:
            raise ValueError("insertion marker not found")
        text = text.replace(MARKER + nl, MARKER + nl + block, 1)
        text = text.replace(f"Next message takes **{n}**", f"Next message takes **{n + 1}**", 1)
        NOTES.write_bytes(text.encode("utf-8"))
        print(f"usage-log: bill-notes block {n} written")
    except Exception as e:
        print(f"usage-log: bill-notes block failed ({type(e).__name__}: {e})", file=sys.stderr)


def write_stage(stage, now, week, five, reset):
    rnd = lambda v: None if v is None else round(v, 1)
    line = json.dumps({"stage": stage, "time_utc": now.strftime("%Y-%m-%d %H:%M"), "seven_day": rnd(week), "five_hour": rnd(five)}, ensure_ascii=False)
    with STAGES.open("w" if reset else "a", newline="\n", encoding="utf-8") as f:
        f.write(line + "\n")


STALE = dt.timedelta(hours=18)  # a `start` line older than this is a previous night's


def opened_above(pct, now=None):
    """(over, reading): whether tonight's `start` reading exceeds pct; reading is None where there is none to read."""
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        lines = [json.loads(ln) for ln in STAGES.read_text(encoding="utf-8").splitlines() if ln.strip()]
        start = next(r for r in lines if r.get("stage") == "start")
        when = dt.datetime.strptime(start["time_utc"], "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
        week = start["seven_day"]
    except (OSError, ValueError, KeyError, StopIteration):
        return False, None
    if week is None or now - when > STALE:
        return False, None
    return week > pct, week


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().split("\n")[0])
    ap.add_argument("--stage", metavar="NAME", help="record this reading in the per-stage buffer under NAME")
    ap.add_argument("--csv", action="store_true", help="with --stage, also write the CSV row (without --stage the CSV row is the default)")
    ap.add_argument("--reset", action="store_true", help="with --stage, empty the buffer before recording")
    ap.add_argument("--opened-above", type=float, metavar="PCT", help="exit 1 if tonight's start reading is over PCT; reads the buffer, records nothing")
    a = ap.parse_args()
    if a.opened_above is not None:
        over, week = opened_above(a.opened_above)
        seen = "no reading tonight" if week is None else f"7d {week:.1f}% at open"
        print(f"usage-log: {seen} · {'stand down' if over else 'run'} (line {a.opened_above:.0f}%)")
        return 1 if over else 0
    if a.reset and not a.stage:
        ap.error("--reset needs --stage: an emptied buffer with no reading in it is a night with no start")

    now = dt.datetime.now(dt.timezone.utc)
    week, five = usage()
    if a.stage:
        write_stage(a.stage, now, week, five, a.reset)
    if a.csv or not a.stage:
        if outage_began(write_csv(now, week, five)):
            raise_alarm(now)
    shown = lambda v: "n/a" if v is None else f"{v:.1f}%"
    tail = f" · stage {a.stage}" if a.stage else ""
    print(f"usage-log: {now:%Y-%m-%d %H:%M} UTC · 7d {shown(week)} · 5h {shown(five)}{tail}")


if __name__ == "__main__":
    sys.exit(main())
