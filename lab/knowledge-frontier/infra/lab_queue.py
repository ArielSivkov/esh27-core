"""Experiment queue: infra/queue.yaml -> labrun runs, GPU items packed two per Kaggle T4x2 machine.

    python lab_queue.py status            # every item: pending / done (verdict) and its run id
    python lab_queue.py run [--max N] [--dry-run]

Each item in queue.yaml has id, hypothesis, success, success_expr (labrun syntax over s, rc, wall_s) and either
  cmd: [argv...]          a local command, run here as labrun run "q-<id>"
  kaggle_gpu: path        a Kaggle job script (relative to infra/) that prints "SUMMARY_JSON: {...}".
Pending GPU items are paired in queue order: one machine, item A on GPU 0 and item B on GPU 1 at the same time
(measured 2.003x throughput in run 20261130T020302Z), as one labrun run "q-<a>+<b>". Its criterion is item A's and
item B's pre-registered criteria joined with "and", each rewritten to read its own s["items"][id]; status shows each
item's own verdict. A lone GPU item runs by itself. Items run one after another (one Kaggle machine at a time).
An item with after: [ids] waits until each listed item has a run record whose own criterion PASSED.
An item is done once a run record with its name exists, whatever the verdict: failures are recorded, not retried,
unless the item says retry: true. Hypothesis and criterion are fixed by labrun before each command starts.
"""
import argparse, ast, base64, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(HERE, "..", "runs")
sys.path.insert(0, HERE)
import yaml  # noqa: E402
import labrun  # noqa: E402

QUEUE = os.environ.get("LAB_QUEUE", os.path.join(HERE, "queue.yaml"))


def load():
    items = (yaml.safe_load(open(QUEUE)) or {}).get("items") or []
    seen = set()
    for it in items:
        for k in ("id", "hypothesis", "success", "success_expr"):
            if not it.get(k):
                raise SystemExit(f"queue item {it.get('id', '?')}: missing {k}")
        if not str(it["id"]).replace("-", "").replace("_", "").isalnum() or it["id"] in seen:
            raise SystemExit(f"queue item id {it['id']!r}: use unique letters, digits, - and _")
        if ("cmd" in it) == ("kaggle_gpu" in it):
            raise SystemExit(f"queue item {it['id']}: give exactly one of cmd / kaggle_gpu")
        labrun.check_expr(it["success_expr"])  # refuse a bad criterion before anything runs
        seen.add(it["id"])
    return items


def records():
    out = {}
    for d in sorted(os.listdir(RUNS)) if os.path.isdir(RUNS) else []:
        try:
            m = json.load(open(os.path.join(RUNS, d, "manifest.json")))
        except (OSError, ValueError):
            continue
        name = m.get("name", "")
        if name.startswith("q-"):
            for iid in name[2:].split("+"):
                out[iid] = m
    return out


def rewrite(expr, iid):
    """Point a criterion's s / rc at s["items"][iid] so two items can share one run."""
    sub = ast.Subscript(value=ast.Subscript(value=ast.Name("s", ast.Load()), slice=ast.Constant("items"),
                                            ctx=ast.Load()), slice=ast.Constant(iid), ctx=ast.Load())

    class T(ast.NodeTransformer):
        def visit_Name(self, n):
            if n.id == "s":
                return sub
            if n.id == "rc":
                return ast.Call(func=ast.Attribute(value=sub, attr="get", ctx=ast.Load()),
                                args=[ast.Constant("rc")], keywords=[])
            return n
    return ast.unparse(T().visit(ast.parse(expr, mode="eval")))


PAIR = r'''
import base64, json, os, subprocess, time
jobs = json.loads(base64.b64decode("{jobs}").decode())
procs, t = {}, time.time()
for gpu, (iid, src) in enumerate(jobs):
    os.makedirs(iid, exist_ok=True)
    open(iid + "/job.py", "w").write(src)
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(gpu))
    procs[iid] = subprocess.Popen(["python", "job.py"], cwd=iid, env=env, stdout=open(iid + "/log.txt", "w"),
                                  stderr=subprocess.STDOUT)
items = {}
for iid, p in procs.items():
    rc = p.wait()
    log = open(iid + "/log.txt").read()
    d = {"rc": rc, "wall_s": round(time.time() - t, 1), "log_tail": log.strip().splitlines()[-8:]}
    for line in log.splitlines():
        if line.startswith("SUMMARY_JSON:"):
            try: d.update(json.loads(line[13:]))
            except Exception as e: d["summary_parse_error"] = str(e)
    items[iid] = d
print("SUMMARY_JSON: " + json.dumps({"items": items, "pair_wall_s": round(time.time() - t, 1)}))
'''


def labrun_cmd(name, hyp, success, expr, command, timeout=None):
    c = [sys.executable, os.path.join(HERE, "labrun.py"), "run", "--name", name, "--hypothesis", hyp,
         "--success", success, "--success-expr", expr]
    if timeout:
        c += ["--timeout", str(timeout)]
    return c + ["--"] + command


def passed(m, iid):
    """True when item iid's own pre-registered criterion passed in run record m."""
    s = m.get("summary") or {}
    if "+" in m.get("name", ""):
        s = (s.get("items") or {}).get(iid)
        if not s:
            return False
        it = {x["id"]: x for x in load()}.get(iid)
        return it is not None and labrun.evaluate(it["success_expr"], {"summary": s, "exit_code": s.get("rc"),
                                                                       "wall_s": m.get("wall_s")}) == "pass"
    return m.get("verdict") == "pass"


def plan(items, done):
    pend = [it for it in items if (it["id"] not in done or it.get("retry"))
            and all(a in done and passed(done[a], a) for a in it.get("after", []))]  # "after": deps must have PASSED
    steps, gpu = [], [it for it in pend if "kaggle_gpu" in it]
    for it in pend:
        if "cmd" in it:
            steps.append([it])
    for i in range(0, len(gpu), 2):
        steps.append(gpu[i:i + 2])
    return steps


def run_step(step, dry):
    if "cmd" in step[0]:
        it = step[0]
        cmd = labrun_cmd(f"q-{it['id']}", it["hypothesis"], it["success"], it["success_expr"],
                         [str(x) for x in it["cmd"]], it.get("timeout"))
    else:
        jobs = [(it["id"], open(os.path.join(HERE, it["kaggle_gpu"])).read()) for it in step]
        script = PAIR.replace("{jobs}", base64.b64encode(json.dumps(jobs).encode()).decode())
        tmp = tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, prefix="qpair-")
        tmp.write(script); tmp.close()
        ids = [it["id"] for it in step]
        slug = ("q-" + "-".join(ids))[:50].lower().replace("_", "-")
        hyp = " || ".join(f"[{it['id']}] {it['hypothesis']}" for it in step)
        suc = " || ".join(f"[{it['id']}] {it['success']}" for it in step)
        expr = " and ".join(f"({rewrite(it['success_expr'], it['id'])})" for it in step)
        timeout = max(int(it.get("timeout", 3600)) for it in step)
        cmd = labrun_cmd("q-" + "+".join(ids), hyp, suc, expr,
                         [sys.executable, os.path.join(HERE, "kaggle_run.py"), "run", "--slug", slug, "--script",
                          tmp.name, "--gpu", "--internet", "--timeout", str(timeout)], timeout + 600)
    print("queue:", " ".join(a if len(a) < 80 else a[:77] + "..." for a in cmd[2:]), flush=True)
    if dry:
        return 0
    return subprocess.run(cmd, cwd=HERE, env=dict(os.environ, LAB_QUEUE_ID="+".join(it["id"] for it in step))).returncode


def save_ledger():
    """Commit and push the Gemini cost ledger, so the monthly cap survives a lost container."""
    led = os.path.join(HERE, "..", "costs", "gemini_ledger.jsonl")
    if os.path.exists(led) and subprocess.run(["git", "status", "--porcelain", led], capture_output=True,
                                              text=True, cwd=HERE).stdout.strip():
        subprocess.run(["git", "add", led], cwd=HERE, check=True)
        msg = "costs: Gemini ledger after queue run (month est. $%s)" % __import__("gemini_run").month_spent()
        tr = labrun.trailer()
        subprocess.run(["git", "commit", "-q", "-m", msg + tr, "--", led], cwd=HERE)
        labrun.push("gemini ledger")


def status(items):
    done = records()
    for it in items:
        m = done.get(it["id"])
        if not m:
            print(f"pending  {it['id']}")
            continue
        s = m.get("summary") or {}
        if "+" in m.get("name", ""):
            s = (s.get("items") or {}).get(it["id"], {})
        v = labrun.evaluate(it["success_expr"], {"summary": s, "exit_code": s.get("rc", m.get("exit_code")),
                                                 "wall_s": m.get("wall_s")}) if s else "no summary"
        print(f"done     {it['id']}  verdict={v}  run={m.get('run_id')}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    r = sub.add_parser("run")
    r.add_argument("--max", type=int, default=0, help="stop after this many steps (0 = all)")
    r.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    items = load()
    if a.cmd == "status":
        return status(items)
    steps = plan(items, records())
    if not steps:
        print("queue: nothing pending")
    rcs = []
    for k, st in enumerate(steps):
        if a.max and k >= a.max:
            break
        rcs.append(run_step(st, a.dry_run))
    if not a.dry_run:
        save_ledger()
    return 0 if all(rc == 0 for rc in rcs) else 1


if __name__ == "__main__":
    sys.exit(main())
