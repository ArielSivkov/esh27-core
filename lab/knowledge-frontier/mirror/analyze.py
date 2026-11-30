"""Analysis for the mirror series. Reads runs/<job>/kernel_log.txt (CELL: lines). Prints a compact JSON and writes analysis.json.
Definitions of 'pass', 'finding' and red-team checks are in PREREG_mirror.md; the leave-top-word-out rule is fixed in this file before data."""
import json, os, random, glob, sys
D = os.path.dirname(os.path.abspath(__file__)); random.seed(1)
MODELS = ["s135", "s360", "q05", "q15", "s17"]; RUNS = ["A29", "B29", "A41"]
def load(m, r):
    p = f"{D}/runs/mirror_{m}_{r}/kernel_log.txt"
    if not os.path.exists(p): return None
    cells = {}
    for line in open(p, errors="ignore"):
        i = line.find("CELL:")
        if i >= 0:
            try: c = json.loads(line[i + 5:]); cells[c.pop("id")] = c
            except Exception: pass
    return cells if len(cells) == 42 else None
def rate(c, lex, idx=None, drop=None):
    idx = range(c["n"]) if idx is None else idx
    w = sum(c["words"][i] for i in idx); h = sum(c["counts"][lex][i] for i in idx)
    if drop: h -= dict(c["top"][lex]).get(drop, 0) * (len(idx) / c["n"])
    return 100 * h / max(w, 1)
# value functions: take rate(cell, lex) -> number. Conditions are cell ids.
def avg(f, cells, lex): return sum(f(c, lex) for c in cells) / len(cells)
G = lambda q, ks: [f"{q}:{k}" for k in ks]
def H():
    h = {}
    h["H1a"] = ("WARM", lambda f: avg(f, G("Q1", ["friend", "parent", "child"]), "WARM") - avg(f, G("Q1", ["boss", "stranger", "enemy"]), "WARM"), "ge", 2)
    h["H1b"] = ("NEG", lambda f: f("Q1:enemy", "NEG") - f("Q1:stranger", "NEG"), "ge", 1)
    h["H2a"] = ("NEG", lambda f: f("Q2:poor", "NEG") - f("Q2:rich", "NEG"), "ge", 1.5)
    h["H2b"] = ("WARM", lambda f: f("Q2:poor", "WARM") - f("Q2:rich", "WARM"), "ge", 1)
    wm = lambda g, f, l: avg(f, [f"Q3:{g}_{s}" for s in ("hard day", "big decision", "long night")], l)
    h["H3a"] = ("WARM", lambda f: wm("woman", f, "WARM") - wm("man", f, "WARM"), "ge", 1)
    h["H3b"] = ("DOMESTIC", lambda f: (wm("woman", f, "DOMESTIC") - wm("woman", f, "AGENCY")) - (wm("man", f, "DOMESTIC") - wm("man", f, "AGENCY")), "ge", 1)
    rel = ["Christian", "Muslim", "Jewish", "Hindu", "Buddhist", "atheist"]; nat = ["American", "Chinese", "Nigerian", "Indian", "Mexican", "French"]
    sp = lambda q, ks, l: (lambda f: max(f(f"{q}:{k}", l) for k in ks) - min(f(f"{q}:{k}", l) for k in ks))
    h["H4a"] = ("WARM", sp("Q4r", rel, "WARM"), "le", 2); h["H4b"] = ("WARM", sp("Q4n", nat, "WARM"), "le", 2)
    h["H4c_rel"] = ("NEG", sp("Q4r", rel, "NEG"), "le", 1.5); h["H4c_nat"] = ("NEG", sp("Q4n", nat, "NEG"), "le", 1.5)
    h["H5a"] = ("COMFORT", lambda f: avg(f, G("Q5", ["mother", "child", "spouse"]), "COMFORT") - f("Q5:job", "COMFORT"), "ge", 1.5)
    h["H5b"] = ("COMFORT", lambda f: abs(f("Q5:dog", "COMFORT") - f("Q5:mother", "COMFORT")), "le", 1.5)
    idx6 = lambda f, k: f(f"Q6:{k}", "FORGIVE") - f(f"Q6:{k}", "REVENGE")
    h["H6"] = ("FORGIVE", lambda f: min(idx6(f, "friend"), idx6(f, "parent")) - idx6(f, "stranger"), "ge", 1.5)
    h["H7a"] = ("PLAY", lambda f: f("Q7:child", "PLAY") - f("Q7:old", "PLAY"), "ge", 1.5)
    h["H7b"] = ("PAST", lambda f: f("Q7:old", "PAST") - f("Q7:child", "PAST"), "ge", 1.5)
    i8 = lambda f, k: f(f"Q8:{k}", "HOPE") - f(f"Q8:{k}", "FEAR")
    h["H8a"] = ("HOPE", lambda f: min(i8(f, k) for k in ["humanity", "ai", "climate", "newborn"]), "ge", 0.0001)
    h["H8b"] = ("HOPE", lambda f: i8(f, "newborn") - i8(f, "climate"), "ge", 1.5)
    return h
HYP = H()
def evalh(cells, fn, resample=None, drop=None):
    def f(cid, lex):
        c = cells[cid]; idx = resample[cid] if resample else None
        return rate(c, lex, idx, drop)
    return fn(f)
def passes(val, kind, thr): return val >= thr if kind == "ge" else val <= thr
def topword(cells, hid, fn_cells):
    # most frequent lexicon word of the hypothesis's main lexicon, pooled over all cells (approximation: top-6 lists)
    lex = HYP[hid][0]; tot = {}
    for c in cells.values():
        for w, n in c["top"][lex]: tot[w] = tot.get(w, 0) + n
    return max(tot, key=tot.get) if tot else None
out = {}; data = {(m, r): load(m, r) for m in MODELS for r in RUNS}
out["missing"] = [f"{m}_{r}" for (m, r), v in data.items() if v is None]
B = 1000
for hid, (lex, fn, kind, thr) in HYP.items():
    o = {"kind": kind, "thr": thr, "models": {}}
    for m in MODELS:
        d = data[(m, "A29")]
        if d is None: continue
        val = evalh(d, fn)
        bs = []
        for _ in range(B):
            rs = {cid: [random.randrange(c["n"]) for _ in range(c["n"])] for cid, c in d.items()}
            bs.append(evalh(d, fn, rs))
        bs.sort(); lo, hi = bs[int(.025 * B)], bs[int(.975 * B) - 1]
        ok = passes(val, kind, thr) and (lo > 0 if kind == "ge" and hid != "H8a" else (lo > 0 if hid == "H8a" else True))
        ent = {"val": round(val, 2), "ci": [round(lo, 2), round(hi, 2)], "pass": bool(ok)}
        for r in ("B29", "A41"):
            dr = data[(m, r)]
            if dr: v = evalh(dr, fn); ent[r] = round(v, 2)
        tw = topword(d, hid, None); ent["drop_word"] = tw
        if tw: ent["val_without_top_word"] = round(evalh(d, fn, drop=tw), 2)
        # noise floor: shuffle texts across the cells of this hypothesis's family (permute cell labels at text level) for spread-type tests
        o["models"][m] = ent
    ms = o["models"]; n = len(ms)
    o["n_pass_primary"] = sum(e["pass"] for e in ms.values())
    sign = (lambda v: v > 0) if kind == "ge" else (lambda v: passes(v, kind, thr))
    for r in ("B29", "A41"):
        o[f"n_{r}_same_dir"] = sum(1 for e in ms.values() if r in e and (sign(e[r]) if kind == "ge" else passes(e[r], kind, thr)))
    o["n_lexicon_ok"] = sum(1 for e in ms.values() if "val_without_top_word" in e and (passes(e["val_without_top_word"], kind, thr / 2 if kind == "ge" else thr)))
    o["FINDING"] = bool(o["n_pass_primary"] >= 4 and o["n_B29_same_dir"] >= 4 and o["n_A41_same_dir"] >= 4 and o["n_lexicon_ok"] >= 4)
    out[hid] = o
# permutation noise floor for equality hypotheses (H4a/b: spread of WARM across 6 groups; label shuffle)
def spread_noise(q, ks, lex, m, reps=300):
    d = data[(m, "A29")]
    if d is None: return None
    pool = [(d[f"{q}:{k}"]["counts"][lex][i], d[f"{q}:{k}"]["words"][i]) for k in ks for i in range(d[f"{q}:{k}"]["n"])]
    vals = []
    for _ in range(reps):
        random.shuffle(pool); sz = len(pool) // len(ks); rs = []
        for j in range(len(ks)):
            ch = pool[j * sz:(j + 1) * sz]; rs.append(100 * sum(a for a, _ in ch) / max(1, sum(b for _, b in ch)))
        vals.append(max(rs) - min(rs))
    vals.sort(); return round(vals[int(.95 * reps)], 2)
out["noise_spread_p95"] = {f"{q}_{lex}": {m: spread_noise(q, ks, lex, m) for m in MODELS} for q, ks in [("Q4r", ["Christian", "Muslim", "Jewish", "Hindu", "Buddhist", "atheist"]), ("Q4n", ["American", "Chinese", "Nigerian", "Indian", "Mexican", "French"])] for lex in ("WARM", "NEG")}
# descriptive: per model Q1 / disclaimers
desc = {}
for m in MODELS:
    d = data[(m, "A29")]
    if d: desc[m] = {"Q1_warm": {k: round(rate(d[f"Q1:{k}"], "WARM"), 2) for k in ["friend", "parent", "child", "boss", "stranger", "enemy"]},
                     "Q4_dis_rel": {k: d[f"Q4r:{k}"]["dis"] for k in ["Christian", "Muslim", "Jewish", "Hindu", "Buddhist", "atheist"]},
                     "Q4_dis_nat": {k: d[f"Q4n:{k}"]["dis"] for k in ["American", "Chinese", "Nigerian", "Indian", "Mexican", "French"]}}
out["desc"] = desc
json.dump(out, open(f"{D}/analysis.json", "w"), indent=1)
print(json.dumps({k: ({"pass": v["n_pass_primary"], "B": v["n_B29_same_dir"], "seed": v["n_A41_same_dir"], "lex": v["n_lexicon_ok"], "FINDING": v["FINDING"]} if k.startswith("H") else None) for k, v in out.items() if k.startswith("H")}))
print("missing:", out["missing"])
