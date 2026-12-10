#!/usr/bin/env python3
"""entity-slugs.py — the entity slugs `raw/` already tags, so a slice reuses one instead of coining a twin.

    python scripts/entity-slugs.py --find "Agence nationale de la sécurité"   # held slugs like it
    python scripts/entity-slugs.py --build                                   # rewrite the index

`INGEST.md` §4 asks a slice to reuse a held slug; with nothing cheap to list them, slices coined
duplicates three nights running (Corpus housekeeping 249a, 2026-12-08). `--build` scans every
`raw/` record's `entities:` into `lookups/entity-slugs.csv` (slug, records, last ingested).
`--find` matches a name's folded words against each slug's words, best first, and rebuilds the
index first where it is missing or over 12 hours old, so a slice never reads a stale list.

Exit: 0 always.
"""
import argparse
import csv
import datetime as dt
import glob
import os
import re
import sys
import time
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "lookups", "entity-slugs.csv")
STALE_HOURS = 12
ENT = re.compile(r"^entities:\s*(.+)$", re.M)
ING = re.compile(r"^ingested:\s*(\S+)", re.M)
STOP = {"de", "du", "des", "la", "le", "les", "of", "the", "and", "et", "for", "pour", "a", "an", "da", "do"}


def fold(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def words(s):
    return {w for w in re.split(r"[^a-z0-9]+", fold(s)) if w and w not in STOP}


def build():
    count, last = {}, {}
    for p in glob.glob(os.path.join(ROOT, "raw", "*", "*.md")):
        try:
            with open(p, encoding="utf-8", errors="replace") as fh:
                head = fh.read(4000)
        except OSError:
            continue
        head = head.split("\n---", 1)[0]
        m = ENT.search(head)
        if not m:
            continue
        ing = (ING.search(head) or [None, ""])[1] if ING.search(head) else ""
        for slug in re.findall(r"\[\[?([^\[\]|,]+?)(?:\|[^\]]*)?\]?\]", m.group(1)):
            slug = slug.strip()
            if slug:
                count[slug] = count.get(slug, 0) + 1
                last[slug] = max(last.get(slug, ""), ing)
    with open(INDEX, "w", encoding="utf-8", newline="\n") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["slug", "records", "last_ingested"])
        for slug in sorted(count):
            w.writerow([slug, count[slug], last[slug]])
    return len(count)


def find(name, limit=15):
    if not os.path.exists(INDEX) or time.time() - os.path.getmtime(INDEX) > STALE_HOURS * 3600:
        build()
    want = words(name)
    flat = re.sub(r"[^a-z0-9]", "", fold(name))
    out = []
    with open(INDEX, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            have = words(r["slug"])
            hit = len(want & have)
            if flat and len(flat) >= 4 and flat in r["slug"].replace("-", ""):
                hit += 2                                     # an acronym or run-together name
            if hit:
                out.append((-hit, -int(r["records"]), r["slug"], r["records"]))
    for _, _, slug, n in sorted(out)[:limit]:
        print(f"{slug}\t{n}")
    if not out:
        print("(no held slug shares a word: coin one)")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--find", metavar="NAME")
    a = ap.parse_args()
    if a.build:
        print(f"entity-slugs: {build()} slugs -> lookups/entity-slugs.csv")
    if a.find:
        find(a.find)
    return 0


if __name__ == "__main__":
    sys.exit(main())
