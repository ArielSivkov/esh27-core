"""Sefaria link-graph triangle study, as pre-registered in PREREG_sefaria_v0.md.
usage: sefaria_tri.py WORKDIR OUTDIR PRIVDIR
 WORKDIR has links.pkl (from the Sefaria export CSVs), books.json (api/index), dates.json (fetch_dates.py)
 OUTDIR gets aggregate summaries (safe for the repo); PRIVDIR gets full triangle lists (NOT for the repo).
"""
import sys, json, itertools, collections, time
import numpy as np, pandas as pd, scipy.sparse as sp

W, OUT, PRIV = sys.argv[1:4]
T0 = time.time()
def log(*a): print(f"[{time.time()-T0:6.0f}s]", *a, flush=True)

THR_PAIR, THR_EXP, SMIN, SMAX, B, SEED = 100, 20.0, 3, 40, 200, 27
GRAPHS = {"A-COM": {"commentary", "super_commentary", "super commentary", "targum"},
          "A-CIT": {"quotation", "quotation_auto", "quotation_auto_tanakh", "allusion"}}

books = json.load(open(f"{W}/books.json")); titles = set(books)
dates = json.load(open(f"{W}/dates.json"))
df0 = pd.read_pickle(f"{W}/links.pkl")
log("links", len(df0))

_rc = {}
def res(n):
    if n in _rc: return _rc[n]
    r = None
    if n in titles: r = n
    else:
        p = n.split(", ")
        for i in range(len(p) - 1, 0, -1):
            q = ", ".join(p[:i])
            if q in titles: r = q; break
    _rc[n] = r; return r

def l1(b): c = books[b]["cats"]; return c[0] if c else "?"
def l2(b): c = books[b]["cats"]; return "/".join(c[:2]) if c else "?"
def bucket(b):
    d = (dates.get(b) or {}).get("compDate")
    if not d: return "unknown"
    m = sum(d[:2]) / len(d[:2]); return ("<200" if m < 200 else "200-600" if m < 600 else "600-1000" if m < 1000
            else "1000-1500" if m < 1500 else "1500-1800" if m < 1800 else ">1800")
def dep(b): return (books[b].get("dep") or "").lower()

# ---------- closed-form 2x2x2 no-three-way-interaction (== IPF on the three pair margins) ----------
def ipf_x111(N, nA, nB, nC, nAB, nAC, nBC):
    N, nA, nB, nC, nAB, nAC, nBC = [np.asarray(v, float) for v in (N, nA, nB, nC, nAB, nAC, nBC)]
    lo = np.maximum.reduce([np.zeros_like(nAB), nAB + nAC - nA, nAB + nBC - nB, nAC + nBC - nC])
    hi = np.minimum.reduce([nAB, nAC, nBC, N - nA - nB - nC + nAB + nAC + nBC])
    lo2, hi2 = lo.copy(), np.maximum(hi, lo)
    def g(x):
        c = lambda v: np.log(np.maximum(v, 1e-12))
        X111, X110, X101, X011 = x, nAB - x, nAC - x, nBC - x
        X100, X010, X001 = nA - nAB - nAC + x, nB - nAB - nBC + x, nC - nAC - nBC + x
        X000 = N - nA - nB - nC + nAB + nAC + nBC - x
        return c(X111) + c(X001) + c(X100) + c(X010) - c(X101) - c(X011) - c(X110) - c(X000)
    for _ in range(80):
        mid = (lo2 + hi2) / 2; up = g(mid) > 0
        hi2 = np.where(up, mid, hi2); lo2 = np.where(up, lo2, mid)
    return (lo2 + hi2) / 2

def ipf_iter(N, nA, nB, nC, nAB, nAC, nBC):  # reference implementation (as in topo), used for a self-test only
    A = np.array([[N-nA-nB+nAB, nB-nAB], [nA-nAB, nAB]]); Bm = np.array([[N-nA-nC+nAC, nC-nAC], [nA-nAC, nAC]])
    C = np.array([[N-nB-nC+nBC, nC-nBC], [nB-nBC, nBC]]); X = np.ones((2,2,2)) * N / 8
    for _ in range(2000):
        X *= (A / X.sum(2))[:, :, None]; X *= (Bm / X.sum(1))[:, None, :]; X *= (C / X.sum(0))[None, :, :]
    return X[1, 1, 1]

rng0 = np.random.default_rng(1)
for _ in range(5):
    N = 5000; nA, nB, nC = rng0.integers(300, 2000, 3); nAB, nAC, nBC = [int(min(a, b) * rng0.uniform(.1, .5)) for a, b in ((nA, nB), (nA, nC), (nB, nC))]
    a = float(ipf_x111(N, nA, nB, nC, nAB, nAC, nBC)); b = ipf_iter(N, nA, nB, nC, nAB, nAC, nBC)
    assert abs(a - b) < 1e-3 * max(1, b), (a, b)
log("closed-form IPF matches iterative IPF on 5 random cases")

def exp_for(tris, n, pair, N):
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    return ipf_x111(N, n[a], n[b], n[c], pair[a, b], pair[a, c], pair[b, c])

# ---------- build units ----------
def build(types, level, grain):
    d = df0[df0.type.isin(types)]
    def key(cit, t):
        out = []
        for c, x in zip(cit.values, t.values):
            loc = c[len(x):].strip() if c.startswith(x) else c
            s = loc.split("-")[0].strip()
            if grain == "section" and ":" in s: s = s.rsplit(":", 1)[0]
            out.append(x + "|" + s)
        return out
    k1, k2 = key(d.c1, d.t1), key(d.c2, d.t2)
    b1 = d.t1.map(res).values; b2 = d.t2.map(res).values
    ok = np.array([x is not None and y is not None for x, y in zip(b1, b2)])
    log("rows", len(d), "dropped unresolved", int((~ok).sum()))
    k1 = np.array(k1, object)[ok]; k2 = np.array(k2, object)[ok]; b1 = b1[ok]; b2 = b2[ok]
    pid, puniq = pd.factorize(np.concatenate([k1, k2]))
    P1, P2 = pid[:len(k1)], pid[len(k1):]
    bl = sorted(set(b1) | set(b2)); bi = {b: i for i, b in enumerate(bl)}
    B1 = np.array([bi[x] for x in b1]); B2 = np.array([bi[x] for x in b2])
    anchor_book = np.zeros(len(puniq), np.int32); anchor_book[P1] = B1; anchor_book[P2] = B2
    X = np.concatenate([P1, P2]); Y = np.concatenate([B2, B1])  # passage -> neighbour book
    if level == "book": catid_of = np.arange(len(bl)); cats = bl
    else:
        fn = l1 if level == "L1" else l2
        names = [fn(b) for b in bl]; cats = sorted(set(names)); ci = {c: i for i, c in enumerate(cats)}
        catid_of = np.array([ci[x] for x in names])
    C = catid_of[Y]; K = len(cats)
    code = np.unique(X.astype(np.int64) * K + C)
    px, pc = code // K, code % K
    size = np.bincount(px, minlength=len(puniq))
    keep = (size[px] >= SMIN) & (size[px] <= SMAX)
    px, pc = px[keep], pc[keep]
    cnt = collections.Counter()
    start = np.flatnonzero(np.r_[True, px[1:] != px[:-1]]); end = np.r_[start[1:], len(px)]
    for s, e in zip(start, end):
        cnt[(int(anchor_book[px[s]]), tuple(pc[s:e].tolist()))] += 1
    units = [(bl[b], st, n) for (b, st), n in cnt.items()]
    log(level, grain, "passages in universe", sum(n for *_, n in units), "units", len(units), "K", K)
    return cats, units, int((size >= 1).sum())

# ---------- fit ----------
def mats(units, K, idx=None):
    rows, cols, vals = [], [], []
    for i, (_, st, n) in enumerate(units):
        for c in st: rows.append(i); cols.append(c); vals.append(1.0)
    return sp.csr_matrix((vals, (rows, cols)), shape=(len(units), K))

def margins(U, w):
    n = np.asarray(U.T @ w).ravel(); pair = (U.T.multiply(w) @ U).toarray(); return n, pair, float(w.sum())

def analyse(name, level, grain="segment", units_filter=None, do_boot=True, do_strat=True):
    cats, units, npass_all = build(GRAPHS[name], level, grain)
    if units_filter: units = [u for u in units if units_filter(u[0])]
    K = len(cats); U = mats(units, K); cnt = np.array([u[2] for u in units], float)
    n, pair, N = margins(U, cnt)
    S = (pair >= THR_PAIR) & ~np.eye(K, dtype=bool)
    adj = [set(np.flatnonzero(S[i])) for i in range(K)]
    tris = sorted({tuple(sorted((a, b, c))) for a in range(K) for b in adj[a] if b > a for c in adj[a] & adj[b] if c > b})
    log(name, level, grain, "N", int(N), "strong pairs", int(S.sum() // 2), "triangles with 3 strong pairs", len(tris))
    if not tris: return dict(cats=cats, rows=[], N=N, n_tri=0, n_elig=0)
    tris = np.array(tris); ti = {tuple(t): i for i, t in enumerate(tris.tolist())}
    nodes = set(tris.ravel().tolist())
    r_, c_ = [], []
    for i, (_, st, _) in enumerate(units):
        it = sorted(x for x in st if x in nodes)
        if len(it) >= 3:
            for t in itertools.combinations(it, 3):
                j = ti.get(t)
                if j is not None: r_.append(i); c_.append(j)
    R = sp.csr_matrix((np.ones(len(r_)), (r_, c_)), shape=(len(units), len(tris)))
    obs = np.asarray(R.T @ cnt).ravel(); exp = exp_for(tris, n, pair, N)
    elig = exp >= THR_EXP
    ratio = (obs + .5) / (exp + .5)
    res_ = dict(cats=cats, N=N, n_tri=len(tris), n_elig=int(elig.sum()), tris=tris, obs=obs, exp=exp, ratio=ratio, elig=elig)
    ub = [u[0] for u in units]
    if do_strat:
        for lab, fn in (("L2", lambda b: l2(b)), ("period", bucket)):
            sl = np.array([fn(b) for b in ub]); e2 = np.zeros(len(tris))
            for s in set(sl):
                m = sl == s; Us = U[m]; ns, ps, Ns = margins(Us, cnt[m])
                e2 += exp_for(tris, ns, ps, Ns)
            res_["strat_" + lab] = (obs + .5) / (e2 + .5)
    if do_boot:
        rng = np.random.default_rng(SEED); ubk = sorted(set(ub)); bix = {b: i for i, b in enumerate(ubk)}
        ubi = np.array([bix[b] for b in ub]); idx = np.flatnonzero(elig); tr = tris[idx]; rat = []
        for _ in range(B):
            mult = np.bincount(rng.integers(0, len(ubk), len(ubk)), minlength=len(ubk)); w = cnt * mult[ubi]
            nb, pb, Nb = margins(U, w); o = np.asarray(R[:, idx].T @ w).ravel(); e = exp_for(tr, nb, pb, Nb)
            rat.append((o + .5) / (e + .5))
        rat = np.array(rat); lo = np.full(len(tris), np.nan); hi = lo.copy()
        lo[idx] = np.percentile(rat, 2.5, axis=0); hi[idx] = np.percentile(rat, 97.5, axis=0)
        res_["ci_lo"], res_["ci_hi"] = lo, hi
    return res_

def q(x): return {str(p): round(float(np.quantile(x, p)), 3) for p in (.05, .25, .5, .75, .95)} if len(x) else {}

summary = {"params": dict(THR_PAIR=THR_PAIR, THR_EXP=THR_EXP, SMIN=SMIN, SMAX=SMAX, B=B, SEED=SEED), "runs": {}, "hypotheses": {}}
private = {}
def verdict(r, i):
    h = r["ratio"][i] < .5 and r["ci_hi"][i] < .8 and r["strat_L2"][i] < .7 and (r["strat_period"][i] < .7)
    rc = r["ratio"][i] > 2 and r["ci_lo"][i] > 1.25 and r["strat_L2"][i] > 1.4 and r["strat_period"][i] > 1.4
    raw_h, raw_r = r["ratio"][i] < .5, r["ratio"][i] > 2
    return ("robust-hollow" if h else "structure-explained-hollow" if raw_h else "robust-rich" if rc else
            "structure-explained-rich" if raw_r else "neutral")

def summarize(name, level, r, r_sec=None, r_nocom=None):
    out = {"N_passages_universe": int(r["N"]), "triangles_3_strong_pairs": r["n_tri"], "eligible": r["n_elig"]}
    if r["n_elig"] == 0: return out, []
    e = np.flatnonzero(r["elig"]); rat = r["ratio"][e]
    out["ratio_quantiles"] = q(rat); out["n_raw_hollow(<0.5)"] = int((rat < .5).sum()); out["n_raw_rich(>2)"] = int((rat > 2).sum())
    out["share_outside_0.5_2"] = round(float(((rat < .5) | (rat > 2)).mean()), 3)
    vs = [verdict(r, i) for i in e]; out["verdicts"] = dict(collections.Counter(vs))
    out["spearman_logratio_logexp"] = round(float(pd.Series(np.log(rat)).corr(pd.Series(np.log(r["exp"][e])), method="spearman")), 3)
    out["ratio_median_by_exp_quartile"] = [round(float(np.median(rat[g])), 3) for g in np.array_split(np.argsort(r["exp"][e]), 4)] if len(e) >= 8 else None
    out["median_strat_L2"] = round(float(np.median(r["strat_L2"][e])), 3); out["median_strat_period"] = round(float(np.median(r["strat_period"][e])), 3)
    rows = []
    sec = {tuple(t): i for i, t in enumerate(r_sec["tris"].tolist())} if r_sec is not None and r_sec["n_tri"] else {}
    nc = {tuple(t): i for i, t in enumerate(r_nocom["tris"].tolist())} if r_nocom is not None and r_nocom["n_tri"] else {}
    for i in e:
        t = r["tris"][i]; nm = [r["cats"][j] for j in t]; k = tuple(t.tolist())
        row = dict(tri=nm, obs=int(r["obs"][i]), exp=round(float(r["exp"][i]), 1), ratio=round(float(r["ratio"][i]), 3), ci=[round(float(r["ci_lo"][i]), 3), round(float(r["ci_hi"][i]), 3)],
                   strat_L2=round(float(r["strat_L2"][i]), 3), strat_period=round(float(r["strat_period"][i]), 3), verdict=verdict(r, i))
        row["section_level_ratio"] = round(float(r_sec["ratio"][sec[k]]), 3) if k in sec and r_sec["elig"][sec[k]] else None
        if r_nocom is not None: row["no_commentary_anchor_ratio"] = round(float(r_nocom["ratio"][nc[k]]), 3) if k in nc and r_nocom["elig"][nc[k]] else None
        rows.append(row)
    if r_sec is not None and r_sec["n_elig"]:
        both = [(r["ratio"][i], r_sec["ratio"][sec[tuple(r["tris"][i].tolist())]]) for i in e if tuple(r["tris"][i].tolist()) in sec and r_sec["elig"][sec[tuple(r["tris"][i].tolist())]]]
        if len(both) >= 3: out["spearman_segment_vs_section"] = round(float(pd.DataFrame(both).corr(method="spearman").iloc[0, 1]), 3); out["n_both_eligible"] = len(both)
    return out, rows

runs = {}
for name in GRAPHS:
    for level in ("L1", "L2"):
        seg = analyse(name, level)
        sec = analyse(name, level, grain="section", do_boot=False, do_strat=False)
        noc = analyse(name, level, units_filter=lambda b: dep(b) not in ("commentary", "targum"), do_boot=False, do_strat=False) if name == "A-CIT" else None
        s, rows = summarize(name, level, seg, sec, noc)
        summary["runs"][f"{name}/{level}"] = s; private[f"{name}/{level}"] = rows; runs[(name, level)] = (seg, rows)
        log(name, level, json.dumps(s)[:400])
    seg = analyse(name, "book", do_boot=True)
    s, rows = summarize(name, "book", seg); summary["runs"][f"{name}/book"] = s; private[f"{name}/book"] = rows
    log(name, "book", json.dumps(s)[:400])

# ---------- hypotheses, evaluated mechanically ----------
def rows_of(k): return private.get(k, [])
r = rows_of("A-COM/L2")
summary["hypotheses"]["H1"] = {"n_eligible": len(r), "median_ratio": round(float(np.median([x["ratio"] for x in r])), 3) if r else None,
                               "supported": bool(r) and float(np.median([x["ratio"] for x in r])) > 1.25, "testable": bool(r)}
r = [x for x in rows_of("A-CIT/L1") if "Second Temple" in x["tri"] and ("Halakhah" in x["tri"] or "Responsa" in x["tri"])]
summary["hypotheses"]["H2"] = {"n_eligible": len(r), "n_hollow": sum(x["ratio"] < .5 for x in r), "testable": bool(r), "supported": bool(r) and all(x["ratio"] < .5 for x in r)}
r = [x for x in rows_of("A-CIT/L1") if set(x["tri"]) == {"Kabbalah", "Chasidut", "Tanakh"}]
summary["hypotheses"]["H3"] = {"testable": bool(r), "ratio": r[0]["ratio"] if r else None, "ci": r[0]["ci"] if r else None, "supported": bool(r) and r[0]["ratio"] > 2.0}
r = rows_of("A-CIT/L1")
summary["hypotheses"]["H4"] = {"n_eligible": len(r), "share_outside": round(float(np.mean([(x["ratio"] < .5) or (x["ratio"] > 2) for x in r])), 3) if r else None, "testable": bool(r),
                               "supported": bool(r) and float(np.mean([(x["ratio"] < .5) or (x["ratio"] > 2) for x in r])) >= .2}
import os
os.makedirs(OUT, exist_ok=True); os.makedirs(PRIV, exist_ok=True)
json.dump(summary, open(f"{OUT}/sefaria_summary.json", "w"), indent=1, ensure_ascii=False)
json.dump(private, open(f"{PRIV}/sefaria_triangles_PRIVATE.json", "w"), ensure_ascii=False)
log("done"); print("SUMMARY_JSON:", json.dumps(summary, ensure_ascii=False)[:3000])
