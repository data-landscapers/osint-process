#!/usr/bin/env python3
r"""
bill-picks.py — the ledger of the items Bill drops by hand at the root of `C:\OSINT\osint-new-queue\`.

**Why it exists** *(Bill, 2026-12-06)*: the URLs he picks by hand, kept over time, show which
sources the sweeps should be monitoring; and an item he loads that the vault already holds
should be recorded as a duplicate of that record, not silently dropped.

**The ledger** is `C:\CORPUS\corpus-manage\bill-picks.csv` *(moved from `osint-logs/`, Bill, 2026-12-07)*, one row a file:
`pulled,file,url,domain,outcome,record,held,note`.
- `pull-new-queue.py --apply` writes the first four when it moves a root file into `new/`,
  reading `url:` (or `source:`, the web clipper's key) from a `.md` file's frontmatter.
  A PDF has no URL; its row carries the filename and ingest settles it by `file`.
- Ingest settles the rest at the item's disposition (`INGEST.md` step 11) with `--settle`.
- `--fill`, run by the cycle after the ingest commit, settles any row ingest left blank from
  `osint-logs/sweep-url_log.md`, the drop logs and `lookups/raw-url-index.csv`; a PDF row by
  its bytes' md5 in `lookups/artefact-md5-index.csv`. A URL row also matches with its query
  string dropped, since a clipped URL carries share parameters the logs have stripped.

**Outcomes**: `admitted` (new record, `record` = its slug); `replaced` (admitted, the held
record it displaced in `held`); `duplicate` (not admitted, the record already holding it in
`held`); `dropped` (not admitted for any other reason, the code in `note`).

Usage:
  python scripts/bill-picks.py --settle URL-or-FILE OUTCOME [--record SLUG] [--held SLUG] [--note TEXT]
  python scripts/bill-picks.py --fill       settle blank rows from the logs; prints what it settled
  python scripts/bill-picks.py --report     outcomes, and the domains picked, most picked first

Exit 0; `--settle` exits 1 when no unsettled row matches, or a duplicate/replaced has no --held.
"""
import argparse
import collections
import csv
import datetime as dt
import glob
import hashlib
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vault_lib import normalise_url                                    # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = pathlib.Path(__file__).resolve().parent.parent
LEDGER = pathlib.Path(r"C:\CORPUS\corpus-manage\bill-picks.csv")  # in the share, where Bill reads it (2026-12-07)
URL_LOG = REPO / "osint-logs" / "sweep-url_log.md"
URL_INDEX = REPO / "lookups" / "raw-url-index.csv"
DROP_LOGS = str(REPO / "sweep" / "ingest" / "drop-log-*.csv")
COLS = ["pulled", "file", "url", "domain", "outcome", "record", "held", "note", "md5"]
MD5_INDEX = REPO / "lookups" / "artefact-md5-index.csv"
OUTCOMES = ("admitted", "replaced", "duplicate", "dropped")
# Drop codes (url-log-append.py DROP_CODES) that mean "the vault already has this".
DUP_CODES = {"already-seen", "already-held", "duplicate-in-run", "syndicated-copy"}


def url_of(data):
    """The `url:` (else `source:`) value from a markdown file's frontmatter, or ''."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return ""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return ""
    found = {}
    for ln in lines[1:]:
        if ln.strip() == "---":
            break
        key, sep, val = ln.partition(":")
        if sep and key.strip() in ("url", "source") and key.strip() not in found:
            found[key.strip()] = val.strip().strip('"').strip("'")
    return found.get("url") or found.get("source") or ""


def load():
    if not LEDGER.exists():
        return []
    with LEDGER.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save(rows):
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in COLS})


def record_pull(name, data, today=None):
    """Called by pull-new-queue.py for each root file it moves. Never raises: the ledger
    is a record, and a failure to write it must not stop a pull."""
    try:
        url = url_of(data) if name.lower().endswith(".md") else ""
        norm = normalise_url(url) if url else ""
        rows = load()
        rows.append({"pulled": today or dt.date.today().isoformat(), "file": name,
                     "url": url, "domain": norm.split("/", 1)[0] if norm else "",
                     "md5": "" if url else hashlib.md5(data).hexdigest()})
        save(rows)
    except Exception as e:                                             # noqa: BLE001
        print(f"bill-picks: ledger not written for {name} — {e}", file=sys.stderr)


def matches(row, key):
    if row.get("outcome"):
        return False
    if key == row["file"]:
        return True
    return bool(row["url"]) and normalise_url(key) == normalise_url(row["url"])


def slug(path):
    return pathlib.Path(path).stem if path else ""


def cmd_settle(a):
    if a.outcome in ("duplicate", "replaced") and not a.held:
        print("bill-picks: a duplicate or replaced pick names the held record with --held")
        return 1
    rows = load()
    hit = [r for r in rows if matches(r, a.key)]
    if not hit:
        print(f"bill-picks: no unsettled pick matches {a.key} — not one of Bill's, nothing written")
        return 1
    r = hit[0]
    r.update(outcome=a.outcome, record=slug(a.record) if a.record else "", held=slug(a.held) if a.held else "",
             note=a.note or "")
    save(rows)
    print(f"bill-picks: {r['file']} -> {a.outcome}")
    return 0


def dispositions():
    """normalised URL -> its disposition in the URL log: `admitted` if it was ever admitted
    (an acquisition line logged after the admission must not hide it), else the last."""
    out = {}
    if URL_LOG.exists():
        for ln in URL_LOG.read_text(encoding="utf-8", errors="replace").splitlines():
            parts = [p.strip() for p in ln.split("|")]
            if len(parts) >= 3 and parts[1] in ("admitted", "dropped", "contradiction", "acquisition"):
                if out.get(parts[2]) != "admitted":
                    out[parts[2]] = parts[1]
    return out


def bare(n):
    """A normalised URL without its query string."""
    return n.split("?", 1)[0]


def lookup(table, n):
    """table[n], else the entry whose key matches n with both query strings dropped."""
    if n in table:
        return table[n]
    b = bare(n)
    for k, v in table.items():
        if bare(k) == b:
            return v
    return None


def md5_records():
    """md5 -> the raw record whose artefact has those bytes."""
    out = {}
    if MD5_INDEX.exists():
        with MD5_INDEX.open(newline="", encoding="utf-8", errors="replace") as f:
            for r in csv.DictReader(f):
                a = r.get("artefact", "")
                if a.startswith("raw/"):
                    out.setdefault(r["md5"], a)
    return out


def ingested(artefact):
    """The `ingested:` date of the record an artefact belongs to, or ''."""
    md = (REPO / artefact).with_suffix(".md")
    try:
        for ln in md.read_text(encoding="utf-8", errors="replace").splitlines()[1:60]:
            if ln.startswith("ingested:"):
                return ln.split(":", 1)[1].strip()[:10]
    except OSError:
        pass
    return ""


def drop_codes():
    out = {}
    for p in sorted(glob.glob(DROP_LOGS)):
        with open(p, newline="", encoding="utf-8", errors="replace") as f:
            for r in csv.DictReader(f):
                out[normalise_url(r.get("url", ""))] = r.get("reason", "")
    return out


def held_files():
    out = {}
    if URL_INDEX.exists():
        with URL_INDEX.open(newline="", encoding="utf-8", errors="replace") as f:
            for r in csv.DictReader(f):
                out.setdefault(r["url_normalized"], r["file"])
    return out


def cmd_fill():
    rows = load()
    disp, codes, held, by_md5 = dispositions(), drop_codes(), held_files(), md5_records()
    settled = 0
    for r in rows:
        if r.get("outcome"):
            continue
        if not r["url"]:
            art = by_md5.get(r.get("md5", ""))
            if not art:
                continue
            if ingested(art) >= r["pulled"]:
                r.update(outcome="admitted", record=slug(art))
            else:
                r.update(outcome="duplicate", held=slug(art), note="byte-identical to the held artefact")
        else:
            n = normalise_url(r["url"])
            d, code, h = lookup(disp, n), lookup(codes, n) or "", lookup(held, n) or ""
            if d == "admitted":
                r.update(outcome="admitted", record=slug(h))
            elif d == "dropped" or code:
                if code in DUP_CODES and h or (not code and h):
                    r.update(outcome="duplicate", held=slug(h), note=code)
                else:
                    r.update(outcome="dropped", note=code)
            elif h:  # held, but ingest logged no disposition: the record's date decides
                if ingested(h) >= r["pulled"]:
                    r.update(outcome="admitted", record=slug(h))
                else:
                    r.update(outcome="duplicate", held=slug(h), note="held before the pick")
            else:
                continue
        settled += 1
        print(f"  {r['file']} -> {r['outcome']}" + (f" (held: {r['held']})" if r.get("held") else ""))
    if settled:
        save(rows)
    waiting = sum(1 for r in rows if not r.get("outcome"))
    print(f"bill-picks: settled {settled}; {waiting} unsettled")
    return 0


def cmd_report():
    rows = load()
    print(f"bill-picks: {len(rows)} picks")
    for k, v in collections.Counter(r.get("outcome") or "unsettled" for r in rows).most_common():
        print(f"  {k}: {v}")
    print("domains:")
    for k, v in collections.Counter(r["domain"] for r in rows if r["domain"]).most_common():
        print(f"  {v:4d}  {k}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--settle", nargs=2, metavar=("KEY", "OUTCOME"))
    g.add_argument("--fill", action="store_true")
    g.add_argument("--report", action="store_true")
    ap.add_argument("--record")
    ap.add_argument("--held")
    ap.add_argument("--note")
    a = ap.parse_args()
    if a.settle:
        a.key, a.outcome = a.settle
        if a.outcome not in OUTCOMES:
            ap.error(f"OUTCOME is one of {', '.join(OUTCOMES)}")
        return cmd_settle(a)
    return cmd_fill() if a.fill else cmd_report()


if __name__ == "__main__":
    sys.exit(main())
