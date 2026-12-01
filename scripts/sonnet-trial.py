"""Phase A Sonnet trial (Bill, 2026-11-30): sample, score and report. Spec: wiki/sonnet-trial.md.

  python scripts/sonnet-trial.py --sample <night>   # writes check-list.txt + key.csv in the night's folder
  python scripts/sonnet-trial.py --score <night>    # opus.csv vs key.csv -> logs/sonnet-trial.csv, overrule.txt
  python scripts/sonnet-trial.py --status           # trial nights, agreement, false drops, blind-classify split
"""
import argparse, csv, glob, os, random, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "logs", "sonnet-trial.csv")
BLIND = os.path.join(ROOT, "logs", "blind-classify.csv")
DISPS = {"admitted", "contradiction", "acquisition", "deleted"}


def folder(night):
    return os.path.join(ROOT, "sweep", "ingest", "sonnet-trial", night)


def sample(night, n):
    rows = []
    for p in sorted(glob.glob(os.path.join(folder(night), "dispositions-*.csv"))):
        with open(p, encoding="utf-8", newline="") as fh:
            rows += [r for r in csv.DictReader(fh)]
    if not rows:
        sys.exit("sonnet-trial: no dispositions files for " + night)
    held = [r for r in rows if r["disposition"] != "admitted"]
    adm = [r for r in rows if r["disposition"] == "admitted"]
    random.Random(night).shuffle(adm)
    pick = held + adm[:n]
    random.Random(night + "x").shuffle(pick)
    with open(os.path.join(folder(night), "check-list.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("".join(r["target"] + "\n" for r in pick))
    with open(os.path.join(folder(night), "key.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["item", "kind", "sonnet"])
        for r in pick:
            w.writerow([r["target"], "admitted" if r["disposition"] == "admitted" else "held", r["disposition"]])
    print(f"sonnet-trial: {len(held)} held + {min(n, len(adm))} of {len(adm)} admitted to check")


def score(night):
    with open(os.path.join(folder(night), "key.csv"), encoding="utf-8") as fh:
        key = {r["item"]: r for r in csv.DictReader(fh)}
    opus = {}
    p = os.path.join(folder(night), "opus.csv")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            opus = {r["item"].strip(): r["disposition"].strip().lower() for r in csv.DictReader(fh)}
    new = not os.path.exists(LOG)
    over = []
    with open(LOG, "a", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        if new:
            w.writerow(["night", "item", "kind", "sonnet", "opus", "agree"])
        for item, k in key.items():
            o = opus.get(item, "missing")
            o = o if o in DISPS else "missing"
            w.writerow([night, item, k["kind"], k["sonnet"], o, int(o == k["sonnet"])])
            if k["kind"] == "held" and o == "admitted":
                over.append(item)
    with open(os.path.join(folder(night), "overrule.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("".join(i + "\n" for i in over))
    print(f"sonnet-trial: scored {len(key)}; {len(over)} held item(s) Opus would admit -> overrule.txt")


def status():
    if not os.path.exists(LOG):
        print("sonnet-trial: 0 nights")
        return
    with open(LOG, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    nights = sorted({r["night"] for r in rows})
    out = [f"sonnet-trial: {len(nights)} nights ({', '.join(nights)})"]
    for kind in ("held", "admitted"):
        k = [r for r in rows if r["kind"] == kind]
        if k:
            out.append(f"{kind} {sum(int(r['agree']) for r in k)}/{len(k)} agree")
    out.append(f"false drops {sum(1 for r in rows if r['kind'] == 'held' and r['opus'] == 'admitted')}")
    if os.path.exists(BLIND):
        with open(BLIND, encoding="utf-8") as fh:
            b = list(csv.reader(fh))
        for label, sel in (("trial", lambda n: n in nights), ("baseline", lambda n: n not in nights)):
            s = [r for r in b if len(r) >= 8 and r[0][:4].isdigit() and sel(r[0])]
            if s:
                out.append(f"blind {label} place {100 * sum(r[4] == '1' for r in s) // len(s)}% "
                           f"subject {100 * sum(r[7] == '1' for r in s) // len(s)}% (n={len(s)})")
    print(" · ".join(out))


ap = argparse.ArgumentParser()
ap.add_argument("--sample")
ap.add_argument("--score")
ap.add_argument("--status", action="store_true")
ap.add_argument("--n", type=int, default=30)
a = ap.parse_args()
if a.sample:
    sample(a.sample, a.n)
elif a.score:
    score(a.score)
else:
    status()
