"""lawpat v0b — case law (CourtListener via docketx/us-caselaw + official citation-map). Follows PREREG_lawpat_v0b.md.
Only aggregates are printed/saved; no pair lists. Env: SMOKE=1, MIN_SAMPLE, NBOOT."""
import os, sys, json, time, gc, subprocess, re, gzip, urllib.request
SMOKE = os.environ.get("SMOKE") == "1"
MIN_SAMPLE = int(os.environ.get("MIN_SAMPLE", "150")); NBOOT = int(os.environ.get("NBOOT", "999"))
for m in ("pyarrow", "huggingface_hub", "scikit-learn", "scipy", "pandas", "orjson"):
    try: __import__({"scikit-learn": "sklearn"}.get(m, m))
    except ImportError: subprocess.run([sys.executable, "-m", "pip", "-q", "install", m])
import numpy as np, pandas as pd, orjson
from scipy.stats import rankdata
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize
from huggingface_hub import hf_hub_download, HfApi
REPO = "docketx/us-caselaw"
T0 = time.time()
def log(*a): print(f"[{time.time()-T0:7.0f}s]", *a, flush=True)
MASK = (1 << 64) - 1
def h64(x, seed=29):
    z = (x + seed * 0x9E3779B97F4A7C15) & MASK
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
    return z ^ (z >> 31)

# ---- file list: exactly the files the dataset card's `opinions` config lists (avoids duplicate versions)
api = HfApi(); allf = [f.path for f in api.list_repo_tree(REPO, repo_type="dataset", path_in_repo="data", recursive=True) if hasattr(f, "size")]
card = open(hf_hub_download(REPO, "README.md", repo_type="dataset")).read()
pats = [p.strip()[2:].strip() for p in card.split("dataset_info:")[0].splitlines() if p.strip().startswith("- data/")]
import fnmatch
files = sorted({f for f in allf for p in pats if fnmatch.fnmatch(f, p)})
if SMOKE: files = [f for f in files if "/scotus/" in f or "/vt/" in f]
log("files", len(files))

oid_l, court_l, yr_l, jur_l = [], [], [], []
court_ix, jur_ix, keep = {}, {}, {}
for f in files:
    jur = f.split("/")[1]; ji = jur_ix.setdefault(jur, len(jur_ix))
    p = hf_hub_download(REPO, f, repo_type="dataset"); n = 0
    with gzip.open(p, "rb") as fh:
        for line in fh:
            try: d = orjson.loads(line); oid = int(d["extra"]["cl_opinion_id"]); dt = d.get("date") or ""; yr = int(dt[:4]); c = d.get("court") or ""
            except Exception: continue
            if not c or yr < 1700 or yr > 2026: continue
            ci = court_ix.setdefault(c, len(court_ix))
            oid_l.append(oid); court_l.append(ci); yr_l.append(yr); jur_l.append(ji); n += 1
            if yr <= 2018:
                t = d.get("text") or ""
                if len(t) >= 500:
                    lst = keep.setdefault(ci, []); lst.append((h64(oid), oid, t[:5000]))
                    if len(lst) > 400: lst.sort(); del lst[150:]
    os.remove(p); log("file", f, n, "opinions so far", len(oid_l))
for lst in keep.values(): lst.sort(); del lst[150:]
oid = np.array(oid_l, np.int64); court = np.array(court_l, np.int32); yrs = np.array(yr_l, np.int16); jur = np.array(jur_l, np.int16); del oid_l, court_l, yr_l, jur_l
o = np.argsort(oid, kind="stable"); oid, court, yrs, jur = oid[o], court[o], yrs[o], jur[o]
u = np.concatenate([[True], oid[1:] != oid[:-1]]); oid, court, yrs, jur = oid[u], court[u], yrs[u], jur[u]
N = len(oid); K = len(court_ix); court_names = np.array(sorted(court_ix, key=court_ix.get))
jur_of_court = np.zeros(K, np.int32); jur_of_court[court] = jur  # court -> jurisdiction (file folder)
nj = len(jur_ix); log("opinions", N, "courts", K, "jurisdictions", nj)
lab = court.astype(np.int32)
retained = np.array([len(keep.get(i, [])) >= MIN_SAMPLE for i in range(K)])
log("courts with full text sample", int(retained.sum()))
txt, s_lab = [], []
for i in range(K):
    if retained[i]:
        for h, o_, t in keep[i]: txt.append(t); s_lab.append(i)
s_lab = np.array(s_lab, np.int32); del keep
vec = TfidfVectorizer(sublinear_tf=True, stop_words="english", min_df=5, max_features=50000, dtype=np.float32)
X = normalize(vec.fit_transform(txt)); del txt
def text_sim(sample_labels, groups, ngroups):
    g = groups[sample_labels]
    M = sparse.csr_matrix((np.ones(len(g), np.float32), (g, np.arange(len(g)))), shape=(ngroups, len(g)))
    C = normalize(M @ X); return (C @ C.T).toarray()
log("tfidf", X.shape)

# ---- citation map (official CourtListener bulk)
url = "https://com-courtlistener-storage.s3-us-west-2.amazonaws.com/bulk-data/citation-map-2026-09-30.csv.bz2"
loc = "/tmp/citation-map.csv.bz2" if not SMOKE else "/tmp/cm_smoke.csv.bz2"
if not os.path.exists(loc): urllib.request.urlretrieve(url, loc)
cit_l, ced_l, tot, found = [], [], 0, 0
for ch in pd.read_csv(loc, chunksize=5_000_000):
    cols = {c.lower(): c for c in ch.columns}
    a = ch[cols["citing_opinion_id"]].values.astype(np.int64); b = ch[cols["cited_opinion_id"]].values.astype(np.int64)
    ia = np.searchsorted(oid, a); ia[ia == N] = 0; ib = np.searchsorted(oid, b); ib[ib == N] = 0
    m = (oid[ia] == a) & (oid[ib] == b); tot += len(a); found += int(m.sum())
    cit_l.append(ia[m].astype(np.int32)); ced_l.append(ib[m].astype(np.int32))
    if SMOKE and tot > 3_000_000: break
cit = np.concatenate(cit_l); ced = np.concatenate(ced_l); del cit_l, ced_l; E = len(cit)
log("edges", E, "of", tot, "resolved", round(found / tot, 4))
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
def analyse(yB, Xlist, tx, iu, ju, nR, rng_seed=7, nboot=NBOOT, nperm=100, cov=()):
    """yB,Xlist,tx: pair arrays (already restricted). returns coef (text index = last), CI, p, random-map pct99"""
    Y = z(yB); Xs = [z(x) for x in Xlist] + [z(tx)] + [c.astype(float) for c in cov]
    ti = len(Xlist); b = ols(Y, Xs)[1:]; rng = np.random.default_rng(rng_seed); bs = []
    for _ in range(nboot):
        m = rng.multinomial(nR, np.ones(nR) / nR).astype(np.float64); w = m[iu] * m[ju]
        if w.sum() == 0: continue
        bs.append(ols(Y, Xs, w)[1 + ti])
    bs = np.array(bs); out = {"coefs": [round(float(x), 4) for x in b], "text_coef": round(float(b[ti]), 4),
        "ci95": [round(float(np.percentile(bs, 2.5)), 4), round(float(np.percentile(bs, 97.5)), 4)],
        "p": round(float((np.sum(bs <= 0) + 1) / (len(bs) + 1)), 4), "pairs": int(len(Y))}
    return out
def build(L, nL, ret, S, mask_fn=None, extra_mask=None, thr=5.0, half_mode=None, jur_of=None, mode=None):
    """returns pair dict of lifts per period and the analysis result"""
    base = np.ones(E, bool) if extra_mask is None else extra_mask
    M0 = pair_counts(L, base & (period == 0), nL); M1 = pair_counts(L, base & (period == 1), nL)
    M2 = pair_counts(L, base & (period == 2), nL)
    l0, e0 = lift(M0); l1, e1 = lift(M1); l2, e2 = lift(M2)
    ri = np.where(ret)[0]; iu, ju = np.triu_indices(len(ri), 1); a, b = ri[iu], ri[ju]
    sel = e1[a, b] >= (0 if SMOKE else thr); sel = sel & (jur_of[a] != jur_of[b]) if mode == 'cross' else sel
    a, b, iu2, ju2 = a[sel], b[sel], iu[sel], ju[sel]
    cov = (jur_of[a] == jur_of[b],) if mode == 'samej' else ()
    info = {"n_retained": int(ret.sum()), "pairs": int(sel.sum()), "edges_P0_P1_B": [int(M0.sum() / 2), int(M1.sum() / 2), int(M2.sum() / 2)]}
    if half_mode:
        MX = pair_counts(L, base & (period == 1) & half, nL); MY = pair_counts(L, base & (period == 1) & ~half, nL)
        lX, _ = lift(MX); lY, _ = lift(MY)
        res = analyse(l2[a, b], [lX[a, b], lY[a, b]], S[a, b], iu2, ju2, len(ri)); return res | info
    res = analyse(l2[a, b], [l1[a, b], l0[a, b]], S[a, b], iu2, ju2, len(ri), cov=cov); res |= info
    # H2: random text map = same sim matrix with permuted category labels
    rng = np.random.default_rng(99); real = res["text_coef"]; Y = z(l2[a, b]); Xs = [z(l1[a, b]), z(l0[a, b])]; rc = []; covs = [c.astype(float) for c in cov]
    Sr = S[np.ix_(ri, ri)]
    for _ in range(100):
        pm = rng.permutation(len(ri)); tv = Sr[pm[iu2], pm[ju2]]; rc.append(ols(Y, Xs + [z(tv)] + covs)[3])
    res["random_map"] = {"p99": round(float(np.percentile(rc, 99)), 4), "mean": round(float(np.mean(rc)), 4), "real_above_p99": bool(real > np.percentile(rc, 99))}
    return res


R = {"meta": {"opinions": int(N), "courts_total": int(K), "courts_retained": int(retained.sum()), "jurisdictions": int(nj), "edges_resolved": int(E),
              "edges_total_in_map": int(tot), "resolved_share": round(found / tot, 4), "smoke": SMOKE, "min_sample": MIN_SAMPLE,
              "edges_by_period": {str(p): int((period == p).sum()) for p in (-1, 0, 1, 2)}}}
S_c = text_sim(s_lab, np.arange(K), K); jc = jur_of_court
log("primary")
R["H1_H2_primary"] = build(lab, K, retained, S_c, jur_of=jc); log(R["H1_H2_primary"])
R["H3_halfsplit"] = build(lab, K, retained, S_c, half_mode=True, jur_of=jc); log(R["H3_halfsplit"])
R["R5a_same_jurisdiction_covariate"] = build(lab, K, retained, S_c, jur_of=jc, mode="samej"); log("R5a", R["R5a_same_jurisdiction_covariate"])
R["R5b_cross_jurisdiction_only"] = build(lab, K, retained, S_c, jur_of=jc, mode="cross"); log("R5b", R["R5b_cross_jurisdiction_only"])
R["R1_noise"] = {}
for eps in (0.05, 0.15, 0.30):
    rng = np.random.default_rng(41); L2 = lab.copy(); sel = rng.random(N) < eps; L2[sel] = (L2[sel] + rng.integers(1, K, sel.sum())) % K
    sl = s_lab.copy(); ss = rng.random(len(sl)) < eps; sl[ss] = (sl[ss] + rng.integers(1, K, ss.sum())) % K
    R["R1_noise"][str(eps)] = build(L2, K, retained, text_sim(sl, np.arange(K), K), jur_of=jc); log("noise", eps, R["R1_noise"][str(eps)])
rng = np.random.default_rng(51); nu = []
cits = [np.unique(cit[period == p]) for p in (0, 1, 2)]; nmin = min(len(c) for c in cits); keepc = np.zeros(N, bool)
for c in cits: keepc[rng.choice(c, nmin, replace=False)] = True
R["R2_volume"] = {"balanced_citing_opinions_per_period": int(nmin), "citing_opinions_by_period": [len(c) for c in cits]}
R["R2_volume"]["balanced"] = build(lab, K, retained, S_c, extra_mask=keepc[cit], jur_of=jc); log("balanced", R["R2_volume"]["balanced"])
for name, f in (("B_2019_21", lambda: (cy <= 2018) | ((cy >= 2019) & (cy <= 2021))), ("B_2022_25", lambda: (cy <= 2018) | ((cy >= 2022) & (cy <= 2025))),
                ("no_2020_21", lambda: ~((cy == 2020) | (cy == 2021)))):
    R["R2_volume"][name] = build(lab, K, retained, S_c, extra_mask=f(), jur_of=jc); log(name, R["R2_volume"][name])
R["R2_volume"]["thr"] = {str(t): build(lab, K, retained, S_c, thr=t, jur_of=jc) for t in (1.0, 20.0)}
# R6: jurisdiction level
mpj = jur_of_court.astype(np.int32); retj = np.zeros(nj, bool); retj[mpj[retained]] = True
R["R6_jurisdiction_level"] = build(mpj[lab].astype(np.int32), nj, retj, text_sim(s_lab, mpj, nj), jur_of=np.arange(nj)); log("R6", R["R6_jurisdiction_level"])
R["meta"]["runtime_s"] = round(time.time() - T0)
print("SUMMARY_JSON: " + json.dumps(R))
