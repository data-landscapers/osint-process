#!/usr/bin/env python3
r"""sweep-watchdog.py — kill a sweep cycle that has gone silent, and resume it.

*(2026-12-18.)* `stall-watch.py` wakes the parent from inside the session, but only while a
`Monitor` holds it, and a Monitor expires after 30 minutes. On 17 December the watch expired
at 21:35, the parent let it lapse and ended its turn to wait for two Opus drop-check agents; one
sat on a deletion prompt from 21:38 until Bill answered at 05:42. Nothing in the session could
wake it. This script is the backstop from outside: no model turn, run at every tick of CORPUS's
poll (`C:\CORPUS\scripts\poll-loop.py`), all night.

**Silent** means tonight's cycle is open (the poll's claim names tonight, `cycle-manifest.json`
not rewritten since it opened) and for `QUIET` minutes nothing has been written to the session's
transcript, its sub-agents' transcripts, or the working tree `stall-watch.py` watches. A working
agent writes its transcript at every tool call; an agent waiting on a question writes nothing.

**Then it acts**: the session's `claude.exe` (command line `-n osint-cycle…`) is killed with its
whole tree, the hung agent and the monitors with it, and a new tab resumes the same transcript
with a prompt that says what happened, so the parent re-spawns what was outstanding
(`SWEEP-CYCLE.md` -> the stall rule) and carries on. At most `MAX_KILLS` a night, recorded as
`watchdog <ISO>` lines in the poll's claim file; past that it only reports.

Usage:  python scripts/sweep-watchdog.py              # one check; prints a line only when it matters
        python scripts/sweep-watchdog.py --dry-run    # say what it would do, kill nothing
Exit 0 nothing done, 1 killed and resumed, 2 silent but the night's kills are spent.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import importlib.util
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRANSCRIPTS = os.path.join(os.path.expanduser("~"), ".claude", "projects", "C--OSINT")
QUIET = dt.timedelta(minutes=40)
MAX_KILLS = 2
NAME = "-n osint-cycle"


def load(name: str):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), os.path.join(ROOT, "scripts", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def session(since: dt.datetime) -> tuple[str, dt.datetime] | None:
    """The newest transcript touched since `since`, and its last write, sub-agents included."""
    best = None
    for f in glob.glob(os.path.join(TRANSCRIPTS, "*.jsonl")):
        files = [f] + glob.glob(os.path.join(f[:-6], "subagents", "*.jsonl"))
        m = max(dt.datetime.fromtimestamp(os.path.getmtime(x)) for x in files)
        if m >= since and (best is None or m > best[1]):
            best = (os.path.basename(f)[:-6], m)
    return best


def cycle_pids() -> list[int]:
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='claude.exe'\" | "
          f"Where-Object {{ $_.CommandLine -like '*{NAME}*' }} | ForEach-Object {{ $_.ProcessId }}")
    out = subprocess.run(["pwsh", "-NoProfile", "-Command", ps], capture_output=True, text=True).stdout
    return [int(x) for x in out.split() if x.isdigit()]


def check(dry: bool) -> tuple[int, str]:
    poll = load("poll-loop")
    now = dt.datetime.now()
    if not poll.claimed(poll.night_of(now)):
        return 0, ""
    opened = poll.claim_field("opened")
    written = poll.manifest_written()
    if opened is None or (written is not None and written >= opened):
        return 0, ""
    found = session(opened)
    if found is None:
        return 0, ""
    sid, said = found
    tree = dt.datetime.fromtimestamp(load("stall-watch").newest_mtime(ROOT)[0] or 0)
    quiet = now - max(said, tree)
    if quiet < QUIET:
        return 0, ""
    mins = int(quiet.total_seconds() // 60)
    kills = [ln for ln in poll.read_claim() if ln.startswith("watchdog ")]
    if len(kills) >= MAX_KILLS:
        return 2, f"sweep silent {mins} min; {MAX_KILLS} kills spent tonight, left alone"
    pids = cycle_pids()
    if dry:
        return 0, f"would kill {pids or 'no process'} and resume {sid} (silent {mins} min)"
    for pid in pids:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)
    prompt = (f"The watchdog (scripts/sweep-watchdog.py) killed this session at {now:%H:%M} after {mins} minutes "
              "with nothing written: a spawn had hung, most likely on a prompt nobody could answer. Every "
              "sub-agent and monitor you had running is gone. Re-spawn each step that was outstanding once, "
              "as SWEEP-CYCLE.md says for a stall, re-arm stall-watch.py, name the kill in that step log line, "
              "and carry on with the cycle.")
    poll.open_claude(f"OSINT-CYCLE-W{len(kills) + 1}", prompt, resume=sid)
    with open(poll.CLAIM, "a", encoding="utf-8") as fh:
        fh.write(f"watchdog {now:%Y-%m-%dT%H:%M}\n")
    return 1, f"sweep silent {mins} min: killed {len(pids)} process(es), resumed {sid[:8]} in a new tab"


def main() -> int:
    ap = argparse.ArgumentParser(description="Kill and resume a silent sweep cycle.")
    ap.add_argument("--dry-run", action="store_true")
    code, line = check(ap.parse_args().dry_run)
    if line:
        print(line, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
