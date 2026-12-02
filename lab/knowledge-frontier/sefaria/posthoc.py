"""Post-hoc (NOT pre-registered) red-team numbers + descriptive counts. usage: posthoc.py WORKDIR PRIVDIR OUTDIR
Outputs aggregates only. Reads the private triangle list; never writes names."""
import sys, json, collections, numpy as np, pandas as pd
W, PRIV, OUT = sys.argv[1:4]
idx = json.load(open(f"{W}/index.json")); bt = {}
def walk(n):
    if "contents" in n:
        for c in n["contents"]: walk(c)
    elif "title" in n: bt[n["title"]] = set(n.get("base_text_titles") or [])
for n in idx: walk(n)
rows = json.load(open(f"{PRIV}/sefaria_triangles_PRIVATE.json"))["A-COM/book"]
sh = lambda r: bool(set.intersection(*[bt.get(x, set()) for x in r["tri"]]))
out = {"A-COM/book": {"n": len(rows)}}
raw = np.array([r["ratio"] < .5 for r in rows]); shared = np.array([sh(r) for r in rows])
out["A-COM/book"].update({"share_all3_have_common_official_base_text": round(float(shared.mean()), 3),
    "raw_hollow_rate_when_common_base": round(float(raw[shared].mean()), 4), "raw_hollow_rate_when_no_common_base": round(float(raw[~shared].mean()), 4),
    "median_ratio_common_base": round(float(np.median([r["ratio"] for r, s in zip(rows, shared) if s])), 3),
    "median_ratio_no_common_base": round(float(np.median([r["ratio"] for r, s in zip(rows, shared) if not s])), 3),
    "share_strat_L2_within_0.99_1.01": round(float(np.mean([.99 < r["strat_L2"] < 1.01 for r in rows])), 3),
    "max_ratio": round(float(max(r["ratio"] for r in rows)), 3)})
v = collections.defaultdict(list)
for r, s in zip(rows, shared): v[r["verdict"]].append(s)
out["A-COM/book"]["common_base_share_by_verdict"] = {k: round(float(np.mean(x)), 3) for k, x in v.items()}
for k in ("A-COM/L2", "A-CIT/L2"):
    rr = json.load(open(f"{PRIV}/sefaria_triangles_PRIVATE.json"))[k]
    out[k] = {"share_strat_L2_within_0.99_1.01": round(float(np.mean([.99 < r["strat_L2"] < 1.01 for r in rr])), 3), "n": len(rr)}
# descriptive: link-type groups, A-COM definition vs official `dependence`
df = pd.read_pickle(f"{W}/links.pkl"); books = json.load(open(f"{W}/books.json")); titles = set(books)
def res(n):
    if n in titles: return n
    p = n.split(", ")
    for i in range(len(p) - 1, 0, -1):
        q = ", ".join(p[:i])
        if q in titles: return q
rm = {n: res(n) for n in set(df.t1) | set(df.t2)}
COM = {"commentary", "super_commentary", "super commentary", "targum"}; CIT = {"quotation", "quotation_auto", "quotation_auto_tanakh", "allusion"}
grp = np.where(df.type.isin(COM), "A-COM", np.where(df.type.isin(CIT), "A-CIT", "A-OTH"))
out["links_total"] = len(df); out["links_by_group"] = dict(collections.Counter(grp)); out["blank_type_links"] = int((df.type == "").sum())
c = df[df.type.isin(COM)]
isdep = lambda b: (books.get(b, {}).get("dep") or "").lower() in ("commentary", "targum")
out["A-COM_share_with_official_dependence_on_a_side"] = round(float(np.mean([isdep(rm[a]) or isdep(rm[b]) for a, b in zip(c.t1, c.t2)])), 4)
out["unresolved_names"] = int(sum(v is None for v in rm.values()))
json.dump(out, open(f"{OUT}/sefaria_posthoc.json", "w"), indent=1)
print(json.dumps(out, indent=1))
