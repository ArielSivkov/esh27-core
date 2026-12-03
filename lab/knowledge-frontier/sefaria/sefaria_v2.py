"""Sefaria v2, as pre-registered in PREREG_sefaria_v2.md. usage: sefaria_v2.py WORKDIR PRIVDIR OUTDIR
Reuses the v1 header (data loading, closed-form IPF, build) by exec-ing the part of sefaria_v1.py above the classification step."""
import sys, json, itertools, collections, time
W, PRIV, OUT = sys.argv[1:4]
src = open(__file__.replace("sefaria_v2.py", "sefaria_v1.py")).read().split("# ---------- 1. classification")[0]
sys.argv = ["x", W, PRIV, OUT]; exec(src)       # defines df0, books, BT, res, l1, l2, dep, bucket, ipf_x111, exp_for, edges, build, margins, mats, q, THR_*, B, SEED
import numpy as np, pandas as pd, scipy.sparse as sp

# ---- U-PRIM graph (rule of PREREG_sefaria_v1 section 1) ----
bl_ = df0[df0.type == ""]
def classify(x, y):
    if x is None or y is None: return "U-DROP"
    if x == y: return "U-SELF"
    if y in BT[x] or x in BT[y]: return "U-BASE"
    if dep(x) in ("commentary", "targum") or dep(y) in ("commentary", "targum"): return "U-SIB" if BT[x] & BT[y] else "U-DEPX"
    return "U-PRIM"
cls = np.array([classify(res(a), res(b)) for a, b in zip(bl_.t1.values, bl_.t2.values)])
prim = bl_[cls == "U-PRIM"]; log("U-PRIM links", len(prim))

# ---- the 28 ----
priv1 = json.load(open(f"{PRIV}/sefaria_v1_PRIVATE.json"))
rich = [tuple(r["tri"]) for r in priv1["UPRIM_L2"] if r["verdict"] == "robust-rich"]
assert len(rich) == 28, len(rich)

cats, units = build(prim, "L2", "segment"); K = len(cats); U = mats(units, K); cnt = np.array([u[2] for u in units], float)
ci = {c: i for i, c in enumerate(cats)}
tris = np.array([tuple(sorted(ci[x] for x in t)) for t in rich]); T = len(tris)
node = set(tris.ravel().tolist()); ti = {tuple(t): i for i, t in enumerate(tris.tolist())}; r_, c_ = [], []
for i, (_, s, _) in enumerate(units):
    it = sorted(x for x in s if x in node)
    if len(it) >= 3:
        for t in itertools.combinations(it, 3):
            j = ti.get(t)
            if j is not None: r_.append(i); c_.append(j)
R = sp.csr_matrix((np.ones(len(r_)), (r_, c_)), shape=(len(units), T))
ub = np.array([u[0] for u in units]); ul1 = np.array([l1(b) for b in ub])

def evaluate(w):
    n, pair, N = margins(U, w); obs = np.asarray(R.T @ w).ravel(); exp = exp_for(tris, n, pair, N)
    pa = np.stack([pair[tris[:, 0], tris[:, 1]], pair[tris[:, 0], tris[:, 2]], pair[tris[:, 1], tris[:, 2]]])
    elig = (exp >= THR_EXP) & (pa >= THR_PAIR).all(0)
    indep = N * (n[tris[:, 0]] / N) * (n[tris[:, 1]] / N) * (n[tris[:, 2]] / N) if N > 0 else np.zeros(T)
    return obs, exp, (obs + .5) / (exp + .5), elig, indep
obs0, exp0, rat0, el0, ind0 = evaluate(cnt)
out = {"params": dict(THR_PAIR=THR_PAIR, THR_EXP=THR_EXP, B=B, SEED=SEED), "N_hub_passages": int(cnt.sum())}

# C0 + C4: v1 verdict rule (bootstrap + stratified)
sl2 = np.array([l2(b) for b in ub]); spd = np.array([bucket(b) for b in ub])
def strat(sl):
    e = np.zeros(T)
    for s in set(sl):
        m = sl == s; ns, ps, Ns = margins(U[m], cnt[m]); e += exp_for(tris, ns, ps, Ns)
    return (obs0 + .5) / (e + .5)
s2, sp_ = strat(sl2), strat(spd)
rng = np.random.default_rng(SEED); ubk = sorted(set(ub)); bix = {b: i for i, b in enumerate(ubk)}; ubi = np.array([bix[b] for b in ub]); rat = []
for _ in range(B):
    mult = np.bincount(rng.integers(0, len(ubk), len(ubk)), minlength=len(ubk)); w = cnt * mult[ubi]
    nb, pb, Nb = margins(U, w); o = np.asarray(R.T @ w).ravel(); rat.append((o + .5) / (exp_for(tris, nb, pb, Nb) + .5))
rat = np.array(rat); ci_lo = np.percentile(rat, 2.5, axis=0)
robust0 = el0 & (rat0 > 2) & (ci_lo > 1.25) & (s2 > 1.4) & (sp_ > 1.4)
out["C0_reproduce"] = {"eligible": int(el0.sum()), "robust_rich": int(robust0.sum()), "ratio_quantiles": q(rat0)}
log("C0", out["C0_reproduce"])

# C1: dominant anchor L1
l1s = sorted(set(ul1)); dom, c1r, c1e = [], np.full(T, np.nan), np.zeros(T, bool)
contrib = {X: np.asarray(R.T @ (cnt * (ul1 == X))).ravel() for X in l1s}
for t in range(T):
    X = max(l1s, key=lambda x: contrib[x][t]); dom.append(X)
for X in l1s:
    o, e, r, el, _ = evaluate(cnt * (ul1 == X))
    for t in range(T):
        if dom[t] == X: c1r[t] = r[t]; c1e[t] = el[t]
c1_surv = c1e & (c1r > 1.5)
out["C1_dominant_anchor_class"] = {"testable": int(c1e.sum()), "survive_ratio_gt_1.5": int(c1_surv.sum()), "ratio_quantiles_testable": q(c1r[c1e]),
                                  "dominant_L1_counts": dict(collections.Counter(dom))}
# C2: leave-one-book-out (top 3 anchor books per triangle)
bookidx = collections.defaultdict(list)
for i, b in enumerate(ub): bookidx[b].append(i)
c2min = np.full(T, np.nan); c2e = np.ones(T, bool); topbooks = []
bc = {b: np.asarray(R[ix].T @ cnt[ix]).ravel() for b, ix in bookidx.items()}
cache = {}
for t in range(T):
    tb = sorted(bc, key=lambda b: -bc[b][t])[:3]; topbooks.append(tb); rs = []
    for b in tb:
        if b not in cache:
            w = cnt.copy(); w[bookidx[b]] = 0; cache[b] = evaluate(w)
        o, e, r, el, _ = cache[b]; rs.append(r[t]); c2e[t] &= bool(el[t])
    c2min[t] = min(rs)
c2_surv = c2e & (c2min > 1.5)
out["C2_leave_one_book_out"] = {"testable": int(c2e.sum()), "survive_min_ratio_gt_1.5": int(c2_surv.sum()), "min_ratio_quantiles": q(c2min[c2e])}
# C3: independent coverage
c3 = obs0 / np.maximum(ind0, 1e-9)
out["C3_independent_coverage"] = {"obs_over_indep_quantiles": q(c3), "n_gt_2": int((c3 > 2).sum())}
robust_after = robust0 & (c1_surv | ~c1e) & c2_surv
out["robust_rich_after_controls"] = int(robust_after.sum())
out["hypotheses"] = {"H8": {"count": int(c2_surv.sum()), "supported": bool(c2_surv.sum() >= 20)},
                     "H9": {"count": int(c1_surv.sum()), "testable_n": int(c1e.sum()), "supported": bool(c1e.sum() >= 20 and c1_surv.sum() >= 20), "not_testable": bool(c1e.sum() < 20)},
                     "H10": {"count": int((c3 > 2).sum()), "supported": bool((c3 > 2).sum() >= 20)}}
log(json.dumps(out["hypotheses"]))

# ---- bridge analysis: strongest 5 ----
top5 = list(np.argsort(-rat0)[:5])
k1, k2, b1, b2, _ = edges(prim, "segment")
X = np.concatenate([k1, k2]); Yb = np.concatenate([b2, b1]); Ab = np.concatenate([b1, b2])
dfp = pd.DataFrame({"p": X, "nb": Yb, "ab": Ab}); dfp["c"] = [l2(b) for b in dfp.nb]
nc = dfp.drop_duplicates(["p", "c"]).groupby("p").size(); hub = set(nc[(nc >= SMIN) & (nc <= SMAX)].index); dfh = dfp[dfp.p.isin(hub)]
setmap = dfh.groupby("p")["c"].agg(lambda s: frozenset(s))
def midpoint(b):
    d = (dates.get(b) or {}).get("compDate"); return None if not d else sum(d[:2]) / len(d[:2])
bridge_priv, pooled = [], {"anchor": collections.Counter(), "linked": collections.Counter()}; conc = []
for t in top5:
    names = [cats[j] for j in tris[t]]; bp = {p for p, s in setmap.items() if all(n in s for n in names)}
    sub = dfh[dfh.p.isin(bp)]
    anc = sub.drop_duplicates("p").ab.value_counts()
    rec = {"tri": names, "n_bridge_passages": len(bp), "anchor_books": int(len(anc)), "top1_share": round(float(anc.iloc[0] / anc.sum()), 3), "top3_share": round(float(anc.iloc[:3].sum() / anc.sum()), 3),
           "anchor_top5": [(b, int(n)) for b, n in anc.iloc[:5].items()], "anchor_period": dict(collections.Counter(bucket(b) for b in sub.drop_duplicates("p").ab)),
           "linked": {}}
    for n in names:
        lk = sub[sub.c == n].nb.value_counts(); rec["linked"][n] = {"top3": [(b, int(c)) for b, c in lk.iloc[:3].items()], "top3_share": round(float(lk.iloc[:3].sum() / lk.sum()), 3),
                                                                  "period": dict(collections.Counter(bucket(b) for b in sub[sub.c == n].nb))}
        for b in sub[sub.c == n].nb: pooled["linked"][bucket(b)] += 1
    for b in sub.drop_duplicates("p").ab: pooled["anchor"][bucket(b)] += 1
    mids_a = [midpoint(b) for b in sub.drop_duplicates("p").ab if midpoint(b) is not None]; mids_l = [midpoint(b) for b in sub.nb if midpoint(b) is not None]
    rec["median_midpoint_anchor"] = round(float(np.median(mids_a)), 0) if mids_a else None; rec["median_midpoint_linked"] = round(float(np.median(mids_l)), 0) if mids_l else None
    conc.append((rec["top1_share"], rec["top3_share"], rec["anchor_books"], len(bp), rec["median_midpoint_anchor"], rec["median_midpoint_linked"]))
    bridge_priv.append(rec)
def share(c): tot = sum(c.values()); return {k: round(v / tot, 3) for k, v in sorted(c.items())} if tot else {}
cm = np.array([[x if x is not None else np.nan for x in r] for r in conc], float)
out["bridge_top5_pooled"] = {"n_bridge_passages_each": [int(x) for x in cm[:, 3]], "anchor_books_each": [int(x) for x in cm[:, 2]], "top1_share_median": round(float(np.nanmedian(cm[:, 0])), 3), "top3_share_median": round(float(np.nanmedian(cm[:, 1])), 3),
                             "anchor_period_share": share(pooled["anchor"]), "linked_period_share": share(pooled["linked"]),
                             "median_midpoint_anchor_each": [None if np.isnan(x) else float(x) for x in cm[:, 4]], "median_midpoint_linked_each": [None if np.isnan(x) else float(x) for x in cm[:, 5]]}
json.dump(out, open(f"{OUT}/sefaria_v2_summary.json", "w"), indent=1, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))
priv = {"rows": [{"tri": list(rich[t]), "ratio": float(rat0[t]), "ci_lo": float(ci_lo[t]), "strat_L2": float(s2[t]), "strat_period": float(sp_[t]), "robust_C0": bool(robust0[t]),
                  "dominant_anchor_L1": dom[t], "C1_ratio": None if np.isnan(c1r[t]) else float(c1r[t]), "C1_testable": bool(c1e[t]), "C2_min_ratio": float(c2min[t]), "C2_testable": bool(c2e[t]),
                  "C3_obs_over_indep": float(c3[t]), "top3_anchor_books": topbooks[t], "after_controls": bool(robust_after[t])} for t in range(T)], "bridge_top5": bridge_priv}
json.dump(priv, open(f"{PRIV}/sefaria_v2_PRIVATE.json", "w"), ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))
log("done"); print(json.dumps(out, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))[:5000])
