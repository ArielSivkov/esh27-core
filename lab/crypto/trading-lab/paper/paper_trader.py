"""ESH27 paper trading — 4-week forward test (paper money only, no exchange, no keys).

Strategies were frozen on 2026-11-30, before seeing the forward data. Every run recomputes the whole
forward period from FORWARD_START on BTC/USD 1-minute bars (Kaggle: mczielinski/bitcoin-historical-data,
Bitstamp, updated daily), so the run is idempotent: same data -> same result.

  python3 -I paper_trader.py <btcusd_1-min_data.csv> <out_dir>

Bots (each starts with 10,000 virtual USD):
  sniper      : 1-min mean-reversion scalper, long AND short. z-score vs 60-min mean; enter at |z|>2.5,
                take-profit 0.30%, stop 0.20%, max hold 30 min. Doesn't care about market direction.
  sniper_mk   : same signals, but maker fees (0.02%) instead of taker (0.10%) -> shows how fees decide scalping.
  breakout    : 15-min range breakout, long and short, stop at range edge, target 2x risk, max hold 4h.
  kamikaze_x5 : the sniper at 5x leverage. Liquidated (equity -> 0) if it ever loses everything.
  trend_4h    : backtest v1 pick for BTC 4h (time-series momentum, lookback 250 x 4h bars), long/flat.
  buy_hold    : benchmark.
  kamikaze_x20/x50/x100 : added 30.11 — the sniper at 20x/50x/100x.
  evo_zrev/evo_brk/evo_mom : champions of the evolution lab, gen 2 (frozen 30.11, futures fee 0.05%).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

FORWARD_START = pd.Timestamp("2026-11-28", tz="UTC")
FORWARD_END = pd.Timestamp("2026-12-28", tz="UTC")
CAPITAL = 10_000.0
TAKER, MAKER, SLIP = 0.0010, 0.0002, 0.0001


def load(path, since):
    keep = []
    since_s = int(since.timestamp())
    for ch in pd.read_csv(path, usecols=["Timestamp", "Open", "High", "Low", "Close"], chunksize=1_000_000):
        ch = ch[ch["Timestamp"] >= since_s]
        if len(ch):
            keep.append(ch)
    d = pd.concat(keep)
    d.index = pd.to_datetime(d["Timestamp"], unit="s", utc=True)
    d = d[~d.index.duplicated()].sort_index()
    return d[["Open", "High", "Low", "Close"]].astype(float)


def scalper(df, fee, lev=1.0, name="sniper"):
    c, h, l = df["Close"].values, df["High"].values, df["Low"].values
    mu = df["Close"].rolling(60).mean().values
    sd = df["Close"].rolling(60).std().values
    eq, pos, entry, t_in, trades, curve = CAPITAL, 0, 0.0, 0, [], []
    tp, sl, maxh = 0.003, 0.002, 30
    dead = False
    for i in range(len(c)):
        if dead:
            curve.append(0.0)
            continue
        if pos != 0:
            up, dn = (h[i] / entry - 1), (l[i] / entry - 1)
            ret = None
            if pos == 1:
                if dn <= -sl:
                    ret = -sl
                elif up >= tp:
                    ret = tp
            else:
                if up >= sl:
                    ret = -sl
                elif -dn >= tp:
                    ret = tp
            if ret is None and i - t_in >= maxh:
                ret = pos * (c[i] / entry - 1)
            if ret is not None:
                pnl = eq * lev * (ret - 2 * (fee + SLIP))
                eq += pnl
                trades.append({"t": str(df.index[i]), "side": "long" if pos == 1 else "short", "ret": round(ret, 5), "pnl": round(pnl, 2)})
                pos = 0
                if eq <= 0:
                    eq, dead = 0.0, True
        if pos == 0 and not dead and not np.isnan(sd[i]) and sd[i] > 0 and i + 1 < len(c):
            z = (c[i] - mu[i]) / sd[i]
            if z > 2.5:
                pos, entry, t_in = -1, c[i], i
            elif z < -2.5:
                pos, entry, t_in = 1, c[i], i
        curve.append(eq)
    return pd.Series(curve, index=df.index), trades


def breakout(df, fee):
    b15 = df.resample("15min").agg({"High": "max", "Low": "min", "Close": "last"}).dropna()
    hi, lo = b15["High"].shift(1), b15["Low"].shift(1)
    c, h, l = df["Close"].values, df["High"].values, df["Low"].values
    idx = df.index
    rng_hi = hi.reindex(idx, method="ffill").values
    rng_lo = lo.reindex(idx, method="ffill").values
    eq, pos, entry, stop, target, t_in, trades, curve = CAPITAL, 0, 0, 0, 0, 0, [], []
    for i in range(len(c)):
        if pos != 0:
            hit = None
            if pos == 1:
                if l[i] <= stop:
                    hit = stop
                elif h[i] >= target:
                    hit = target
            else:
                if h[i] >= stop:
                    hit = stop
                elif l[i] <= target:
                    hit = target
            if hit is None and i - t_in >= 240:
                hit = c[i]
            if hit is not None:
                ret = pos * (hit / entry - 1)
                pnl = eq * (ret - 2 * (fee + SLIP))
                eq += pnl
                trades.append({"t": str(idx[i]), "side": "long" if pos == 1 else "short", "ret": round(ret, 5), "pnl": round(pnl, 2)})
                pos = 0
        if pos == 0 and not np.isnan(rng_hi[i]):
            if c[i] > rng_hi[i]:
                risk = c[i] - rng_lo[i]
                if risk > 0:
                    pos, entry, stop, target, t_in = 1, c[i], rng_lo[i], c[i] + 2 * risk, i
            elif c[i] < rng_lo[i]:
                risk = rng_hi[i] - c[i]
                if risk > 0:
                    pos, entry, stop, target, t_in = -1, c[i], rng_hi[i], c[i] - 2 * risk, i
        curve.append(eq)
    return pd.Series(curve, index=idx), trades


def trend_4h(df_full, df, fee):
    b4 = df_full["Close"].resample("4h").last().dropna()
    sig = (b4 / b4.shift(250) - 1 > 0).astype(float).shift(1)  # decided at close, held next bar
    sig = sig[sig.index >= df.index[0].floor("4h")]
    r = b4.pct_change().reindex(sig.index).fillna(0)
    trades = sig.diff().abs().fillna(sig.iloc[0] if len(sig) else 0)
    eq = CAPITAL * (1 + sig * r - trades * (TAKER + SLIP)).cumprod()
    return eq.reindex(df.index, method="ffill").fillna(CAPITAL), int(trades.sum())


def evo_bots(df_full, df):
    """Champions of evolution gen2 (frozen 30.11). Same engine as evolve.py; equity read at each day's close."""
    import importlib.util
    here = Path(__file__).resolve().parent.parent / "evolution"
    spec = importlib.util.spec_from_file_location("evolve", here / "evolve.py")
    ev = importlib.util.module_from_spec(spec); spec.loader.exec_module(ev)
    champs = json.loads((here / "gen2" / "champions.json").read_text())["champions"]
    out = {}
    for fam, c in champs.items():
        g = c["genome"]
        warm = df_full[df_full.index >= df.index[0] - pd.Timedelta(days=3)]
        daily, last = {}, None
        for day_end in pd.date_range(df.index[0].normalize() + pd.Timedelta(days=1), df.index[-1].normalize() + pd.Timedelta(days=1), freq="1D"):
            part = warm[warm.index < day_end]
            d = ev.bars(part, g["tf"])
            sig = ev.signals(d, g)
            sig[d.index < df.index[0]] = 0                     # no trades before the forward start
            eq, mdd, ntr, wins = ev.simulate(d["Open"].values, d["High"].values, d["Low"].values, d["Close"].values,
                                              sig, g["tp"], g["sl"], max(1, int(g["hold"] / g["tf"])), g["lev"], ev.FEE + ev.SLIP)
            last = (eq, mdd, ntr, wins)
            daily[str((day_end - pd.Timedelta(days=1)).date())] = round(CAPITAL * eq, 2)
        eq, mdd, ntr, wins = last
        out["evo_" + fam] = {"equity": round(CAPITAL * eq, 2), "return_pct": round((eq - 1) * 100, 2),
                             "max_dd_pct": round(-mdd * 100, 2), "trades": int(ntr),
                             "win_rate_pct": round(100 * wins / ntr, 1) if ntr else None, "daily_equity": daily,
                             "genome": g}
    return out


def stats(curve, trades=None):
    daily = curve.resample("1D").last().dropna()
    dd = float((curve / curve.cummax() - 1).min()) if len(curve) else 0.0
    out = {"equity": round(float(curve.iloc[-1]), 2), "return_pct": round((curve.iloc[-1] / CAPITAL - 1) * 100, 2),
           "max_dd_pct": round(dd * 100, 2), "daily_equity": {str(k.date()): round(float(v), 2) for k, v in daily.items()}}
    if isinstance(trades, list):
        wins = sum(1 for t in trades if t["pnl"] > 0)
        out.update({"trades": len(trades), "win_rate_pct": round(100 * wins / len(trades), 1) if trades else None,
                    "longs": sum(1 for t in trades if t["side"] == "long"), "shorts": sum(1 for t in trades if t["side"] == "short")})
    elif trades is not None:
        out["trades"] = trades
    return out


def main(csv, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    full = load(csv, FORWARD_START - pd.Timedelta(days=60))       # 60-day warm-up for indicators only
    df = full[(full.index >= FORWARD_START) & (full.index < FORWARD_END)]
    if df.empty:
        print("no forward data yet")
        return
    bots = {}
    s, t = scalper(df, TAKER);                bots["sniper"] = stats(s, t)
    s, t = scalper(df, MAKER);                bots["sniper_mk"] = stats(s, t)
    s, t = breakout(df, TAKER);               bots["breakout"] = stats(s, t)
    s, t = scalper(df, TAKER, lev=5.0);       bots["kamikaze_x5"] = stats(s, t)
    for L in (20, 50, 100):                    # added 30.11 at Ariel's request: "x5 is still cute"
        s, t = scalper(df, TAKER, lev=float(L)); bots[f"kamikaze_x{L}"] = stats(s, t)
    s, n = trend_4h(full, df, TAKER);         bots["trend_4h"] = stats(s, n)
    bots.update(evo_bots(full, df))
    bh = CAPITAL * df["Close"] / df["Close"].iloc[0] * (1 - TAKER - SLIP)
    bots["buy_hold"] = stats(bh, 1)
    state = {"forward_start": str(FORWARD_START.date()), "forward_end": str(FORWARD_END.date()),
             "data_until": str(df.index[-1]), "minutes": len(df),
             "btc_first": float(df["Close"].iloc[0]), "btc_last": float(df["Close"].iloc[-1]), "bots": bots}
    (out / "state.json").write_text(json.dumps(state, indent=1))
    lines = [f"# מסחר מדומה: מצב ({state['data_until'][:16]} UTC)", "",
             f"ביטקוין: {state['btc_first']:,.0f} → {state['btc_last']:,.0f} · דקות בנתונים: {len(df):,}", "",
             "| רובוט | הון | תשואה % | ירידה מקס' % | עסקאות | הצלחה % |", "|---|---|---|---|---|---|"]
    for k, v in bots.items():
        lines.append(f"| {k} | {v['equity']:,.0f} | {v['return_pct']:+.2f} | {v['max_dd_pct']:.2f} | {v.get('trades', '-')} | {v.get('win_rate_pct', '-') or '-'} |")
    (out / "daily.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
