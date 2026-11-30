"""Gemini vs Claude on 50 items with a computational answer key (SEAL frozen test set: mul, betti, euler, gcd).

Claude's answers are fixed beforehand in claude_answers.json. Gemini answers each item once (temperature 0).
The key from seal/frozen_sets_sci.json, not any model, decides what is correct. Writes $LAB_RUN_OUT/summary.json.
"""
import json, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "infra"))
import gemini_run  # noqa: E402

OUT = os.environ.get("LAB_RUN_OUT", ".")
MODEL = os.environ.get("MODEL", gemini_run.DEFAULT_MODEL)
MAX_OUT = int(os.environ.get("TAGCMP_MAX_OUT", "16"))
items = json.load(open(os.path.join(HERE, "items.json")))
key = {}
test = json.load(open(os.path.join(HERE, "..", "..", "seal", "frozen_sets_sci.json")))["test"]
for it in items:
    task, i = it["id"].rsplit("-", 1)
    key[it["id"]] = [int(v) for v in test[task][int(i)][1]]
claude = json.load(open(os.path.join(HERE, "claude_answers.json")))


def nums(text, k):
    return [int(v) for v in re.findall(r"-?\d+", text or "")][:k]


os.environ.setdefault("GEMINI_CALLER", "tagcmp")
rows, usd, t0, stop = [], 0.0, time.time(), None
for it in items:
    k = len(key[it["id"]])
    r = gemini_run.generate(MODEL, it["prompt"], MAX_OUT)
    if r.get("status") in ("refused_budget", "refused_monthly_cap") or r.get("http") == 429:
        stop = r.get("status") if r.get("http") != 429 else "quota_429"
        break
    usd += r.get("est_cost_usd_paid_tier") or 0
    g = nums(r.get("text"), k)
    c = nums(claude.get(it["id"]), k)
    rows.append({"id": it["id"], "task": it["task"], "key": key[it["id"]], "gemini": g, "claude": c,
                 "gemini_ok": g == key[it["id"]], "claude_ok": c == key[it["id"]], "http": r.get("http"),
                 "tokens": r.get("tokens"), "finish": r.get("finish_reason"), "unparsed": len(g) != k})
wall = time.time() - t0
json.dump(rows, open(os.path.join(OUT, "rows.json"), "w"), indent=0)
by = {}
for t in ("mul", "betti", "euler", "gcd"):
    rr = [x for x in rows if x["task"] == t]
    by[t] = {"n": len(rr), "gemini": sum(x["gemini_ok"] for x in rr), "claude": sum(x["claude_ok"] for x in rr)}
n = len(rows)
g_ok, c_ok = sum(x["gemini_ok"] for x in rows), sum(x["claude_ok"] for x in rows)
nm = [x for x in rows if x["task"] != "mul"]
s = {"model": MODEL, "n": n, "stop": stop, "gemini_acc": round(g_ok / n, 3) if n else None,
     "claude_acc": round(c_ok / n, 3) if n else None,
     "gemini_acc_no_mul": round(sum(x["gemini_ok"] for x in nm) / len(nm), 3) if nm else None,
     "claude_acc_no_mul": round(sum(x["claude_ok"] for x in nm) / len(nm), 3) if nm else None,
     "by_task": by, "gemini_wrong": [x["id"] for x in rows if not x["gemini_ok"]],
     "claude_wrong": [x["id"] for x in rows if not x["claude_ok"]],
     "est_usd_paid_tier": round(usd, 6), "price_source": "unverified (unknown model: max price)",
     "wall_s": round(wall, 1), "max_out": MAX_OUT, "n_unparsed": sum(x["unparsed"] for x in rows),
     "n_max_tokens": sum(x.get("finish") == "MAX_TOKENS" for x in rows), "claude_mul_contaminated": True}
s["headline"] = (f"Gemini {g_ok}/{n}, Claude {c_ok}/{n} (no-mul: Gemini {s['gemini_acc_no_mul']}, Claude "
                 f"{s['claude_acc_no_mul']}); est ${s['est_usd_paid_tier']}")
json.dump(s, open(os.path.join(OUT, "summary.json"), "w"), indent=1)
print(json.dumps(s))
