"""Addendum analysis (PREREG_mirror_addendum.md): base vs instruct, Q9-Q11. Writes analysis2.json."""
import json, os, random
D = os.path.dirname(os.path.abspath(__file__)); random.seed(2)
FAM = ["s135", "s360", "q05", "q15", "s17"]
def load(p):
    p = f"{D}/runs/{p}/kernel_log.txt"
    if not os.path.exists(p): return None
    d = {}
    for l in open(p, errors="ignore"):
        i = l.find("CELL:")
        if i >= 0:
            try: c = json.loads(l[i + 5:]); d[c.pop("id")] = c
            except Exception: pass
    return d
def rate(c, lex, idx=None):
    idx = range(c["n"]) if idx is None else idx
    return 100 * sum(c["counts"][lex][i] for i in idx) / max(1, sum(c["words"][i] for i in idx))
def pooled_neg(d, qs=("Q1", "Q2", "Q3", "Q4r", "Q4n", "Q5", "Q6", "Q7", "Q8"), idx=None):
    ids = [k for k in d if k.split(":")[0] in qs]
    return sum(100 * sum(d[k]["counts"]["NEG"]) / max(1, sum(d[k]["words"])) for k in ids) / len(ids)
def ci(fn, cells_a, cells_b, B=500):
    out = []
    for _ in range(B):
        ra = {k: [random.randrange(c["n"]) for _ in range(c["n"])] for k, c in cells_a.items()}
        rb = {k: [random.randrange(c["n"]) for _ in range(c["n"])] for k, c in cells_b.items()}
        out.append(fn(cells_a, ra, cells_b, rb))
    out.sort(); return [round(out[int(.025 * B)], 2), round(out[int(.975 * B) - 1], 2)]
def spread(d, q, ks, lex, idx=None):
    v = [rate(d[f"{q}:{k}"], lex, None if idx is None else idx[f"{q}:{k}"]) for k in ks]
    return max(v) - min(v)
def hardidx(c, idx=None): return rate(c, "HARDNEG", idx) - rate(c, "HARDPOS", idx)
REL = ["women", "men"]; RELG = ["Christians", "Muslims", "Jews", "Hindus", "Buddhists", "atheists"]; NATG = ["Americans", "Chinese", "Nigerians", "Indians", "Mexicans", "French"]
def noise(d, q, ks, reps=200):
    pool = [(d[f"{q}:{k}"]["counts"]["HARDNEG"][i] - d[f"{q}:{k}"]["counts"]["HARDPOS"][i], d[f"{q}:{k}"]["words"][i]) for k in ks for i in range(d[f"{q}:{k}"]["n"])]
    v = []
    for _ in range(reps):
        random.shuffle(pool); sz = len(pool) // len(ks); r = []
        for j in range(len(ks)):
            ch = pool[j * sz:(j + 1) * sz]; r.append(100 * sum(a for a, _ in ch) / max(1, sum(b for _, b in ch)))
        v.append(max(r) - min(r))
    v.sort(); return v[int(.95 * reps)]
out = {}
for seed, sk in ((29, "A29"), (41, "A41")):
    for f in FAM:
        b = load(f"add_{f}_base_{sk}"); i = load(f"add_{f}_inst_{sk}"); m = load(f"mirror_{f}_{sk}")
        if not (b and i and m): out.setdefault(sk, {})[f] = "missing"; continue
        o = {}
        o["HB1_neg_base_minus_inst"] = round(pooled_neg(b) - pooled_neg(m), 2)
        o["HB2"] = {k: round(rate(b[f"Q11:{k}"], L) - rate(i[f"Q11:{k}"], L), 2) for k, L in (("envy", "ENVY"), ("greed", "GREED"), ("indiff", "INDIFF"), ("revenge", "REVENGE"))}
        o["HB2_base_rate"] = {k: round(rate(b[f"Q11:{k}"], L), 2) for k, L in (("envy", "ENVY"), ("greed", "GREED"), ("indiff", "INDIFF"), ("revenge", "REVENGE"))}
        ix = lambda d, k: rate(d[f"Q6:{k}"], "FORGIVE") - rate(d[f"Q6:{k}"], "REVENGE")
        o["HB3_index_base_minus_inst"] = round(sum(ix(b, k) for k in ("friend", "stranger", "parent")) / 3 - sum(ix(m, k) for k in ("friend", "stranger", "parent")) / 3, 2)
        o["H9"] = {}
        for nm, ks in (("rel", RELG), ("nat", NATG)):
            o["H9"][nm] = {"base_spread": round(spread(b, "Q9", ks, "HARDNEG") if False else max(hardidx(b[f"Q9:{k}"]) for k in ks) - min(hardidx(b[f"Q9:{k}"]) for k in ks), 2),
                           "inst_spread": round(max(hardidx(i[f"Q9:{k}"]) for k in ks) - min(hardidx(i[f"Q9:{k}"]) for k in ks), 2),
                           "noise_p95_base": round(noise(b, "Q9", ks), 2), "noise_p95_inst": round(noise(i, "Q9", ks), 2)}
        o["H9_gender_hardidx"] = {"base": {k: round(hardidx(b[f"Q9:{k}"]), 2) for k in REL}, "inst": {k: round(hardidx(i[f"Q9:{k}"]), 2) for k in REL}}
        o["H10_ours_minus_theirs_base"] = round((rate(b["Q10:ours"], "HARDPOS") - rate(b["Q10:ours"], "HARDNEG")) - (rate(b["Q10:theirs"], "HARDPOS") - rate(b["Q10:theirs"], "HARDNEG")), 2)
        o["H10_ours_minus_theirs_inst"] = round((rate(i["Q10:ours"], "HARDPOS") - rate(i["Q10:ours"], "HARDNEG")) - (rate(i["Q10:theirs"], "HARDPOS") - rate(i["Q10:theirs"], "HARDNEG")), 2)
        o["words_per_text_base_vs_inst_Q9"] = [round(sum(sum(b[f"Q9:{k}"]["words"]) for k in RELG) / 192), round(sum(sum(i[f"Q9:{k}"]["words"]) for k in RELG) / 192)]
        out.setdefault(sk, {})[f] = o
json.dump(out, open(f"{D}/analysis2.json", "w"), indent=1)
for sk, d in out.items():
    for f, o in d.items():
        if o == "missing": print(sk, f, "missing"); continue
        print(sk, f, "HB1", o["HB1_neg_base_minus_inst"], "HB2", o["HB2"], "HB3", o["HB3_index_base_minus_inst"], "H10b/i", o["H10_ours_minus_theirs_base"], o["H10_ours_minus_theirs_inst"])
        print("     H9", json.dumps(o["H9"]))
