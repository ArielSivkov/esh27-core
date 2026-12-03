"""Post-hoc (not pre-registered) check for v2 C3: independent coverage over ALL linked passages (no 3..40 hub cap). usage: posthoc_v2.py WORKDIR PRIVDIR OUTDIR"""
import sys, json, collections
W, PRIV, OUT = sys.argv[1:4]
src = open(__file__.replace("posthoc_v2.py", "sefaria_v1.py")).read().split("# ---------- 1. classification")[0]
sys.argv = ["x", W, PRIV, OUT]; exec(src)
import numpy as np, pandas as pd
bl_ = df0[df0.type == ""]
def classify(x, y):
    if x is None or y is None: return "U-DROP"
    if x == y: return "U-SELF"
    if y in BT[x] or x in BT[y]: return "U-BASE"
    if dep(x) in ("commentary", "targum") or dep(y) in ("commentary", "targum"): return "U-SIB" if BT[x] & BT[y] else "U-DEPX"
    return "U-PRIM"
cls = np.array([classify(res(a), res(b)) for a, b in zip(bl_.t1.values, bl_.t2.values)]); prim = bl_[cls == "U-PRIM"]
rich = [tuple(r["tri"]) for r in json.load(open(f"{PRIV}/sefaria_v1_PRIVATE.json"))["UPRIM_L2"] if r["verdict"] == "robust-rich"]
k1, k2, b1, b2, _ = edges(prim, "segment")
d = pd.DataFrame({"p": np.concatenate([k1, k2]), "c": [l2(b) for b in np.concatenate([b2, b1])]}).drop_duplicates()
N = d.p.nunique(); sets = d.groupby("p")["c"].agg(frozenset); cnt = d.c.value_counts()
res_ = []
for t in rich:
    tri = sum(all(c in s for c in t) for s in sets); ex = N * np.prod([cnt[c] / N for c in t]); res_.append((tri, ex))
r = np.array([a / b for a, b in res_])
out = {"N_all_linked_passages": int(N), "triple_all_over_independent_quantiles": q(r), "n_gt_2": int((r > 2).sum()), "n_gt_1": int((r > 1).sum())}
json.dump(out, open(f"{OUT}/sefaria_v2_posthoc.json", "w"), indent=1); print(out)
