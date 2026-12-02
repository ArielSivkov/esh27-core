import urllib.request, json, numpy as np, pandas as pd, time
def get(u, tries=3):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent":"Mozilla/5.0"}), timeout=40).read()
        except Exception as e:
            err = e; time.sleep(3)
    print("FETCHFAIL", u[:60], str(err)[:60]); return None
EQ = {"SPX":"^GSPC","NDX":"^IXIC","DJI":"^DJI","FTSE":"^FTSE","DAX":"^GDAXI","CAC":"^FCHI","N225":"^N225","HSI":"^HSI","SSE":"000001.SS","BSE":"^BSESN","BVSP":"^BVSP","TA125":"^TA125.TA","KOSPI":"^KS11","ASX":"^AXJO"}
OT = {"EURUSD":"EURUSD=X","USDJPY":"JPY=X","GBPUSD":"GBPUSD=X","GOLD":"GC=F","WTI":"CL=F","COPPER":"HG=F","NATGAS":"NG=F","BTC":"BTC-USD","ETH":"ETH-USD","TNX":"^TNX"}
P = {}
for k, s in {**EQ, **OT, "VIX":"^VIX"}.items():
    b = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1=0&period2={int(time.time())}&interval=1d")
    if not b: continue
    try:
        r = json.loads(b)["chart"]["result"][0]
        ts = pd.to_datetime(r["timestamp"], unit="s").normalize()
        c = pd.Series(r["indicators"]["quote"][0]["close"], index=ts).dropna()
        c = c[~c.index.duplicated()]
        P[k] = c; print("LOADED", k, len(c), str(c.index[0].date()), str(c.index[-1].date()))
    except Exception as e: print("PARSEFAIL", k, str(e)[:60])
fg = None
b = get("https://api.alternative.me/fng/?limit=0&format=json")
if b:
    d = json.loads(b)["data"]
    fg = pd.Series({pd.Timestamp(int(x["timestamp"]), unit="s").normalize(): float(x["value"]) for x in d}).sort_index()
    print("LOADED FNG", len(fg), str(fg.index[0].date()))
def lr(s):
    r = np.log(s).diff().dropna(); return r[r.abs() < 0.5]
def ac(x, k=1):
    x = np.asarray(x); x = x - x.mean(); return float((x[:-k]*x[k:]).sum()/(x*x).sum())
def meas(r):
    sd = r.std(); a = np.abs(r.values)
    nx = np.r_[r.values[:-1]] ; ny = a[1:]
    lev = float(np.corrcoef(nx, ny)[0,1])
    nxt = r.shift(-1)
    dn = nxt[r < -2*sd].dropna(); up = nxt[r > 2*sd].dropna()
    mon = r[r.index.dayofweek == 0]
    return {"n": int(len(r)), "K": float(r.kurt()), "S": float(r.skew()), "AC1": ac(r.values), "ACV": ac(a),
            "LEV": lev, "REB": float(dn.mean()-up.mean()) if len(dn) > 5 and len(up) > 5 else None, "ndn": int(len(dn)), "nup": int(len(up)),
            "MON": float(mon.mean()/sd)}
R = {k: lr(v) for k, v in P.items() if k != "VIX"}
res = {}
for k, r in R.items():
    if len(r) < 1000: continue
    h = len(r)//2
    res[k] = {"all": meas(r), "h1": meas(r.iloc[:h]), "h2": meas(r.iloc[h:]), "grp": "EQ" if k in EQ else "OT"}
    print("CELL:" + json.dumps({"asset": k, **res[k]}))
def rate(key, f, grp=None):
    ks = [k for k in res if grp is None or res[k]["grp"] == grp]
    out = {}
    for part in ("all", "h1", "h2"):
        v = [res[k][part][key] for k in ks if res[k][part][key] is not None]
        out[part] = [int(sum(f(x) for x in v)), len(v)]
    return out
S = {"HM1": rate("ACV", lambda x: x > .10), "HM2": rate("K", lambda x: x > 3), "HM3": rate("LEV", lambda x: x < 0, "EQ"), "HM5": rate("REB", lambda x: x > 0, "EQ")}
# HM4
eq = pd.DataFrame({k: R[k] for k in EQ if k in R})
eq = eq.dropna(thresh=max(6, len(eq.columns)//2+1), axis=0) if len(eq) else eq
vix = P.get("VIX")
def mpc(df):
    if len(df) < 60: return None
    c = df.corr().values; return float(c[np.triu_indices_from(c, 1)].mean())
if vix is not None and len(eq.columns) >= 6:
    df = eq.join(vix.rename("VIX"), how="inner").dropna()  # aligned dates, all indices present
    h = len(df)//2
    def hm4(d):
        q90 = d["VIX"].quantile(.9); med = d["VIX"].median()
        hi = mpc(d[d["VIX"] >= q90].drop(columns="VIX")); lo = mpc(d[d["VIX"] <= med].drop(columns="VIX"))
        return {"hi": hi, "lo": lo, "diff": None if hi is None or lo is None else hi-lo, "n": int(len(d))}
    S["HM4"] = {"all": hm4(df), "h1": hm4(df.iloc[:h]), "h2": hm4(df.iloc[h:])}
# HM6
if fg is not None and "SPX" in P:
    spx = P["SPX"]
    f30 = np.log(spx.shift(-21)/spx)  # 21 trading days ~ 30 calendar
    d = pd.concat([fg.rename("fg"), f30.rename("f")], axis=1).dropna()
    def hm6(d, B=500, seed=29):
        lo = d[d.fg <= 25].f.values; hi = d[d.fg >= 75].f.values
        if len(lo) < 20 or len(hi) < 20: return {"nlo": len(lo), "nhi": len(hi)}
        rng = np.random.default_rng(seed); diffs = []
        # block bootstrap by 30-day blocks of dates
        d2 = d.copy(); d2["blk"] = (np.arange(len(d2))//30)
        blks = [g for _, g in d2.groupby("blk")]
        for _ in range(B):
            idx = rng.integers(0, len(blks), len(blks)); s = pd.concat([blks[i] for i in idx])
            a = s[s.fg <= 25].f; b = s[s.fg >= 75].f
            if len(a) > 5 and len(b) > 5: diffs.append(a.mean()-b.mean())
        return {"nlo": int(len(lo)), "nhi": int(len(hi)), "diff": float(lo.mean()-hi.mean()), "ci": [float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))], "span": [str(d.index[0].date()), str(d.index[-1].date())]}
    h = len(d)//2
    S["HM6"] = {"all": hm6(d), "h1": hm6(d.iloc[:h]), "h2": hm6(d.iloc[h:])}
print("SUMMARY_JSON:" + json.dumps({"S": S, "n_assets": len(res)}))
