"""Sefaria v1, as pre-registered in PREREG_sefaria_v1.md.
usage: sefaria_v1.py WORKDIR PRIVDIR OUTDIR
Reuses the v0 machinery (copied, unchanged logic): closed-form IPF, hub universe 3..40, cluster bootstrap B=200 seed 27.
Reads the 16 v0 robust-hollow triangles from PRIVDIR (names never written to OUTDIR)."""
import sys, json, itertools, collections, time
import numpy as np, pandas as pd, scipy.sparse as sp
W, PRIV, OUT = sys.argv[1:4]
T0 = time.time()
def log(*a): print(f"[{time.time()-T0:6.0f}s]", *a, flush=True)
THR_PAIR, THR_EXP, SMIN, SMAX, B, SEED = 100, 20.0, 3, 40, 200, 27
books = json.load(open(f"{W}/books.json")); titles = set(books); dates = json.load(open(f"{W}/dates.json"))
idx = json.load(open(f"{W}/index.json")); BT = {}
def walk(n):
    if "contents" in n:
        for c in n["contents"]: walk(c)
    elif "title" in n: BT[n["title"]] = set(n.get("base_text_titles") or [])
for n in idx: walk(n)
df0 = pd.read_pickle(f"{W}/links.pkl"); log("links", len(df0))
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
def dep(b): return (books[b].get("dep") or "").lower()
def bucket(b):
    d = (dates.get(b) or {}).get("compDate")
    if not d: return "unknown"
    m = sum(d[:2]) / len(d[:2]); return ("<200" if m < 200 else "200-600" if m < 600 else "600-1000" if m < 1000 else "1000-1500" if m < 1500 else "1500-1800" if m < 1800 else ">1800")

def ipf_x111(N, nA, nB, nC, nAB, nAC, nBC):
    N, nA, nB, nC, nAB, nAC, nBC = [np.asarray(v, float) for v in (N, nA, nB, nC, nAB, nAC, nBC)]
    lo = np.maximum.reduce([np.zeros_like(nAB), nAB + nAC - nA, nAB + nBC - nB, nAC + nBC - nC])
    hi = np.minimum.reduce([nAB, nAC, nBC, N - nA - nB - nC + nAB + nAC + nBC]); lo2, hi2 = lo.copy(), np.maximum(hi, lo)
    def g(x):
        c = lambda v: np.log(np.maximum(v, 1e-12))
        return (c(x) + c(nC - nAC - nBC + x) + c(nA - nAB - nAC + x) + c(nB - nAB - nBC + x)
                - c(nAC - x) - c(nBC - x) - c(nAB - x) - c(N - nA - nB - nC + nAB + nAC + nBC - x))
    for _ in range(80):
        mid = (lo2 + hi2) / 2; up = g(mid) > 0; hi2 = np.where(up, mid, hi2); lo2 = np.where(up, lo2, mid)
    return (lo2 + hi2) / 2
def exp_for(t, n, pair, N): return ipf_x111(N, n[t[:, 0]], n[t[:, 1]], n[t[:, 2]], pair[t[:, 0], t[:, 1]], pair[t[:, 0], t[:, 2]], pair[t[:, 1], t[:, 2]])

def edges(d, grain):
    def key(cit, t):
        out = []
        for c, x in zip(cit.values, t.values):
            loc = c[len(x):].strip() if c.startswith(x) else c
            s = loc.split("-")[0].strip()
            if grain == "section" and ":" in s: s = s.rsplit(":", 1)[0]
            out.append(x + "|" + s)
        return np.array(out, object)
    b1 = np.array([res(x) for x in d.t1.values], object); b2 = np.array([res(x) for x in d.t2.values], object)
    ok = np.array([x is not None and y is not None for x, y in zip(b1, b2)])
    return key(d.c1, d.t1)[ok], key(d.c2, d.t2)[ok], b1[ok], b2[ok], int((~ok).sum())

def build(d, level, grain, ufilter=None):
    k1, k2, b1, b2, drop = edges(d, grain)
    pid, puniq = pd.factorize(np.concatenate([k1, k2])); P1, P2 = pid[:len(k1)], pid[len(k1):]
    bl = sorted(set(b1) | set(b2)); bi = {b: i for i, b in enumerate(bl)}
    B1 = np.array([bi[x] for x in b1]); B2 = np.array([bi[x] for x in b2])
    ab = np.zeros(len(puniq), np.int32); ab[P1] = B1; ab[P2] = B2
    X = np.concatenate([P1, P2]); Y = np.concatenate([B2, B1])
    if level == "book": cats = bl; cid = np.arange(len(bl))
    else:
        fn = l1 if level == "L1" else l2; nm = [fn(b) for b in bl]; cats = sorted(set(nm)); ci = {c: i for i, c in enumerate(cats)}; cid = np.array([ci[x] for x in nm])
    K = len(cats); code = np.unique(X.astype(np.int64) * K + cid[Y]); px, pc = code // K, code % K
    size = np.bincount(px, minlength=len(puniq)); keep = (size[px] >= SMIN) & (size[px] <= SMAX); px, pc = px[keep], pc[keep]
    cnt = collections.Counter(); st = np.flatnonzero(np.r_[True, px[1:] != px[:-1]]); en = np.r_[st[1:], len(px)]
    for s, e in zip(st, en): cnt[(int(ab[px[s]]), tuple(pc[s:e].tolist()))] += 1
    units = [(bl[b], s, n) for (b, s), n in cnt.items() if (ufilter is None or ufilter(bl[b]))]
    log(level, grain, "universe", sum(n for *_, n in units), "units", len(units), "K", K, "dropped", drop)
    return cats, units

def margins(U, w): return np.asarray(U.T @ w).ravel(), (U.T.multiply(w) @ U).toarray(), float(w.sum())
def mats(units, K):
    r, c = [], []
    for i, (_, s, _) in enumerate(units):
        for x in s: r.append(i); c.append(x)
    return sp.csr_matrix((np.ones(len(r)), (r, c)), shape=(len(units), K))

def analyse(d, level, grain="segment", ufilter=None, focus=None, boot=True, strat=True):
    cats, units = build(d, level, grain, ufilter); K = len(cats); U = mats(units, K); cnt = np.array([u[2] for u in units], float)
    n, pair, N = margins(U, cnt); ci = {c: i for i, c in enumerate(cats)}
    if focus is not None:
        ok = [i for i, t in enumerate(focus) if all(x in ci for x in t)]
        tris = np.array(sorted(tuple(sorted(ci[x] for x in focus[i])) for i in ok)) if ok else np.zeros((0, 3), int)
        order = {tuple(sorted(ci[x] for x in focus[i])): i for i in ok}
    else:
        S = (pair >= THR_PAIR) & ~np.eye(K, dtype=bool); adj = [set(np.flatnonzero(S[i])) for i in range(K)]
        tris = np.array(sorted({tuple(sorted((a, b, c))) for a in range(K) for b in adj[a] if b > a for c in adj[a] & adj[b] if c > b}) or np.zeros((0, 3), int))
        order = None
    log("N", int(N), "triangles", len(tris))
    out = dict(cats=cats, N=N, tris=tris, order=order)
    if not len(tris): out.update(obs=np.zeros(0), exp=np.zeros(0), ratio=np.zeros(0), elig=np.zeros(0, bool)); return out
    ti = {tuple(t): i for i, t in enumerate(tris.tolist())}; nodes = set(tris.ravel().tolist()); r_, c_ = [], []
    for i, (_, s, _) in enumerate(units):
        it = sorted(x for x in s if x in nodes)
        if len(it) >= 3:
            for t in itertools.combinations(it, 3):
                j = ti.get(t)
                if j is not None: r_.append(i); c_.append(j)
    R = sp.csr_matrix((np.ones(len(r_)), (r_, c_)), shape=(len(units), len(tris)))
    obs = np.asarray(R.T @ cnt).ravel(); exp = exp_for(tris, n, pair, N)
    pa = pair[tris[:, 0], tris[:, 1]], pair[tris[:, 0], tris[:, 2]], pair[tris[:, 1], tris[:, 2]]
    elig = (exp >= THR_EXP) & (pa[0] >= THR_PAIR) & (pa[1] >= THR_PAIR) & (pa[2] >= THR_PAIR)
    out.update(obs=obs, exp=exp, ratio=(obs + .5) / (exp + .5), elig=elig); ub = [u[0] for u in units]
    if strat:
        for lab, fn in (("L2", l2), ("period", bucket)):
            sl = np.array([fn(b) for b in ub]); e2 = np.zeros(len(tris))
            for s in set(sl):
                m = sl == s; ns, ps, Ns = margins(U[m], cnt[m]); e2 += exp_for(tris, ns, ps, Ns)
            out["strat_" + lab] = (obs + .5) / (e2 + .5)
    if boot and elig.any():
        rng = np.random.default_rng(SEED); ubk = sorted(set(ub)); bix = {b: i for i, b in enumerate(ubk)}; ubi = np.array([bix[b] for b in ub])
        ix = np.flatnonzero(elig); tr = tris[ix]; rat = []
        for _ in range(B):
            mult = np.bincount(rng.integers(0, len(ubk), len(ubk)), minlength=len(ubk)); w = cnt * mult[ubi]
            nb, pb, Nb = margins(U, w); o = np.asarray(R[:, ix].T @ w).ravel(); rat.append((o + .5) / (exp_for(tr, nb, pb, Nb) + .5))
        rat = np.array(rat); lo = np.full(len(tris), np.nan); hi = lo.copy()
        lo[ix] = np.percentile(rat, 2.5, axis=0); hi[ix] = np.percentile(rat, 97.5, axis=0); out["ci_lo"], out["ci_hi"] = lo, hi
    return out

def verdict(r, i):
    if not r["elig"][i]: return "not testable"
    rt = r["ratio"][i]; hi = r["ci_hi"][i]; s2 = r["strat_L2"][i]; sp_ = r["strat_period"][i]
    if rt < .5 and hi < .8 and s2 < .7 and sp_ < .7: return "robust-hollow"
    if rt > 2 and r["ci_lo"][i] > 1.25 and s2 > 1.4 and sp_ > 1.4: return "robust-rich"
    return "raw-hollow-only" if rt < .5 else "raw-rich-only" if rt > 2 else "neutral"
def q(x): return {str(p): round(float(np.quantile(x, p)), 3) for p in (.05, .25, .5, .75, .95)} if len(x) else {}
def agg(r):
    e = np.flatnonzero(r["elig"]); o = {"N": int(r["N"]), "triangles": len(r["tris"]), "eligible": int(len(e))}
    if len(e):
        rat = r["ratio"][e]; o.update(ratio_quantiles=q(rat), raw_hollow=int((rat < .5).sum()), raw_rich=int((rat > 2).sum()), verdicts=dict(collections.Counter(verdict(r, i) for i in e)))
    return o

# ---------- 1. classification ----------
bl_ = df0[df0.type == ""]
def classify(x, y):
    if x is None or y is None: return "U-DROP"
    if x == y: return "U-SELF"
    if y in BT[x] or x in BT[y]: return "U-BASE"
    if dep(x) in ("commentary", "targum") or dep(y) in ("commentary", "targum"): return "U-SIB" if BT[x] & BT[y] else "U-DEPX"
    return "U-PRIM"
cls = np.array([classify(res(a), res(b)) for a, b in zip(bl_.t1.values, bl_.t2.values)])
summ = {"untyped_total": len(bl_), "class_counts": dict(collections.Counter(cls))}
l1pairs = {}
for c in sorted(set(cls) - {"U-DROP"}):
    sub = bl_[cls == c]; cc = collections.Counter((l1(res(a)), l1(res(b))) for a, b in zip(sub.t1.values, sub.t2.values))
    l1pairs[c] = [[a, b, n] for (a, b), n in cc.most_common(5)]
summ["top5_L1_pairs_per_class"] = l1pairs; log("classes", summ["class_counts"])
COM = {"commentary", "super_commentary", "super commentary", "targum"}
acom = df0[df0.type.isin(COM)]
t1 = pd.concat([acom, bl_[cls == "U-BASE"]]); t3 = pd.concat([acom, bl_[cls != "U-DROP"]]); prim = bl_[cls == "U-PRIM"]

# ---------- 2. the 16 ----------
priv = json.load(open(f"{PRIV}/sefaria_triangles_PRIVATE.json"))
sixteen = [tuple(r["tri"]) for r in priv["A-COM/book"] if r["verdict"] == "robust-hollow"]; assert len(sixteen) == 16
def per16(r, name):
    res_ = {"holds": 0, "weakens": 0, "vanishes": 0, "not testable": 0, "raw_ratio_below_0.5": 0}; ratios = []
    for j in range(len(sixteen)):
        if r["order"] is None: continue
    inv = {v: tuple(r["tris"][i]) for i, (k, v) in enumerate([(k, v) for k, v in r["order"].items()])} if r["order"] else {}
    pos = {tuple(t): i for i, t in enumerate(r["tris"].tolist())}
    for k, j in r["order"].items() if r["order"] else []:
        pass
    for j, t in enumerate(sixteen):
        key = next((k for k, v in (r["order"] or {}).items() if v == j), None)
        if key is None: res_["not testable"] += 1; continue
        i = pos[key]
        if not r["elig"][i]: res_["not testable"] += 1; continue
        v = verdict(r, i); rt = float(r["ratio"][i]); ratios.append(rt); res_["raw_ratio_below_0.5"] += rt < .5
        res_["holds" if v == "robust-hollow" else "vanishes" if rt >= .8 else "weakens"] += 1
    res_["ratio_quantiles_of_testable"] = q(ratios); res_["n_testable"] = len(ratios); return res_

out = {"classification": summ, "params": dict(THR_PAIR=THR_PAIR, THR_EXP=THR_EXP, SMIN=SMIN, SMAX=SMAX, B=B, SEED=SEED)}
privout = {}
r1 = analyse(t1, "book")                                    # T1 full
out["T1_full"] = agg(r1)
pos1 = {tuple(t): i for i, t in enumerate(r1["tris"].tolist())}
ci1 = {c: i for i, c in enumerate(r1["cats"])}
r1f = analyse(t1, "book", focus=sixteen)                    # T1 on the 16 (identical numbers expected from full; focus used for uniform code path)
out["T1_sixteen"] = per16(r1f, "T1")
r3 = analyse(t3, "book", focus=sixteen); out["T3_sixteen"] = per16(r3, "T3")
r0 = analyse(acom, "book", focus=sixteen); out["V0_sixteen_recheck"] = per16(r0, "V0")
r6 = analyse(acom, "book", ufilter=lambda b: l2(b) == "Tanakh/Torah", focus=sixteen, strat=False, boot=True)
def per16_raw(r):
    pos = {tuple(t): i for i, t in enumerate(r["tris"].tolist())}; o = {"testable": 0, "ratio_below_0.5": 0, "ratios": []}
    for j in range(len(sixteen)):
        key = next((k for k, v in (r["order"] or {}).items() if v == j), None)
        if key is None or not r["elig"][pos[key]]: continue
        i = pos[key]; o["testable"] += 1; o["ratio_below_0.5"] += r["ratio"][i] < .5; o["ratios"].append(round(float(r["ratio"][i]), 3))
    o["ratio_quantiles"] = q(o.pop("ratios")); return o
out["R6_torah_only_universe_sixteen"] = per16_raw(r6)
privout["T1_sixteen_rows"] = [{"tri": list(sixteen[v]), "ratio": float(r1f["ratio"][pos_i]), "ci": [float(r1f["ci_lo"][pos_i]), float(r1f["ci_hi"][pos_i])], "strat_L2": float(r1f["strat_L2"][pos_i]), "verdict": verdict(r1f, pos_i)}
                              for k, v in r1f["order"].items() for pos_i in [next(i for i, t in enumerate(r1f["tris"].tolist()) if tuple(t) == k)]]
# R7 coverage
k1, k2, b1, b2, _ = edges(acom, "segment")
a_side = np.array([l2(x) == "Tanakh/Torah" for x in b1]); b_side = np.array([l2(x) == "Tanakh/Torah" for x in b2])
cov = collections.defaultdict(set)   # book -> set of Torah verse passages it comments on (a Torah passage linked to that book)
for p, bk, m in ((k1, b2, a_side), (k2, b1, b_side)):
    for pp, bb in zip(p[m], bk[m]): cov[bb].add(pp)
verses = set().union(*[cov[b] for b in set(b1[a_side]) | set(b2[b_side]) if False]) if False else set(p for s in cov.values() for p in s)
Nv = len(verses); log("Torah passages with any A-COM link", Nv)
r7 = []
for t in sixteen:
    s = [cov.get(x, set()) for x in t]; tri_obs = len(s[0] & s[1] & s[2]); pr = np.prod([len(x) / Nv for x in s]); r7.append((tri_obs, Nv * pr, [len(x) for x in s], [len(s[i] & s[j]) for i, j in ((0, 1), (0, 2), (1, 2))]))
out["R7_coverage_sixteen"] = {"torah_passages_with_commentary": Nv, "triple_obs_over_independent_exp_quantiles": q([a / b if b > 0 else np.nan for a, b, *_ in r7 if b > 0]),
                              "n_with_obs_below_half_of_independent_exp": int(sum(a < .5 * b for a, b, *_ in r7)), "n_zero_triple_overlap": int(sum(a == 0 for a, *_ in r7))}
privout["R7_rows"] = [{"tri": list(t), "obs": a, "indep_exp": b, "coverage": c, "pair_overlap": d_} for t, (a, b, c, d_) in zip(sixteen, r7)]
# hypotheses
h5 = out["T1_sixteen"]["raw_ratio_below_0.5"]; h6 = out["R6_torah_only_universe_sixteen"]["ratio_below_0.5"]; h7 = out["R7_coverage_sixteen"]["n_with_obs_below_half_of_independent_exp"]
out["hypotheses"] = {"H5": {"count": int(h5), "n_testable": out["T1_sixteen"]["n_testable"], "supported": bool(h5 >= 12 and out["T1_sixteen"]["n_testable"] >= 12)},
                     "H6": {"count": int(h6), "n_testable": out["R6_torah_only_universe_sixteen"]["testable"], "supported": bool(h6 >= 12 and out["R6_torah_only_universe_sixteen"]["testable"] >= 12)},
                     "H7": {"count": int(h7), "supported": bool(h7 >= 12)}}
# ---------- 4. exploratory U-PRIM ----------
for lv in ("L1", "L2"):
    rr = analyse(prim, lv); out[f"UPRIM_{lv}"] = agg(rr)
    e = np.flatnonzero(rr["elig"]); privout[f"UPRIM_{lv}"] = [{"tri": [rr["cats"][j] for j in rr["tris"][i]], "obs": float(rr["obs"][i]), "exp": float(rr["exp"][i]), "ratio": float(rr["ratio"][i]), "verdict": verdict(rr, i)} for i in e]
json.dump(out, open(f"{OUT}/sefaria_v1_summary.json", "w"), indent=1, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))
json.dump(privout, open(f"{PRIV}/sefaria_v1_PRIVATE.json", "w"), ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))
log("done"); print(json.dumps(out, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))[:6000])
