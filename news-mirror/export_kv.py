#!/usr/bin/env python3
"""Thrifty 27news KV export: 1 list pass over prefix "art:" + bulk reads (100 keys per request) + index:map.

Read budget: one KV read per key (~175 articles x up to 6 langs ≈ 1,000) + 1 for index:map.
The free plan allows 100,000 reads/day; 27news itself uses ~5,000. Run at most once a day.

Auth: the token comes ONLY from the environment (CF_API_TOKEN, a GitHub Actions secret with
"Workers KV Storage: Read" on this account). It is never written to disk or printed.
Usage: CF_API_TOKEN=... python3 export_kv.py export.json [--max-reads 1500]
"""
import argparse, json, os, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone

ACCOUNT = os.environ.get("CF_ACCOUNT_ID", "24237d9868ac0320442397c1001076ea")
NS = os.environ.get("CF_KV_NAMESPACE", "c312b1d311d743769f42538a780844b3")
API = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT}/storage/kv/namespaces/{NS}"

def call(method, path, body=None, query=""):
    tok = os.environ.get("CF_API_TOKEN")
    if not tok: sys.exit("CF_API_TOKEN is not set")
    req = urllib.request.Request(API + path + query, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")[:500]
        if e.code == 429 or "10048" in msg:  # daily read quota exhausted: stop, never retry-loop
            sys.exit(f"KV quota exhausted (HTTP {e.code}); not retrying. {msg}")
        raise SystemExit(f"HTTP {e.code} {method} {path}: {msg}")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--max-reads", type=int, default=1500)
    a = ap.parse_args()
    keys, cursor = [], ""
    while True:  # list ops are a separate quota (1,000/day); 1 call per 1,000 keys
        r = call("GET", "/keys", query="?prefix=art%3A&limit=1000" + (f"&cursor={cursor}" if cursor else ""))
        keys += [k["name"] for k in r["result"]]
        cursor = (r.get("result_info") or {}).get("cursor") or ""
        if not cursor: break
    keys = sorted(set(k for k in keys if k.startswith("art:")))  # never pending: (unapproved sensitive drafts)
    if len(keys) + 1 > a.max_reads:
        sys.exit(f"{len(keys)} keys > --max-reads {a.max_reads}; refusing to spend the read quota")
    docs = {}
    for i in range(0, len(keys), 100):
        r = call("POST", "/bulk/get", {"keys": keys[i:i + 100], "type": "json"})
        docs.update((r.get("result") or {}).get("values") or {})
        time.sleep(0.2)
    m = call("POST", "/bulk/get", {"keys": ["index:map"], "type": "json"})
    kvmap = ((m.get("result") or {}).get("values") or {}).get("index:map")
    out = {"exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "reads": len(keys) + 1,
           "keys": len(keys), "map": {"updated": (kvmap or {}).get("updated"), "langs": (kvmap or {}).get("langs")}, "docs": docs}
    with open(a.out, "w", encoding="utf-8") as f: json.dump(out, f, ensure_ascii=False)
    print(json.dumps({"keys": len(keys), "docs": len(docs), "reads": out["reads"], "index_map_langs": out["map"]["langs"]}))

if __name__ == "__main__": main()
