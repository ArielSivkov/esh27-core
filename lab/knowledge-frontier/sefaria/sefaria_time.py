"""Time machine of ideas, as pre-registered in PREREG_sefaria_time_v0.md. usage: sefaria_time.py WORKDIR PRIVDIR OUTDIR"""
import sys, json, re, collections, urllib.request, urllib.parse, os
from concurrent.futures import ThreadPoolExecutor
W, PRIV, OUT = sys.argv[1:4]
import numpy as np, pandas as pd, time
T0 = time.time()
def log(*a): print(f"[{time.time()-T0:6.0f}s]", *a, flush=True)
books = json.load(open(f"{W}/books.json")); titles = set(books)
df0 = pd.read_pickle(f"{W}/links.pkl")
VERSES = [("Genesis", 1, 1), ("Genesis", 1, 27), ("Genesis", 2, 24), ("Genesis", 12, 1), ("Genesis", 22, 2), ("Exodus", 3, 14), ("Exodus", 19, 6), ("Exodus", 20, 2), ("Exodus", 20, 12),
          ("Leviticus", 19, 18), ("Numbers", 6, 24), ("Deuteronomy", 6, 4), ("Deuteronomy", 6, 5), ("Deuteronomy", 30, 14), ("Isaiah", 2, 4), ("Isaiah", 6, 3), ("Micah", 6, 8),
          ("Habakkuk", 2, 4), ("Psalms", 23, 1), ("Psalms", 121, 1)]
COM = {"commentary", "super_commentary", "super commentary", "targum"}
_rc = {}
def res(n):
    if n in _rc: return _rc[n]
    r = n if n in titles else None
    if r is None:
        p = n.split(", ")
        for i in range(len(p) - 1, 0, -1):
            q = ", ".join(p[:i])
            if q in titles: r = q; break
    _rc[n] = r; return r
def l1(b): c = books[b]["cats"]; return c[0] if c else "?"
def rng(loc):
    parts = loc.split("-")[:2]
    try:
        a = tuple(int(x) for x in parts[0].split(":"))
        if len(a) != 2: return None
        if len(parts) == 1: return a, a
        bpart = [int(x) for x in parts[1].split(":")]
        b = (a[0], bpart[0]) if len(bpart) == 1 else tuple(bpart)
        return (a, b) if len(b) == 2 else None
    except ValueError: return None
# ---- 1. links touching the 20 verses ----
inc = []  # (verse_idx, linking_book, type)
for bk in sorted({v[0] for v in VERSES}):
    for side, other, ot in (("c1", "t2", "t1"), ("c2", "t1", "t2")):
        sub = df0[df0[ot if False else ("t1" if side == "c1" else "t2")] == bk]
        loc = [c[len(bk):].strip() for c in sub[side].values]
        rg = [rng(x) for x in loc]
        for vi, (b, c, v) in enumerate(VERSES):
            if b != bk: continue
            for (r, t, ob) in zip(rg, sub.type.values, sub[other].values):
                if r and r[0] <= (c, v) <= r[1]:
                    lb = res(ob)
                    if lb and l1(lb) != "Reference" and lb != bk: inc.append((vi, lb, t))
log("incidences (link rows touching the 20 verses, other end resolved, not Reference, not same book)", len(inc))
need = sorted({b for _, b, _ in inc})
# ---- 2. era / compDate ----
cache = f"{W}/era.json"; era = json.load(open(cache)) if os.path.exists(cache) else {}
def get(t):
    for _ in range(3):
        try:
            d = json.load(urllib.request.urlopen("https://www.sefaria.org/api/v2/raw/index/" + urllib.parse.quote(t.replace(" ", "_")), timeout=30))
            return t, {"era": d.get("era"), "compDate": d.get("compDate")}
        except Exception: pass
    return t, None
todo = [b for b in need if b not in era]; log("books", len(need), "to fetch", len(todo))
with ThreadPoolExecutor(8) as ex:
    for t, v in ex.map(get, todo): era[t] = v
json.dump(era, open(cache, "w"))
ORDER = ["Tannaim", "Amoraim", "Geonim", "Rishonim", "Acharonim", "Modern"]
EMAP = {"T": "Tannaim", "A": "Amoraim", "GN": "Geonim", "RI": "Rishonim", "RM": "Rishonim", "RA": "Rishonim", "AH": "Acharonim", "AM": "Acharonim", "AA": "Acharonim", "CO": "Modern"}
def period(b):
    e = era.get(b) or {}
    if e.get("era") in EMAP: return EMAP[e["era"]], "official"
    d = e.get("compDate")
    if d:
        m = sum(d[:2]) / len(d[:2]); return ("Tannaim" if m < 220 else "Amoraim" if m < 600 else "Geonim" if m < 1040 else "Rishonim" if m < 1500 else "Acharonim" if m < 1900 else "Modern"), "fallback"
    return None, "none"
P = {b: period(b) for b in need}
log("period source", dict(collections.Counter(s for _, s in P.values())))
# ---- 3. analysis ----
def analyse(linkset, thr=2.0, drop_top=False, official_only=False):
    pairs = {(vi, b) for vi, b, t in inc if (linkset == "ALL" or t in COM)}
    if official_only: pairs = {(vi, b) for vi, b in pairs if P[b][1] == "official"}
    pairs = {(vi, b) for vi, b in pairs if P[b][0]}
    if drop_top:
        cnt = collections.Counter(b for _, b in pairs); byw = collections.defaultdict(list)
        for b, n in cnt.items(): byw[l1(b)].append((n, b))
        drop = {b for w, xs in byw.items() for n, b in sorted(xs, reverse=True)[:5]}; pairs = {(vi, b) for vi, b in pairs if b not in drop}
    n = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.Counter()))  # n[v][p][w]
    for vi, b in pairs: n[vi][P[b][0]][l1(b)] += 1
    tot = {vi: {p: sum(c.values()) for p, c in d.items()} for vi, d in n.items()}
    E, R = {}, {}
    for vi in n:
        base_num, base_den = collections.defaultdict(float), collections.defaultdict(float)
        for vj in n:
            if vj == vi: continue
            for p, c in n[vj].items():
                for w, k in c.items(): base_num[(p, w)] += k
                base_den[p] += tot[vj][p]
        for w in {w for p in n[vi] for w in n[vi][p]}:
            for p in ORDER:
                k = n[vi].get(p, {}).get(w, 0)
                if k < 2: continue
                if R.get((vi, w)) is None: R[(vi, w)] = p
                bsh = base_num[(p, w)] / base_den[p] if base_den[p] else 0
                s = k / tot[vi][p]
                if (bsh == 0 or s / bsh >= thr) and E.get((vi, w)) is None: E[(vi, w)] = p
    idx = {p: i for i, p in enumerate(ORDER)}
    def pair_test(M, a, b, cmp):
        both = [vi for vi in n if (vi, a) in M and (vi, b) in M]
        return {"n_both": len(both), "share_ok": round(sum(cmp(idx[M[(vi, a)]], idx[M[(vi, b)]]) for vi in both) / len(both), 3) if both else None}
    out = {"n_books": len({b for _, b in pairs}), "n_incidences": len(pairs), "verses_with_data": len(n)}
    out["H11_chasidut_not_earlier_than_kabbalah"] = pair_test(E, "Chasidut", "Kabbalah", lambda c, k: c >= k)
    out["H12_halakhah_not_later_than_kabbalah"] = pair_test(E, "Halakhah", "Kabbalah", lambda h, k: h <= k)
    out["raw_H11"] = pair_test(R, "Chasidut", "Kabbalah", lambda c, k: c >= k); out["raw_H12"] = pair_test(R, "Halakhah", "Kabbalah", lambda h, k: h <= k)
    peak = [max(ORDER, key=lambda p: tot[vi].get(p, 0)) for vi in n]; out["H13_acharonim_largest_period_verses"] = int(sum(x == "Acharonim" for x in peak)); out["peak_period_counts"] = dict(collections.Counter(peak))
    seq = lambda M: sum(all((vi, w) in M for w in ("Halakhah", "Kabbalah", "Chasidut")) and idx[M[(vi, "Halakhah")]] < idx[M[(vi, "Kabbalah")]] < idx[M[(vi, "Chasidut")]] for vi in n)
    out["seq_halakhah_kabbalah_chasidut_strict"] = {"controlled": int(seq(E)), "raw": int(seq(R))}
    for M, name in ((E, "entry_period_counts_controlled"), (R, "entry_period_counts_raw")):
        out[name] = {w: dict(collections.Counter(M[(vi, ww)] for (vi, ww) in M if ww == w)) for w in ("Halakhah", "Kabbalah", "Chasidut", "Midrash", "Talmud", "Jewish Thought", "Responsa")}
    out["verses_with_world_entry"] = {w: int(sum(1 for (vi, ww) in E if ww == w)) for w in ("Halakhah", "Kabbalah", "Chasidut")}
    return out, E, R
res_ = {"params": {"verses": len(VERSES), "thr": 2.0}, "period_source": dict(collections.Counter(s for _, s in P.values())), "undated_books": int(sum(1 for p, s in P.values() if p is None)), "books": len(need)}
main, E, R = analyse("COM"); res_["V-COM_controlled"] = main; log("V-COM", json.dumps(main)[:600])
_a, Eall, Rall = analyse("ALL"); res_["V-ALL_controlled"] = _a
res_["V-COM_drop_top5_books_per_world"] = analyse("COM", drop_top=True)[0]
res_["V-COM_official_era_only"] = analyse("COM", official_only=True)[0]
res_["V-ALL_official_era_only"] = analyse("ALL", official_only=True)[0]
for thr in (1.5, 3.0): res_[f"V-COM_threshold_{thr}"] = analyse("COM", thr=thr)[0]
def supported(a, key, need=0.7): d = a[key]; return None if d["n_both"] < 10 else bool(d["share_ok"] >= need)
res_["hypotheses"] = {"H11": {"V-COM": main["H11_chasidut_not_earlier_than_kabbalah"], "supported": supported(main, "H11_chasidut_not_earlier_than_kabbalah")},
                      "H12": {"V-COM": main["H12_halakhah_not_later_than_kabbalah"], "supported": supported(main, "H12_halakhah_not_later_than_kabbalah")},
                      "H13": {"verses": main["H13_acharonim_largest_period_verses"], "supported": bool(main["H13_acharonim_largest_period_verses"] >= 15)}}
res_["robust_H11"] = {k: supported(res_[k], "H11_chasidut_not_earlier_than_kabbalah") for k in ("V-COM_controlled", "V-ALL_controlled", "V-COM_official_era_only", "V-ALL_official_era_only")}
res_["robust_H12"] = {k: supported(res_[k], "H12_halakhah_not_later_than_kabbalah") for k in ("V-COM_controlled", "V-ALL_controlled", "V-COM_official_era_only", "V-ALL_official_era_only")}
json.dump(res_, open(f"{OUT}/sefaria_time_summary.json", "w"), indent=1, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))
# private per-verse table (for HQ message only)
pv = {f"{b} {c}:{v}": {"entry_controlled": {w: E[(i, w)] for w in ("Halakhah", "Kabbalah", "Chasidut", "Midrash", "Talmud", "Jewish Thought", "Responsa") if (i, w) in E}} for i, (b, c, v) in enumerate(VERSES)}
for i, (b, c, v) in enumerate(VERSES):
    pv[f"{b} {c}:{v}"]["entry_controlled_ALL"] = {w: Eall[(i, w)] for w in ("Halakhah", "Kabbalah", "Chasidut", "Midrash", "Talmud", "Jewish Thought", "Responsa") if (i, w) in Eall}
    pv[f"{b} {c}:{v}"]["entry_raw_ALL"] = {w: Rall[(i, w)] for w in ("Halakhah", "Kabbalah", "Chasidut", "Midrash", "Talmud", "Jewish Thought", "Responsa") if (i, w) in Rall}
json.dump(pv, open(f"{PRIV}/sefaria_time_PRIVATE.json", "w"), ensure_ascii=False)
log("done"); print(json.dumps(res_, ensure_ascii=False, default=str)[:3500])
