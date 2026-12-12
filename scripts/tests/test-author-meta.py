"""Unit test of scripts/author-meta.py's person test on Arabic-script bylines.

Arabic has no capitals, so the Latin test filed every Arabic-script writer under `byline:`
(Youm7, Hespress), which `wiki/schemas.md` §4 keeps for non-person credits. Names must reach
`author:`; outlets, datelines and desks must not (Corpus housekeeping 238 and 253).

Run: python scripts/tests/test-author-meta.py
"""
import importlib.util
import os
import pathlib
import sys

REPO = str(pathlib.Path(__file__).resolve().parents[2])
sys.path.insert(0, os.path.join(REPO, "scripts"))
spec = importlib.util.spec_from_file_location("am", os.path.join(REPO, "scripts", "author-meta.py"))
am = importlib.util.module_from_spec(spec)
spec.loader.exec_module(am)

PEOPLE = ["هبة السيد", "إبراهيم قاسم", "ولاء نعمه الله", "محسن عبد الرازق", "هبهَ وهـدان",
          "Angelo Costa"]
CREDITS = ["Le Nouveau Gabon", "The BizLens", "Ndjamena Hebdo", "Statistics Botswana", "Unicef Sierra Leone",
           "Branded Content", "Nova Vaga", "Ecobank Guiné-Bissau", "القاهرة", "سونا", "هسبريس من الرباط", "تحرير الصباح نيوز", "بوابة التكنولوجيا المالية",
           "أ ش أ", "مصر تايمز", "اندبندنت عربية", "غرفة الأخبار", "مدير النشر", "ســـودانس بـوست",
           "La Rédaction"]

fails = []
for n in PEOPLE:
    people, byline = am.normalise([n])
    if people != [n] or byline:
        fails.append(f"person filed as byline: {n!r} -> {people}, {byline!r}")
for n in CREDITS:
    people, byline = am.normalise([n])
    if people or not byline:
        fails.append(f"credit filed as person: {n!r} -> {people}, {byline!r}")

# A five-author SURNAME Given byline survives whole (2023-12-07-gin-agt-rapport-parallele-cnucc).
FIVE = ("DIALLO Oumar Kanah; SAOROMOU Robert Péguitha; DIALLO Boubacar Atighou; HANN Fatoumata; "
        "DIALLO Boubacar Koubia")
people, _ = am.normalise([FIVE], "Association Guinéenne pour la Transparence")
if len(people) != 5:
    fails.append(f"five authors became {len(people)}: {people}")

# write_fields keeps a CRLF file CRLF and writes every author.
import tempfile
with tempfile.TemporaryDirectory() as tmp:
    f = os.path.join(tmp, "x.md")
    open(f, "wb").write(b'---\r\ntype: source\r\npublisher: "X"\r\nauthor: ""\r\nbyline: Y\r\n---\r\nbody\r\n')
    am.write_fields(f, people)
    out = open(f, "rb").read()
    if b"\n" in out.replace(b"\r\n", b"") or out.count("; ".encode()) != 4 or b"byline" in out:
        fails.append(f"write_fields: {out!r}")

# An institution's release keeps only a name its text prints (housekeeping 249 (b)).
BODY = "Communique. The Minister, Hon. Jane Banda, opened the forum.\n\nSigned: Jane BANDA"
if am.printed(["Jane Banda", "John Webadmin"], BODY) != ["Jane Banda"]:
    fails.append(f"printed: {am.printed(['Jane Banda', 'John Webadmin'], BODY)!r}")
if am.printed(["Akosua Mensah"], "No signature here.") != []:
    fails.append("printed: an unprinted name kept")

for f in fails:
    print("FAIL", f.encode("ascii", "backslashreplace").decode())
print(f"test-author-meta: {len(PEOPLE) + len(CREDITS) + 4 - len(fails)} of {len(PEOPLE) + len(CREDITS) + 4} ok")
sys.exit(1 if fails else 0)
