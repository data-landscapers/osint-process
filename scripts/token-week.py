"""Tokens for one week of OSINT sessions, priced at API list rates (strategic review R174).

Usage: python scripts/token-week.py [YYYY-MM-DD]   (week start, UTC; default 2026-11-23)
Reads the Claude Code transcripts (sub-agents included), deduplicates by message id, prices
input, output, cache reads and 5-minute / 1-hour cache writes apart, counts Exa tool calls, and
pairs tokens with the weekly-usage readings in logs/usage-log.csv.
"""
import json, os, sys, glob, csv, collections, datetime as dt
ROOT = os.path.expanduser(r"~\.claude\projects\C--OSINT")
START = dt.datetime.fromisoformat((sys.argv[1] if len(sys.argv) > 1 else "2026-11-23") + "T00:00:00+00:00")
END = START + dt.timedelta(days=7)
# API list rates $/MTok (input, output, cache read), as of 2026-11-30; cache writes are 1.25x (5 min) / 2x (1 h) input
RATES = {
    "claude-fable-5-2": (8, 40, 0.20), "claude-fable-5-1": (10, 50, 0.25), "claude-fable-5": (10, 50, 1.0),
    "claude-opus-5-5": (4, 20, 0.20), "claude-opus-5": (5, 25, 0.50), "claude-opus-4-8": (5, 25, 0.50),
    "claude-sonnet-5-5": (2, 10, 0.10), "claude-sonnet-5": (2, 10, 0.20), "claude-sonnet-4-6": (3, 15, 0.30),
    "claude-haiku-5-5": (0.10, 0.50, 0.01), "claude-haiku-4-5": (1, 5, 0.10),
}
msgs = {}
exa = {}
files = [p for p in glob.glob(os.path.join(ROOT, "**", "*.jsonl"), recursive=True)
         if os.path.getmtime(p) >= (START - dt.timedelta(days=1)).timestamp()]
for p in files:
    with open(p, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if '"assistant"' not in line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            if r.get("type") != "assistant":
                continue
            m = r.get("message") or {}
            ts = r.get("timestamp")
            if not ts or not m.get("id"):
                continue
            t = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
            if not (START - dt.timedelta(days=1) <= t < END + dt.timedelta(days=1)):
                continue
            model = m.get("model")
            if not model or model == "<synthetic>":
                continue
            u = m.get("usage") or {}
            msgs[m["id"]] = (t, model, u, "subagents" in p)
            for b in m.get("content") or []:
                if b.get("type") == "tool_use" and "exa" in (b.get("name") or "").lower():
                    exa[b.get("id")] = (t, b.get("name"))

def cost(model, u):
    i, o, cr = RATES[model]
    cc = u.get("cache_creation") or {}
    w1h = cc.get("ephemeral_1h_input_tokens", 0) or 0
    w5 = cc.get("ephemeral_5m_input_tokens")
    if w5 is None:
        w5 = (u.get("cache_creation_input_tokens", 0) or 0) - w1h
    vals = dict(inp=u.get("input_tokens", 0) or 0, out=u.get("output_tokens", 0) or 0,
                cr=u.get("cache_read_input_tokens", 0) or 0, w5=w5, w1h=w1h)
    usd = (vals["inp"] * i + vals["out"] * o + vals["cr"] * cr + vals["w5"] * i * 1.25 + vals["w1h"] * i * 2) / 1e6
    return vals, usd

K = ["inp", "out", "cr", "w5", "w1h"]
bymodel = collections.defaultdict(lambda: collections.Counter())
byday = collections.defaultdict(lambda: collections.Counter())
unpriced = collections.Counter()
rows = []
for mid, (t, model, u, sub) in msgs.items():
    if model not in RATES:
        unpriced[model] += 1
        continue
    v, usd = cost(model, u)
    rows.append((t, sum(v[k] for k in K), usd))
    if not (START <= t < END):
        continue
    c = bymodel[model]
    for k in K: c[k] += v[k]
    c["usd"] += usd; c["msgs"] += 1; c["sub_msgs"] += sub
    d = byday[t.date().isoformat()]
    for k in K: d[k] += v[k]
    d["usd"] += usd; d["msgs"] += 1
rows.sort()
exad = collections.Counter(t.date().isoformat() for t, n in exa.values() if START <= t < END)
exan = collections.Counter(n for t, n in exa.values() if START <= t < END)
json.dump(dict(files=len(files), bymodel=bymodel, byday=byday, unpriced=unpriced, exa_by_day=exad, exa_by_tool=exan),
          sys.stdout, indent=1, default=str)

# intervals between usage readings
read = []
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logs", "usage-log.csv"), encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        v = r["7d usage"].strip()
        if not v.endswith("%"):
            continue
        t = dt.datetime.fromisoformat(f'{r["Date"]}T{r["Time (UTC)"]}+00:00')
        read.append((t, int(v[:-1])))
read.sort()
print("\nINTERVALS")
for (a, pa), (b, pb) in zip(read, read[1:]):
    if b < START - dt.timedelta(days=1) or a > END + dt.timedelta(days=1):
        continue
    tok = sum(n for t, n, _ in rows if a <= t < b)
    usd = sum(x for t, n, x in rows if a <= t < b)
    print(a.isoformat(), b.isoformat(), pa, pb, pb - pa, tok, round(usd, 2))
