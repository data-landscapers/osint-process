"""Unit test of raw-url-index.py --append's same-night race report (Corpus housekeeping 249 (c)).

Two slices that each pass `--check` before either appends hold one document twice. The second
append sees the first's row, so it reports HELD-ALSO with the other file, and still appends:
fan-out records share a URL on purpose.

Run: python scripts/tests/test-raw-url-index-append.py
"""
import contextlib
import importlib.util
import io
import os
import pathlib
import sys
import tempfile

REPO = str(pathlib.Path(__file__).resolve().parents[2])
sys.path.insert(0, os.path.join(REPO, "scripts"))
spec = importlib.util.spec_from_file_location("rui", os.path.join(REPO, "scripts", "raw-url-index.py"))
rui = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rui)

fails = []
with tempfile.TemporaryDirectory() as tmp:
    rui.INDEX = os.path.join(tmp, "raw-url-index.csv")
    url = "https://example.org/decret-2-23-951-portant-creation-de-la-commission"
    for f, want in (("raw/2026/a.md", ""), ("raw/2026/a.md", ""), ("raw/2026/b.md", "raw/2026/a.md")):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            rui.cmd_append(url, f, "2026-12-08")
        got = err.getvalue()
        if want and want not in got:
            fails.append(f"{f}: no HELD-ALSO for {want}: {got!r}")
        if not want and got:
            fails.append(f"{f}: reported against itself: {got!r}")
    if len(rui.load()) != 3:
        fails.append(f"append refused a row: {len(rui.load())} rows")

for f in fails:
    print("FAIL", f)
print(f"test-raw-url-index-append: {4 - len(fails)} of 4 ok")
sys.exit(1 if fails else 0)
