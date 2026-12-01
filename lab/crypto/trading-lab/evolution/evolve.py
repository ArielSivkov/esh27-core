"""ESH27 evolution lab — genetic families of trading bots (paper only).

Natural selection over strategy genomes on BTC/USD 1-minute history:
  - 3 families (species): zrev (mean reversion), brk (breakout), mom (momentum). Each evolves in its own niche,
    so one family can't wipe out the others (diversity), plus a few migrants per generation.
  - Genes: family params + timeframe (1/5/15 min) + take-profit, stop, max hold, direction (both/long/short),
    leverage 1..100. Liquidation: if an adverse move inside a trade reaches ~1/leverage, equity -> 0. Dead is dead.
  - Mutation (gaussian / random reset), crossover inside a family, and random immigrants (randomization).
  - Data split, never mixed:  TRAIN  = 120 days before VALID_START   (fitness for selection)
                               VALID  = VALID_START .. FORWARD_START  (pick champions; never trained on)
                               FORWARD= from FORWARD_START            (only the daily paper trader sees it)
Gen 2+: fitness = worst of 4 time folds of TRAIN (must survive every environment).
Champions (best on VALID among each family's top-10 on TRAIN) are frozen to champions.json and join paper trading.

  python3 -I evolve.py <btcusd_1-min_data.csv> <out_dir> [generations] [pop_per_family]
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

FORWARD_START = pd.Timestamp("2026-11-28", tz="UTC")
VALID_START = pd.Timestamp("2026-10-01", tz="UTC")
TRAIN_DAYS = 120
FEE, SLIP = 0.0005, 0.0001          # futures-style taker fee per side + slippage
RNG = np.random.default_rng(27)
FAMILIES = ("zrev", "brk", "mom")
TFS = (1, 5, 15)


def load(path, since, until):
    keep = []
    a, b = int(since.timestamp()), int(until.timestamp())
    for ch in pd.read_csv(path, usecols=["Timestamp", "Open", "High", "Low", "Close"], chunksize=1_000_000):
        ch = ch[(ch["Timestamp"] >= a) & (ch["Timestamp"] < b)]
        if len(ch):
            keep.append(ch)
    d = pd.concat(keep)
    d.index = pd.to_datetime(d["Timestamp"], unit="s", utc=True)
    d = d[~d.index.duplicated()].sort_index()
    return d[["Open", "High", "Low", "Close"]].astype(float)


def bars(df, tf):
    if tf == 1:
        return df
    return df.resample(f"{tf}min").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()


# ---------------- genome ----------------
def random_genome(fam=None):
    fam = fam or RNG.choice(FAMILIES)
    g = {"fam": str(fam), "tf": int(RNG.choice(TFS)),
         "n": int(RNG.integers(5, 300)), "thr": float(RNG.uniform(0.5, 4.0)),
         "tp": float(10 ** RNG.uniform(-3.3, -1.3)), "sl": float(10 ** RNG.uniform(-3.3, -1.5)),
         "hold": int(RNG.integers(3, 600)), "dir": int(RNG.choice([0, 1, -1])),
         "lev": float(round(10 ** RNG.uniform(0, 2), 1))}
    return g


def mutate(g, rate=0.3):
    g = dict(g)
    if RNG.random() < rate: g["tf"] = int(RNG.choice(TFS))
    if RNG.random() < rate: g["n"] = int(np.clip(g["n"] * math.exp(RNG.normal(0, 0.3)), 3, 600))
    if RNG.random() < rate: g["thr"] = float(np.clip(g["thr"] + RNG.normal(0, 0.4), 0.2, 6))
    if RNG.random() < rate: g["tp"] = float(np.clip(g["tp"] * math.exp(RNG.normal(0, 0.3)), 2e-4, 0.1))
    if RNG.random() < rate: g["sl"] = float(np.clip(g["sl"] * math.exp(RNG.normal(0, 0.3)), 2e-4, 0.05))
    if RNG.random() < rate: g["hold"] = int(np.clip(g["hold"] * math.exp(RNG.normal(0, 0.4)), 2, 2000))
    if RNG.random() < rate * 0.5: g["dir"] = int(RNG.choice([0, 1, -1]))
    if RNG.random() < rate: g["lev"] = float(round(np.clip(g["lev"] * math.exp(RNG.normal(0, 0.4)), 1, 100), 1))
    return g


def crossover(a, b):
    return {k: (a[k] if RNG.random() < 0.5 else b[k]) for k in a} | {"fam": a["fam"]}


# ---------------- signals + simulator ----------------
def signals(d, g):
    c = d["Close"]
    n = g["n"]
    if g["fam"] == "zrev":
        z = (c - c.rolling(n).mean()) / c.rolling(n).std()
        s = np.where(z < -g["thr"], 1, np.where(z > g["thr"], -1, 0))
    elif g["fam"] == "brk":
        hi, lo = d["High"].rolling(n).max().shift(1), d["Low"].rolling(n).min().shift(1)
        s = np.where(c > hi, 1, np.where(c < lo, -1, 0))
    else:  # mom
        r = c / c.shift(n) - 1
        vol = c.pct_change().rolling(n).std() * math.sqrt(n)
        s = np.where(r > g["thr"] * vol, 1, np.where(r < -g["thr"] * vol, -1, 0))
    s = np.nan_to_num(s).astype(np.int64)
    if g["dir"] == 1:
        s[s < 0] = 0
    elif g["dir"] == -1:
        s[s > 0] = 0
    return s


@njit(cache=False)
def simulate(o, h, l, c, sig, tp, sl, hold, lev, fee):
    eq, peak, mdd = 1.0, 1.0, 0.0
    pos, entry, t_in, ntr, wins = 0, 0.0, 0, 0, 0
    liq = 1.0 / lev - 0.005
    for i in range(1, len(c)):
        if pos != 0:
            adverse = (entry - l[i]) / entry if pos == 1 else (h[i] - entry) / entry
            favor = (h[i] - entry) / entry if pos == 1 else (entry - l[i]) / entry
            ret = 9.0
            if liq > 0 and adverse >= liq:
                eq = 0.0
                return eq, 1.0, ntr + 1, wins
            if adverse >= sl:
                ret = -sl
            elif favor >= tp:
                ret = tp
            elif i - t_in >= hold:
                ret = pos * (c[i] - entry) / entry
            if ret != 9.0:
                eq *= 1.0 + lev * (ret - 2.0 * fee)
                ntr += 1
                if ret - 2.0 * fee > 0:
                    wins += 1
                pos = 0
                if eq <= 0:
                    return 0.0, 1.0, ntr, wins
                if eq > peak:
                    peak = eq
                dd = 1.0 - eq / peak
                if dd > mdd:
                    mdd = dd
        if pos == 0 and sig[i - 1] != 0:          # signal at close of i-1, enter at open of i
            pos, entry, t_in = sig[i - 1], o[i], i
    return eq, mdd, ntr, wins


def evaluate(cache, g):
    d = cache[g["tf"]]
    s = signals(d, g)
    tp_hold = max(1, int(g["hold"] / g["tf"]))
    eq, mdd, ntr, wins = simulate(d["Open"].values, d["High"].values, d["Low"].values, d["Close"].values,
                                   s, g["tp"], g["sl"], tp_hold, g["lev"], FEE + SLIP)
    return {"eq": float(eq), "mdd": float(mdd), "trades": int(ntr), "win": round(wins / ntr, 3) if ntr else None}


def fitness(m, days):
    if m["eq"] <= 0:
        return -1e9                               # liquidated: dead
    if m["trades"] < max(5, days // 10):
        return -1e6                               # didn't really trade
    return math.log(m["eq"]) - 2.0 * m["mdd"]     # growth, punished by drawdown


FOLDS = 4


def robust_fitness(fold_caches, g, days):
    """Gen-2 rule: a genome must survive every environment (4 time folds). Fitness = its WORST fold."""
    return min(fitness(evaluate(fc, g), days) for fc in fold_caches)


def evolve(train, valid, gens, popn):
    tc = {tf: bars(train, tf) for tf in TFS}
    vc = {tf: bars(valid, tf) for tf in TFS}
    edges = np.linspace(0, len(train), FOLDS + 1).astype(int)
    folds = [train.iloc[edges[k]:edges[k + 1]] for k in range(FOLDS)]
    fcs = [{tf: bars(f, tf) for tf in TFS} for f in folds]
    tdays = (train.index[-1] - train.index[0]).days // FOLDS
    pops = {f: [random_genome(f) for _ in range(popn)] for f in FAMILIES}
    history = []
    for gen in range(gens):
        row = {"gen": gen}
        for f in FAMILIES:
            scored = sorted(((robust_fitness(fcs, g, tdays), g) for g in pops[f]), key=lambda x: -x[0])
            row[f] = round(scored[0][0], 4)
            row[f + "_alive"] = sum(1 for s, _ in scored if s > -1e8)
            elite = [g for _, g in scored[: max(2, popn // 5)]]
            kids = list(elite)
            while len(kids) < popn - max(1, popn // 10):
                a, b = RNG.choice(len(elite), 2)
                kids.append(mutate(crossover(elite[a], elite[b])))
            while len(kids) < popn:
                kids.append(random_genome(f))         # random immigrants
            pops[f] = kids
        history.append(row)
        print(row, flush=True)
    champs = {}
    for f in FAMILIES:
        scored = sorted(((robust_fitness(fcs, g, tdays), g) for g in pops[f]), key=lambda x: -x[0])[:10]
        best = None
        for s, g in scored:
            mv = evaluate(vc, g)
            fv = fitness(mv, max(1, (valid.index[-1] - valid.index[0]).days))
            if best is None or fv > best["valid_fitness"]:
                best = {"genome": g, "train": evaluate(tc, g), "train_fitness": round(s, 4),
                        "valid": mv, "valid_fitness": round(fv, 4)}
        champs[f] = best
    return champs, history


def main(csv, out_dir, gens=25, popn=60):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    df = load(csv, VALID_START - pd.Timedelta(days=TRAIN_DAYS), FORWARD_START)
    train, valid = df[df.index < VALID_START], df[df.index >= VALID_START]
    champs, hist = evolve(train, valid, int(gens), int(popn))
    res = {"frozen_at": pd.Timestamp.now(tz="UTC").isoformat(), "train": [str(train.index[0]), str(train.index[-1])],
           "valid": [str(valid.index[0]), str(valid.index[-1])], "fee_per_side": FEE, "slip": SLIP,
           "seconds": round(time.time() - t0), "champions": champs, "history": hist}
    (out / "champions.json").write_text(json.dumps(res, indent=1))
    lines = ["# מעבדת אבולוציה: אלופי המשפחות", "",
             "| משפחה | גנום | אימון: הון ×, ירידה | אימות (לא נראה): הון ×, ירידה, עסקאות |", "|---|---|---|---|"]
    for f, c in champs.items():
        g = c["genome"]
        lines.append(f"| {f} | tf={g['tf']}m n={g['n']} thr={g['thr']:.2f} tp={g['tp']*100:.2f}% sl={g['sl']*100:.2f}% "
                     f"hold={g['hold']}m dir={g['dir']} lev=×{g['lev']} | {c['train']['eq']:.3f}, {c['train']['mdd']*100:.1f}% | "
                     f"{c['valid']['eq']:.3f}, {c['valid']['mdd']*100:.1f}%, {c['valid']['trades']} |")
    (out / "champions.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:])
