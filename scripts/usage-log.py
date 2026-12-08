#!/usr/bin/env python3
r"""
usage-log.py — read the weekly and 5-hour plan limits used, and record the reading in the night's per-stage buffer, `osint-logs/usage-stages.jsonl`.

**Why it exists.** Bill wants the cost of a night visible against the plan (2026-09-13). The cycle reads at every stage boundary *(strategic review 4 R4)* into the buffer, which `cycle-manifest.py --usage` writes into the manifest's `usage` block at the close; CORPUS's `usage.py` takes the night's start and handover from there into `C:\CORPUS\corpus-manage\usage.csv`. **The CSV this once wrote, `osint-logs/usage-log.csv`, is gone** *(Bill, 2026-12-04, Corpus housekeeping 118)*: `usage.csv` is the record.

**Where the numbers come from.** The endpoint Claude Code's `/usage` reads, `api.anthropic.com/api/oauth/usage`, authorised by `~/.claude/.credentials.json`; the fields are `seven_day.utilization` and `five_hour.utilization`. Undocumented, so a failure never blocks the cycle: the buffer gets `null` and the script exits 0.

**A silent n/a is an unarmed gate** *(strategic review 8 R197)*. When a buffer reading is the second `null` in a row and the one before was not, the script writes a fatal line through `log-append.py` and one block to `C:\CORPUS\corpus-manage\bill-notes.md`, then carries on: once per outage within a night.

Usage:
  python scripts/usage-log.py --stage sweep                 a buffer reading
  python scripts/usage-log.py --reset --stage start         empty the buffer, then read
  python scripts/usage-log.py --opened-above 70             exit 1 if tonight's `start` reading is over 70 %
  python scripts/usage-log.py                               print a reading, record nothing

**The stand-down test** *(Bill, R148, 2026-10-27)*: `--opened-above PCT` reads the buffer's `start` line, not the endpoint, so every step that asks gets the same answer all night. Over `PCT`: exit 1, `stand down`. At or under, unreadable, or a `start` line more than 18 hours old: exit 0, `run`. `pull-new-queue.py --hold-above` imports the same test.

Buffer: one JSON object a line, `{"stage", "time_utc", "seven_day", "five_hour"}`, percentages to one decimal place. Git-ignored; emptied by `--reset` at the night's first act.
"""
import argparse
import datetime as dt
import json
import pathlib
import re
import subprocess
import sys
import urllib.request

REPO = pathlib.Path(__file__).resolve().parent.parent
STAGES = REPO / "osint-logs" / "usage-stages.jsonl"
CREDS = pathlib.Path.home() / ".claude" / ".credentials.json"
URL = "https://api.anthropic.com/api/oauth/usage"
NOTES = pathlib.Path("C:/CORPUS/corpus-manage/bill-notes.md")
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


def outage_began():
    """True when the buffer's newest two readings are null and the one before them is not (or there is none): the second n/a of an outage tonight, so the alarm fires once."""
    try:
        lines = [json.loads(ln) for ln in STAGES.read_text(encoding="utf-8").splitlines() if ln.strip()]
    except (OSError, ValueError):
        return False
    na = lambda i: i < len(lines) and lines[-1 - i].get("seven_day") is None
    return na(0) and na(1) and not na(2)


def raise_alarm(now):
    """R197: a fatal log line and one block in `C:\\CORPUS\\corpus-manage\\bill-notes.md`. Either failing is reported on stderr and never fails the night."""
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
                 f"Nothing is stopped. The endpoint is undocumented; `usage-log.py` and `osint-logs/usage-stages.jsonl` show the first missing reading.{nl}{nl}")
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
        if outage_began():
            raise_alarm(now)
    shown = lambda v: "n/a" if v is None else f"{v:.1f}%"
    tail = f" · stage {a.stage}" if a.stage else ""
    print(f"usage-log: {now:%Y-%m-%d %H:%M} UTC · 7d {shown(week)} · 5h {shown(five)}{tail}")


if __name__ == "__main__":
    sys.exit(main())
