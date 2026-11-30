"""Compare the SEAL runs with frozen set v1 and v2 (queue items seal-v1 / seal-v2, one paired Kaggle run).
Reads the newest run record named q-seal-v1+seal-v2 and writes $LAB_RUN_OUT/summary.json."""
import glob, json, os
LAB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get("LAB_RUN_OUT", ".")
recs = sorted(glob.glob(os.path.join(LAB, "runs", "*-q-seal-v1-seal-v2-*", "manifest.json")))
m = json.load(open(recs[-1]))
it = (m.get("summary") or {}).get("items", {})
a, b = it.get("seal-v1", {}), it.get("seal-v2", {})
s = {"run": m["run_id"], "rounds": [a.get("rounds"), b.get("rounds")],
     "promoted_v1": a.get("promoted"), "promoted_v2": b.get("promoted"),
     "same_promotions": a.get("promoted") == b.get("promoted") and a.get("promoted") is not None,
     "euler_v1": a.get("euler"), "euler_v2": b.get("euler"),
     "euler_delta": [round(y - x, 3) for x, y in zip(a.get("euler") or [], b.get("euler") or [])],
     "max_abs_euler_delta": max([abs(round(y - x, 3)) for x, y in zip(a.get("euler") or [], b.get("euler") or [])] or [None]),
     "mean_v1": [h["test"]["mean"] for h in a.get("history", [])],
     "mean_v2": [h["test"]["mean"] for h in b.get("history", [])],
     "control_v1": [h.get("control") for h in a.get("history", [])],
     "control_v2": [h.get("control") for h in b.get("history", [])]}
s["headline"] = (f"promotions same={s['same_promotions']} ({s['promoted_v1']} vs {s['promoted_v2']}); euler v1 "
                 f"{s['euler_v1']} vs v2 {s['euler_v2']}")
os.makedirs(OUT, exist_ok=True)
json.dump(s, open(os.path.join(OUT, "summary.json"), "w"), indent=1)
print(json.dumps(s))
