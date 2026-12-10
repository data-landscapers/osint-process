"""Unit test of scripts/page-length.py --trimmed: GREW only where the page ends over its line.

A rewrite that leaves a page under its line has nothing to redo, so it is not a failure
(Corpus housekeeping 249d). `measure` and `record` are stubbed: nothing is logged.

Run: python scripts/tests/test-page-length.py
"""
import contextlib
import importlib.util
import io
import os
import pathlib
import sys

REPO = str(pathlib.Path(__file__).resolve().parents[2])
sys.path.insert(0, os.path.join(REPO, "scripts"))
spec = importlib.util.spec_from_file_location("pl", os.path.join(REPO, "scripts", "page-length.py"))
pl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pl)
pl.record = lambda *a: None

fails = []
for name, before, after, over, want in [
    ("grew, still under", 2000, 2100, False, 0),
    ("grew, now over", 2400, 2600, True, 2),
    ("shrank", 2900, 2400, False, 0),
]:
    pl.measure = lambda p, after=after, over=over: ("wiki/x.md", {"effective": after, "over": over})
    sys.argv = ["page-length.py", "--trimmed", "wiki/x.md", "--before", str(before)]
    with contextlib.redirect_stdout(io.StringIO()):
        got = pl.main()
    if got != want:
        fails.append(f"{name}: exit {got}, want {want}")

for f in fails:
    print("FAIL", f)
print(f"test-page-length: {3 - len(fails)} of 3 ok")
sys.exit(1 if fails else 0)
