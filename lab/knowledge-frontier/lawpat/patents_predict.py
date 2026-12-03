"""lawpat v0 — patents. Follows PREREG_lawpat_v0.md. Only aggregates are printed/saved; no pair lists.
Env: SMOKE=1 (tiny slice, local debug), MIN_SAMPLE (default 150), NBOOT (default 999)."""
import os, sys, json, time, gc, subprocess
SMOKE = os.environ.get("SMOKE") == "1"
MIN_SAMPLE = int(os.environ.get("MIN_SAMPLE", "150")); NBOOT = int(os.environ.get("NBOOT", "999"))
for m in ("pyarrow", "huggingface_hub", "scikit-learn", "scipy", "pandas"):
    try: __import__({"scikit-learn": "sklearn"}.get(m, m))
    except ImportError: subprocess.run([sys.executable, "-m", "pip", "-q", "install", m])
import numpy as np, pandas as pd, pyarrow.parquet as pq
from scipy.stats import rankdata
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize
from huggingface_hub import HfFileSystem, hf_hub_download

REPO = "zalizedata/us-patents-citation-company-dataset"
PAT = [f"data/patents/patents-0000{i}-of-00006.parquet" for i in range(6)]
CIT = [f"data/citations/citations-0000{i}-of-00002.parquet" for i in range(2)]
T0 = time.time()
def log(*a): print(f"[{time.time()-T0:7.0f}s]", *a, flush=True)
fs = HfFileSystem() if SMOKE else None
def open_pf(path):
    if SMOKE: return pq.ParquetFile(fs.open(f"datasets/{REPO}/{path}", "rb")), None
    p = hf_hub_download(REPO, path, repo_type="dataset"); return pq.ParquetFile(p), p
def rgs(pf, cap):  # row-group iterator, capped in smoke mode
    n = pf.metadata.num_row_groups
    return range(min(n, cap) if SMOKE else n)

def h64(x, seed):  # deterministic hash of int ids -> uint64
    z = (x.astype(np.uint64) + np.uint64(seed) * np.uint64(0x9E3779B97F4A7C15)) & np.uint64(0xFFFFFFFFFFFFFFFF)
    z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
    z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    return z ^ (z >> np.uint64(31))

# ---------- pass 1: patents table -> labels, years, text sample (<=2018) ----------
ids_l, sub_l, yr_l, keep = [], [], [], None
keep = pd.DataFrame(columns=["sub", "h", "pid", "abs"])
for f in PAT:
    pf, local = open_pf(f)
    for g in rgs(pf, 3):
        t = pf.read_row_group(g, columns=["patent_id", "patent_type", "cpc_primary_subclass", "grant_year", "abstract"]).to_pandas()
        t = t[t.patent_type == "utility"]
        pid = pd.to_numeric(t.patent_id, errors="coerce"); ok = pid.notna() & t.cpc_primary_subclass.notna() & (t.cpc_primary_subclass.str.len() == 4)
        t, pid = t[ok], pid[ok].astype(np.int64)
        ids_l.append(pid.values); sub_l.append(t.cpc_primary_subclass.values); yr_l.append(t.grant_year.values.astype(np.int16))
        e = (t.grant_year <= 2018) & t.abstract.notna() & (t.abstract.str.len() >= 50)
        c = pd.DataFrame({"sub": t.cpc_primary_subclass[e].values, "h": h64(pid[e].values, 29), "pid": pid[e].values, "abs": t.abstract[e].values})
        keep = pd.concat([keep, c]).sort_values(["sub", "h"]).groupby("sub", sort=False).head(150)
    if local: os.remove(local)
    log("patents file", f, "rows kept so far", sum(len(x) for x in ids_l))
ids = np.concatenate(ids_l); subs = np.concatenate(sub_l); yrs = np.concatenate(yr_l); del ids_l, sub_l, yr_l
o = np.argsort(ids); ids, subs, yrs = ids[o], subs[o], yrs[o]
u = np.concatenate([[True], ids[1:] != ids[:-1]]); ids, subs, yrs = ids[u], subs[u], yrs[u]
N = len(ids); sub_names, lab = np.unique(subs, return_inverse=True); lab = lab.astype(np.int32); K = len(sub_names)
log("utility patents", N, "subclasses", K)
cnt_sample = keep.groupby("sub").size()
retained = np.array([cnt_sample.get(s, 0) >= MIN_SAMPLE for s in sub_names])
keep = keep[keep["sub"].isin(sub_names[retained])]
log("subclasses with full text sample", int(retained.sum()), "dropped", int((~retained).sum()))

# ---------- text map ----------
vec = TfidfVectorizer(sublinear_tf=True, stop_words="english", min_df=5, max_features=50000, dtype=np.float32)
X = normalize(vec.fit_transform(keep["abs"].values)); s_lab = np.searchsorted(sub_names, keep["sub"].values).astype(np.int32)
def text_sim(sample_labels, groups, ngroups):
    """cosine of group centroids; groups maps sample label -> group id"""
    g = groups[sample_labels]
    M = sparse.csr_matrix((np.ones(len(g), np.float32), (g, np.arange(len(g)))), shape=(ngroups, len(g)))
    C = normalize(M @ X); S = (C @ C.T).toarray(); return S
log("tfidf", X.shape)

# ---------- pass 2: citations -> edges (utility->utility) ----------
cit_l, ced_l, n_out = [], [], np.zeros(N, np.int32)
for f in CIT:
    pf, local = open_pf(f)
    for g in rgs(pf, 30):
        t = pf.read_row_group(g, columns=["citing_patent_id", "cited_patent_id"]).to_pandas()
        a = pd.to_numeric(t.citing_patent_id, errors="coerce").values; b = pd.to_numeric(t.cited_patent_id, errors="coerce").values
        ok = ~(np.isnan(a) | np.isnan(b)); a = a[ok].astype(np.int64); b = b[ok].astype(np.int64)
        ia = np.searchsorted(ids, a); ia[ia == N] = 0; ib = np.searchsorted(ids, b); ib[ib == N] = 0
        va = ids[ia] == a; vb = ids[ib] == b
        n_out += np.bincount(ia[va], minlength=N).astype(np.int32)  # all edges of known citing patents
        m = va & vb; cit_l.append(ia[m].astype(np.int32)); ced_l.append(ib[m].astype(np.int32))
    if local: os.remove(local)
    log("citations file", f)
cit = np.concatenate(cit_l); ced = np.concatenate(ced_l); del cit_l, ced_l; gc.collect()
E = len(cit); log("edges utility->utility", E)
cy = yrs[cit]
period = np.full(E, -1, np.int8); period[cy <= 2012] = 0; period[(cy >= 2013) & (cy <= 2018)] = 1; period[(cy >= 2019) & (cy <= 2025)] = 2
half = np.random.default_rng(31).random(E) < 0.5

# ---------- core ----------
def pair_counts(L, mask, nL):
    ok = mask & (L[cit] >= 0) & (L[ced] >= 0)
    C = np.bincount(L[cit[ok]].astype(np.int64) * nL + L[ced[ok]], minlength=nL * nL).reshape(nL, nL).astype(np.float64)
    np.fill_diagonal(C, 0); M = C + C.T; return M
def lift(M):
    r = M.sum(1); T = M.sum(); e = np.outer(r, r) / T; return np.log((M + .5) / (e + .5)), e
def z(x): r = rankdata(x); return (r - r.mean()) / r.std()
def ols(Y, Xs, w=None):
    A = np.column_stack([np.ones(len(Y))] + Xs)
    if w is None: return np.linalg.lstsq(A, Y, rcond=None)[0]
    sw = np.sqrt(w); return np.linalg.lstsq(A * sw[:, None], Y * sw, rcond=None)[0]
def analyse(yB, Xlist, tx, iu, ju, nR, rng_seed=7, nboot=NBOOT, nperm=100):
    """yB,Xlist,tx: pair arrays (already restricted). returns coef (text index = last), CI, p, random-map pct99"""
    Y = z(yB); Xs = [z(x) for x in Xlist] + [z(tx)]
    b = ols(Y, Xs)[1:]; rng = np.random.default_rng(rng_seed); bs = []
    for _ in range(nboot):
        m = rng.multinomial(nR, np.ones(nR) / nR).astype(np.float64); w = m[iu] * m[ju]
        if w.sum() == 0: continue
        bs.append(ols(Y, Xs, w)[-1])
    bs = np.array(bs); out = {"coefs": [round(float(x), 4) for x in b], "text_coef": round(float(b[-1]), 4),
        "ci95": [round(float(np.percentile(bs, 2.5)), 4), round(float(np.percentile(bs, 97.5)), 4)],
        "p": round(float((np.sum(bs <= 0) + 1) / (len(bs) + 1)), 4), "pairs": int(len(Y))}
    return out
def build(L, nL, ret, S, mask_fn=None, extra_mask=None, thr=5.0, half_mode=None):
    """returns pair dict of lifts per period and the analysis result"""
    base = np.ones(E, bool) if extra_mask is None else extra_mask
    M0 = pair_counts(L, base & (period == 0), nL); M1 = pair_counts(L, base & (period == 1), nL)
    M2 = pair_counts(L, base & (period == 2), nL)
    l0, e0 = lift(M0); l1, e1 = lift(M1); l2, e2 = lift(M2)
    ri = np.where(ret)[0]; iu, ju = np.triu_indices(len(ri), 1); a, b = ri[iu], ri[ju]
    sel = e1[a, b] >= (0 if SMOKE else thr); a, b, iu2, ju2 = a[sel], b[sel], iu[sel], ju[sel]
    info = {"n_retained": int(ret.sum()), "pairs": int(sel.sum()), "edges_P0_P1_B": [int(M0.sum() / 2), int(M1.sum() / 2), int(M2.sum() / 2)]}
    if half_mode:
        MX = pair_counts(L, base & (period == 1) & half, nL); MY = pair_counts(L, base & (period == 1) & ~half, nL)
        lX, _ = lift(MX); lY, _ = lift(MY)
        res = analyse(l2[a, b], [lX[a, b], lY[a, b]], S[a, b], iu2, ju2, len(ri)); return res | info
    res = analyse(l2[a, b], [l1[a, b], l0[a, b]], S[a, b], iu2, ju2, len(ri)); res |= info
    # H2: random text map = same sim matrix with permuted category labels
    rng = np.random.default_rng(99); real = res["text_coef"]; Y = z(l2[a, b]); Xs = [z(l1[a, b]), z(l0[a, b])]; rc = []
    Sr = S[np.ix_(ri, ri)]
    for _ in range(100):
        pm = rng.permutation(len(ri)); tv = Sr[pm[iu2], pm[ju2]]; rc.append(ols(Y, Xs + [z(tv)])[-1])
    res["random_map"] = {"p99": round(float(np.percentile(rc, 99)), 4), "mean": round(float(np.mean(rc)), 4), "real_above_p99": bool(real > np.percentile(rc, 99))}
    return res

R = {"meta": {"utility_patents": int(N), "subclasses_total": int(K), "subclasses_retained": int(retained.sum()),
              "edges": int(E), "smoke": SMOKE, "min_sample": MIN_SAMPLE}}
# internal validity: edges per citing patent vs the table's own count (cites_us_patents) is not re-read; report coverage instead
R["meta"]["citing_patents_with_edges"] = int((n_out > 0).sum())
R["meta"]["edges_by_period"] = {str(p): int((period == p).sum()) for p in (-1, 0, 1, 2)}
S_sub = text_sim(s_lab, np.arange(K), K)
log("primary")
R["H1_H2_primary"] = build(lab, K, retained, S_sub); log(R["H1_H2_primary"])
R["H3_halfsplit"] = build(lab, K, retained, S_sub, half_mode=True); log(R["H3_halfsplit"])
# R1 noise
R["R1_noise"] = {}
for eps in (0.05, 0.15, 0.30):
    rng = np.random.default_rng(41); L2 = lab.copy(); sel = rng.random(N) < eps; L2[sel] = (L2[sel] + rng.integers(1, K, sel.sum())) % K
    sl = s_lab.copy(); ss = rng.random(len(sl)) < eps; sl[ss] = (sl[ss] + rng.integers(1, K, ss.sum())) % K
    R["R1_noise"][str(eps)] = build(L2, K, retained, text_sim(sl, np.arange(K), K)); log("noise", eps, R["R1_noise"][str(eps)])
# R1b resolution
cls = np.array([s[:3] for s in sub_names]); cn, cl = np.unique(cls, return_inverse=True)
sec = np.array([s[0] for s in sub_names]); sn, sl_ = np.unique(sec, return_inverse=True)
R["R1b_resolution"] = {}
for name, nL, mp in (("class3", len(cn), cl), ("section1", len(sn), sl_)):
    ret = np.zeros(nL, bool); ret[mp[retained]] = True
    S = text_sim(s_lab, mp.astype(np.int32), nL)
    R["R1b_resolution"][name] = build(mp[lab].astype(np.int32), nL, ret, S, thr=5.0); log(name, R["R1b_resolution"][name])
# R2 volume
rng = np.random.default_rng(51); bal = np.zeros(E, bool); nu = []
cits = [np.unique(cit[period == p]) for p in (0, 1, 2)]; nmin = min(len(c) for c in cits)
keepc = np.zeros(N, bool)
for c in cits: keepc[rng.choice(c, nmin, replace=False)] = True
R["R2_volume"] = {"balanced_citing_patents_per_period": int(nmin), "citing_patents_by_period": [len(c) for c in cits]}
R["R2_volume"]["balanced"] = build(lab, K, retained, S_sub, extra_mask=keepc[cit]); log("balanced", R["R2_volume"]["balanced"])
for name, f in (("B_2019_21", lambda: (cy <= 2012) | ((cy >= 2013) & (cy <= 2018)) | ((cy >= 2019) & (cy <= 2021))),
                ("B_2022_25", lambda: (cy <= 2018) | ((cy >= 2022) & (cy <= 2025))),
                ("no_2020_21", lambda: ~((cy == 2020) | (cy == 2021)))):
    R["R2_volume"][name] = build(lab, K, retained, S_sub, extra_mask=f()); log(name, R["R2_volume"][name])
R["R2_volume"]["thr"] = {str(t): build(lab, K, retained, S_sub, thr=t) for t in (1.0, 20.0)}
R["meta"]["runtime_s"] = round(time.time() - T0)
print("SUMMARY_JSON: " + json.dumps(R))
