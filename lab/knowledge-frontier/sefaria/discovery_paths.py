"""Discovery paths: for each given commentator triple, one verse where all three comment and two verses where only some do.
usage: discovery_paths.py WORKDIR TRIPLES.json OUT.json   (TRIPLES.json = list of 3-lists of book titles; kept outside the repo)"""
import sys, json, collections, re
W, TR, OUTP = sys.argv[1:4]
src = open(__file__.replace("discovery_paths.py", "sefaria_v1.py")).read().split("# ---------- 1. classification")[0]
sys.argv = ["x", W, W, W]; exec(src)
import numpy as np, urllib.request, urllib.parse
COM = {"commentary", "super_commentary", "super commentary", "targum"}
k1, k2, b1, b2, _ = edges(df0[df0.type.isin(COM)], "segment")
cov = collections.defaultdict(set)
for p, nb, ob in ((k1, b2, b1), (k2, b1, b2)):
    m = np.array([l2(x) == "Tanakh/Torah" for x in ob])
    for pp, c in zip(p[m], nb[m]): cov[c].add(pp)
ORDER = ["Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy"]
def nat(p):
    b, loc = p.split("|"); a = [int(x) for x in re.findall(r"\d+", loc)]; return (ORDER.index(b), *a)
def ref(p): b, loc = p.split("|"); return f"{b} {loc}"
def meta(t):
    d = json.load(urllib.request.urlopen("https://www.sefaria.org/api/v2/raw/index/" + urllib.parse.quote(t.replace(" ", "_")), timeout=30))
    return {"title": t, "dates_ce": d.get("compDate"), "sefaria_short_description": d.get("enShortDesc"), "verses_covered_in_torah": len(cov[t])}
out = []
for tri in json.load(open(TR)):
    s = [cov[t] for t in tri]; allv = sorted(s[0] & s[1] & s[2], key=nat)
    pairs = {}
    for i, j, k in ((0, 1, 2), (0, 2, 1), (1, 2, 0)):
        pairs[(i, j)] = sorted((s[i] & s[j]) - s[k], key=nat)
    top2 = sorted(pairs, key=lambda x: -len(pairs[x]))[:2]
    out.append({"commentators": [meta(t) for t in tri], "verses_where_all_three_comment_count": len(allv),
                "verse_all_three_comment": ref(allv[0]),
                "verses_where_only_some_comment": [{"verse": ref(pairs[pr][0]), "comment": [tri[pr[0]], tri[pr[1]]], "missing": [t for t in tri if t not in (tri[pr[0]], tri[pr[1]])][0],
                                                    "how_many_verses_with_this_pattern": len(pairs[pr])} for pr in top2]})
json.dump(out, open(OUTP, "w"), ensure_ascii=False, indent=1); print(json.dumps(out, ensure_ascii=False)[:300])
