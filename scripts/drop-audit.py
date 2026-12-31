#!/usr/bin/env python3
r"""
drop-audit.py — sample a night's judged drops for a blind second reading, score it, and name the misses.

**Why it exists** *(Bill, 2026-12-08, from Keshav and Ganjali, "How to Read a Paper Using AI", 2026)*.
Every check the cycle runs looks at what was admitted; nothing looked below the cut. A drop is
deleted with its body, so a wrong one is silent: the item never reaches `raw/`, and no later
pass meets it again. Ten of a night's judged drops, fetched again and ruled on blind by a fresh
sub-agent, measure how often the cut is wrong and put each wrongly dropped item back in front
of ingest the same night. The driver is `wiki/drop-audit.md`.

**The pool.** The night's drop logs: every sweep's `sweep/**/drop-log-<night>*.csv`, and ingest's
`sweep/ingest/drop-log-<night|night+1>.csv` rows whose `sweep_batch` carries the night (ingest's
log is named by the clock, and a night runs past midnight). Only codes that are a judgement on
the item's merits (`JUDGED`); a duplicate, a twin, a host screen or a dead link is mechanical and
has its own check. A URL already held in `raw/`, or a batch this audit itself staged, is out.
**Stratified by code**, round-robin, so the rare judgement calls are always read: a newspaper
night's 800 off-topic headlines would otherwise fill the sample. Random within a code, seeded
by the night, so a rerun picks the same ten.

**The worksheet** is a folder the caller names: `worksheet.csv` (`n,url,title`) and `key.json`,
which maps n to the filed code and the log it came from. The sub-agent sees the worksheet, never
the key: it rules without knowing why the item was dropped. It writes `answers.csv`:
`n,verdict,code,staged_file,why`, verdict `admit`, `drop` or `unreadable`.

**The score.** One row an item to `osint-logs/drop-audit.csv`, tracked and append-only. An `admit` is a
disagreement; a missing answer is `missing`, never a disagreement or an agreement.

**The misses.** `--candidates NIGHT` names each blind admit that the catch ingest then admitted
(its URL now in `lookups/raw-url-index.csv`): a confirmed miss. `--apply` appends one line each
to `reviews/rule-candidates.md`, which `RULES.md` drains at the close.

Usage:
  python scripts/drop-audit.py --pick 10 --night 2026-12-08 --out <scratch dir>
  python scripts/drop-audit.py --score <scratch dir>
  python scripts/drop-audit.py --candidates 2026-12-08 [--apply]
  python scripts/drop-audit.py --status
"""
import argparse
import csv
import datetime as dt
import glob
import json
import os
import random
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vault_lib as V                                                # noqa: E402

LOG = os.path.join(V.ROOT, "osint-logs", "drop-audit.csv")
INDEX = os.path.join(V.ROOT, "lookups", "raw-url-index.csv")
CANDIDATES = os.path.join(V.ROOT, "reviews", "rule-candidates.md")
COLS = ["night", "url", "source", "code_filed", "verdict_blind", "code_blind", "staged", "why"]
# intake.md §7 codes that rule on the item itself. Left out, each with its own check:
# already-held/already-seen/duplicate-in-run/syndicated-copy (the indexes), inadmissible-origin
# (origin-screen.md and drop-list.csv), and the codes that are no verdict at all.
JUDGED = {"off-topic", "off-place", "no-development", "no-value", "headline-only-stub", "fails-record-test"}
OWN_BATCH = "drop-audit-"


def held():
    with open(INDEX, encoding="utf-8", newline="") as fh:
        return {r["url_normalized"] for r in csv.DictReader(fh)}


def rows_of(path):
    try:
        with open(path, encoding="utf-8", errors="replace", newline="") as fh:
            return list(csv.DictReader(fh))
    except OSError:
        return []


def pool(night):
    nxt = (dt.date.fromisoformat(night) + dt.timedelta(days=1)).isoformat()
    have, seen, out = held(), set(), []
    paths = sorted(glob.glob(os.path.join(V.ROOT, "sweep", "**", f"drop-log-{night}*.csv"), recursive=True))
    paths += [os.path.join(V.ROOT, "sweep", "ingest", f"drop-log-{nxt}.csv")]
    for path in paths:
        rel = os.path.relpath(path, V.ROOT).replace(os.sep, "/")
        ingest = rel.startswith("sweep/ingest/")
        for r in rows_of(path):
            code = (r.get("reason") or "").strip()
            batch = (r.get("sweep_batch") or "").strip()
            if code not in JUDGED or batch.startswith(OWN_BATCH):
                continue
            if ingest and not batch.endswith(night):
                continue
            url = (r.get("url") or "").strip()
            norm = V.normalise_url(url)
            if not norm or norm in have or norm in seen:
                continue
            seen.add(norm)
            out.append({"url": url if "://" in url else "https://" + url, "norm": norm,
                        "title": (r.get("title") or "").strip(), "code": code, "source": rel})
    return out


def pick(n, night, out):
    items = pool(night)
    rng, groups = random.Random(night), {}
    for it in items:
        groups.setdefault(it["code"], []).append(it)
    for g in groups.values():
        rng.shuffle(g)
    chosen, order = [], sorted(groups)
    while len(chosen) < min(n, len(items)):                # round-robin over codes: a newspaper
        for code in order:                                 # night's 800 headlines must not crowd
            if groups[code] and len(chosen) < n:           # out ingest's twenty no-value calls
                chosen.append(groups[code].pop())
    os.makedirs(out, exist_ok=True)
    key = {}
    with open(os.path.join(out, "worksheet.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["n", "url", "title"])
        for i, it in enumerate(chosen, 1):
            w.writerow([f"{i:02d}", it["url"], it["title"]])
            key[f"{i:02d}"] = {k: it[k] for k in ("url", "norm", "code", "source")}
    with open(os.path.join(out, "key.json"), "w", encoding="utf-8") as fh:
        json.dump({"night": night, "items": key}, fh, indent=1)
    print(f"drop-audit: {len(chosen)} of {len(items)} judged drops for {night} → {out}")
    return 0


def score(out):
    with open(os.path.join(out, "key.json"), encoding="utf-8") as fh:
        key = json.load(fh)
    night, items = key["night"], key["items"]
    answers = {}
    try:
        with open(os.path.join(out, "answers.csv"), encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                answers[str(r.get("n", "")).strip().zfill(2)] = r
    except OSError:
        pass
    rows = []
    for n, it in items.items():
        a = answers.get(n, {})
        verdict = (a.get("verdict") or "").strip().lower()
        if verdict not in ("admit", "drop", "unreadable"):
            verdict = "missing"
        rows.append([night, it["norm"], it["source"], it["code"], verdict,
                     (a.get("code") or "").strip(), (a.get("staged_file") or "").strip(),
                     (a.get("why") or "").strip()])
    new = not os.path.exists(LOG)
    with open(LOG, "a", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        if new:
            w.writerow(COLS)
        w.writerows(rows)
    tally = {v: sum(r[4] == v for r in rows) for v in ("drop", "admit", "unreadable", "missing")}
    print(f"drop-audit: {night} · {len(rows)} drops · upheld {tally['drop']} · admit {tally['admit']}"
          f" · unreadable {tally['unreadable']} · missing {tally['missing']}")
    return 0


def logged():
    return rows_of(LOG)


def misses(night):
    have = held()
    return [r for r in logged() if r["night"] == night and r["verdict_blind"] == "admit" and r["url"] in have]


def candidates(night, apply):
    found = misses(night)
    lines = []
    for r in found:
        where = "INGEST.md" if r["source"].startswith("sweep/ingest/") else "wiki/brief-sweep.md"
        lines.append(f"- {night} · {where} · `{r['source']}` dropped {r['url']} as `{r['code_filed']}`;"
                     f" a blind reader admitted it ({r['why'] or 'no reason given'}) · the catch ingest admitted it")
    if not lines:
        print(f"drop-audit: {night} · no confirmed misses")
        return 0
    if apply:
        with open(CANDIDATES, encoding="utf-8", newline="") as fh:
            text = fh.read()
        new = [ln for ln in lines if ln not in text]
        if new:
            with open(CANDIDATES, "a", encoding="utf-8", newline="") as fh:
                fh.write(("" if text.endswith("\n") else "\n") + "\n".join(new) + "\n")
        print(f"drop-audit: {night} · {len(found)} confirmed misses · {len(new)} rule candidates appended")
    else:
        print("\n".join(lines))
    return 0


def status(since=""):
    rows = [r for r in logged() if r["night"] >= since]
    nights = sorted({r["night"] for r in rows})
    have = held()
    judged = [r for r in rows if r["verdict_blind"] in ("admit", "drop")]
    print(f"drop-audit: {len(nights)} nights · {len(rows)} drops · {len(judged)} ruled")
    for code in sorted({r["code_filed"] for r in judged}):
        sub = [r for r in judged if r["code_filed"] == code]
        adm = [r for r in sub if r["verdict_blind"] == "admit"]
        conf = [r for r in adm if r["url"] in have]
        print(f"  {code:20} {len(sub):4} ruled · blind admit {len(adm)} ({len(adm) / len(sub):.0%})"
              f" · confirmed by ingest {len(conf)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().split("\n")[0])
    ap.add_argument("--pick", type=int, metavar="N")
    ap.add_argument("--night", metavar="YYYY-MM-DD")
    ap.add_argument("--out", metavar="DIR", help="the worksheet folder, in the session scratchpad")
    ap.add_argument("--score", metavar="DIR", help="score DIR/answers.csv against DIR/key.json")
    ap.add_argument("--candidates", metavar="YYYY-MM-DD", help="the night's confirmed misses")
    ap.add_argument("--apply", action="store_true", help="with --candidates: append to reviews/rule-candidates.md")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--since", default="", metavar="YYYY-MM-DD", help="with --status: from this night on")
    a = ap.parse_args()
    if a.pick:
        if not (a.night and a.out):
            ap.error("--pick needs --night and --out")
        return pick(a.pick, a.night, a.out)
    if a.score:
        return score(a.score)
    if a.candidates:
        return candidates(a.candidates, a.apply)
    if a.status:
        return status(a.since)
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
