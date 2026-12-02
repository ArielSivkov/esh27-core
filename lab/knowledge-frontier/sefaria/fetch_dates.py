"""Fetch compDate/era for every resolved book in A-COM / A-CIT. usage: fetch_dates.py WORKDIR"""
import sys, json, pandas as pd, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
W = sys.argv[1]
books = json.load(open(f"{W}/books.json")); titles = set(books)
df = pd.read_pickle(f"{W}/links.pkl")
TY = {"commentary", "super_commentary", "super commentary", "targum", "quotation", "quotation_auto", "quotation_auto_tanakh", "allusion"}
df = df[df.type.isin(TY)]
def res(n):
    if n in titles: return n
    p = n.split(", ")
    for i in range(len(p) - 1, 0, -1):
        q = ", ".join(p[:i])
        if q in titles: return q
names = pd.concat([df.t1, df.t2]).unique()
bs = sorted({b for b in map(res, names) if b})
print(len(bs), "books", flush=True)
def get(t):
    for _ in range(3):
        try:
            u = "https://www.sefaria.org/api/v2/raw/index/" + urllib.parse.quote(t.replace(" ", "_"))
            d = json.load(urllib.request.urlopen(u, timeout=30))
            return t, {"compDate": d.get("compDate"), "era": d.get("era")}
        except Exception: pass
    return t, None
with ThreadPoolExecutor(8) as ex: out = dict(ex.map(get, bs))
json.dump(out, open(f"{W}/dates.json", "w"))
print("dates ok", sum(v is not None and v["compDate"] is not None for v in out.values()), "of", len(out))
