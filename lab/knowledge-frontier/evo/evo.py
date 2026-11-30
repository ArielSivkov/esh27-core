"""Evolutionary search: Gemini proposes programs, a trusted checker scores them.

Target (Erdős problem #3, OEIS A003003): r_4(n) = the largest subset of {1..n} with no 4-term arithmetic progression.
A candidate is a Python function construct(n) -> list[int]. It runs in a sandbox (no network: unshare -n; empty
environment, so no key is visible; python -I; CPU, memory and time limits). The checker below, not the candidate,
decides what counts:
  valid     every returned set is a list of distinct ints in 1..n with no 4-term AP, for every n evaluated
  score     mean over the n <= 142 in EVAL_N of |set| / r_4(n) (exact values from the OEIS b-file in data/)
  matches   number of those n where |set| == r_4(n)
  beyond    sizes for n > 142, where OEIS has no value: these are lower bounds only, never claimed as new results
Metrics: valid candidates per estimated USD and per hour of wall time; GPU hours are 0 (all checking is CPU here).

    python evo.py --calls 20 [--model gemini-3.5-flash-lite] [--max-out 900] [--max-usd 0.30]
Stops at the first of: --calls, --max-usd (estimated, paid-tier list prices), HTTP 429 (quota), the monthly cap.
Writes $LAB_RUN_OUT/summary.json, candidates.jsonl (code, checker result) and best.py.
"""
import argparse, json, os, re, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "infra"))
import gemini_run  # noqa: E402

OUT = os.environ.get("LAB_RUN_OUT", ".")
KNOWN = {int(a): int(b) for a, b in (l.split() for l in open(os.path.join(HERE, "data", "b003003.txt"))
                                     if l.strip() and not l.startswith("#"))}
EVAL_N = [20, 40, 60, 80, 100, 120, 142, 200, 300]

SEED = '''def construct(n):
    # greedy: add x if it closes no 4-term AP with three chosen elements
    s, chosen = [], set()
    for x in range(1, n + 1):
        ok = True
        for d in range(1, (x - 1) // 3 + 1):
            if x - d in chosen and x - 2 * d in chosen and x - 3 * d in chosen:
                ok = False
                break
        if ok:
            s.append(x); chosen.add(x)
    return s
'''

RUNNER = r'''
import json, resource, sys
resource.setrlimit(resource.RLIMIT_AS, (512 << 20, 512 << 20))
resource.setrlimit(resource.RLIMIT_CPU, (20, 20))
resource.setrlimit(resource.RLIMIT_NPROC, (16, 16))
resource.setrlimit(resource.RLIMIT_FSIZE, (1 << 20, 1 << 20))
src = open(sys.argv[1]).read()
ns = {}
exec(compile(src, "candidate", "exec"), ns)
out = {}
for n in json.loads(sys.argv[2]):
    out[n] = [int(v) for v in ns["construct"](n)]
sys.stdout.write("RESULT:" + json.dumps(out))
'''


def has_4ap(s):
    st = set(s)
    srt = sorted(st)
    for i, a in enumerate(srt):
        for b in srt[i + 1:]:
            d = b - a
            if a + 2 * d in st and a + 3 * d in st:
                return True
    return False


def check(result, ns):
    sizes = {}
    for n in ns:
        s = result.get(str(n))
        if not isinstance(s, list):
            return False, f"no output for n={n}", sizes
        if len(set(s)) != len(s) or any((not isinstance(v, int)) or v < 1 or v > n for v in s):
            return False, f"not distinct ints in 1..{n}", sizes
        if has_4ap(s):
            return False, f"contains a 4-term AP at n={n}", sizes
        sizes[n] = len(s)
    return True, "ok", sizes


NOBODY = 65534


def run_candidate(code):
    """Sandbox: no network (unshare -n), unprivileged uid/gid 65534 (cannot read root's /proc/*/environ or write the
    repository), no new privileges, empty environment, CPU/memory/process/file-size limits, own process group
    killed afterwards. The checker in this (trusted) process re-validates whatever the candidate prints."""
    with tempfile.TemporaryDirectory() as d:
        os.chmod(d, 0o755)
        for name, text in (("c.py", code), ("r.py", RUNNER)):
            open(os.path.join(d, name), "w").write(text)
            os.chmod(os.path.join(d, name), 0o444)
        cmd = ["unshare", "-n", "setpriv", f"--reuid={NOBODY}", f"--regid={NOBODY}", "--clear-groups",
               "--no-new-privs", sys.executable, "-I", "r.py", "c.py", json.dumps(EVAL_N)]
        p = subprocess.Popen(cmd, cwd=d, env={"PATH": "/usr/bin:/bin", "HOME": "/nonexistent"},
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
        try:
            out, err = p.communicate(timeout=40)
        except subprocess.TimeoutExpired:
            out, err = None, None
        finally:
            try:
                os.killpg(p.pid, 9)
            except ProcessLookupError:
                pass
        if out is None:
            return None, "timeout"
        p.stdout, p.stderr = out, err
        m = p.stdout.rfind("RESULT:")
        if p.returncode != 0 or m < 0:
            last = (p.stderr.strip().splitlines() or ["no result"])[-1]
            return None, re.sub(r"[^A-Za-z0-9 _.:()'=<>,-]", "?", last.split(":")[0])[:60]  # error type only
        try:
            return json.loads(p.stdout[m + 7:]), None
        except ValueError:
            return None, "unparseable output"


def evaluate(code):
    res, err = run_candidate(code)
    if res is None:
        return {"valid": False, "reason": err}
    ok, why, sizes = check(res, EVAL_N)
    if not ok:
        return {"valid": False, "reason": why}
    known = [n for n in EVAL_N if n in KNOWN]
    return {"valid": True, "reason": "ok", "sizes": sizes,
            "score": round(sum(sizes[n] / KNOWN[n] for n in known) / len(known), 4),
            "matches": sum(sizes[n] == KNOWN[n] for n in known),
            "beyond": {n: sizes[n] for n in EVAL_N if n not in KNOWN}}


def prompt_for(parents, failures=()):
    known = ", ".join(f"r_4({n})={KNOWN[n]}" for n in EVAL_N if n in KNOWN)
    shown = "\n\n".join(f"# score {p['score']} (matches {p['matches']}/7), sizes {p['sizes']}\n{p['code']}"
                        for p in parents)
    return ("Write a better Python function construct(n) that returns a large subset of {1..n} containing NO "
            "4-term arithmetic progression (a, a+d, a+2d, a+3d with d>0). Score = average |set| / best known size. "
            f"Best known sizes: {known}. Use only the standard library, no input/output, run in well under a "
            "second per n up to 300. Ideas: base-k digit restrictions, greedy with a clever order, local search "
            "seeded by structured sets, combining blocks.\n\nCurrent programs:\n\n" + shown +
            ("\n\nRecent attempts the checker REJECTED (avoid these mistakes): " + "; ".join(failures) if failures else "") +
            "\n\nReply with ONE python code block that defines construct(n). No explanation.")


def extract(text):
    m = re.findall(r"```(?:python)?\s*\n(.*?)```", text, re.S)
    code = (m[-1] if m else text).strip()
    return code if "def construct" in code else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--calls", type=int, default=20)
    ap.add_argument("--model", default=gemini_run.DEFAULT_MODEL)
    ap.add_argument("--max-out", type=int, default=900)
    ap.add_argument("--max-usd", type=float, default=0.30)
    ap.add_argument("--keep", type=int, default=3)
    ap.add_argument("--feedback", action="store_true", help="tell the model why recent candidates were rejected")
    a = ap.parse_args()
    os.environ.setdefault("GEMINI_CALLER", "evo")
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    seed = {"code": SEED, "gen": 0, **evaluate(SEED)}
    pop, cands, spent, stop = [seed], [], 0.0, "calls"
    calls = http_errors = 0
    for i in range(a.calls):
        parents = sorted([p for p in pop if p["valid"]], key=lambda p: -p["score"])[:2]
        fails = [c["reason"] for c in cands[-4:] if not c["valid"]] if a.feedback else []
        r = gemini_run.generate(a.model, prompt_for(parents, fails), a.max_out, keep_text=True, temperature=1.0)
        if r.get("status") in ("refused_budget", "refused_monthly_cap"):
            stop = r["status"]; break
        calls += 1
        spent += r.get("est_cost_usd_paid_tier") or 0
        if r.get("http") == 429:
            stop = "quota_429"; break
        if r.get("http") != 200:
            http_errors += 1
            cands.append({"gen": i + 1, "valid": False, "reason": f"http {r.get('http')}", "tokens": None})
            if http_errors >= 3:
                stop = "http_errors"; break
            continue
        code = extract(r.get("text_full", ""))
        c = {"gen": i + 1, "tokens": r.get("tokens"), "finish": r.get("finish_reason"), "code": code}
        c.update(evaluate(code) if code else {"valid": False, "reason": "no construct() in reply"})
        cands.append(c)
        print(f"gen {i+1}: valid={c['valid']} score={c.get('score')} matches={c.get('matches')} ({c['reason']})",
              flush=True)
        if c["valid"]:
            pop = sorted(pop + [c], key=lambda p: -p["score"])[:a.keep]
        if spent >= a.max_usd:
            stop = "max_usd"; break
    wall_h = (time.time() - t0) / 3600
    valid = [c for c in cands if c["valid"]]
    sig = lambda c: json.dumps(c.get("sizes"), sort_keys=True)
    distinct = {sig(c) for c in valid} - {sig(seed)}  # size profiles different from the seed's
    best = max(pop, key=lambda p: p["score"])
    with open(os.path.join(OUT, "candidates.jsonl"), "w") as f:
        for c in cands:
            f.write(json.dumps(c) + "\n")
    open(os.path.join(OUT, "best.py"), "w").write(best["code"])
    s = {"target": "Erdos #3 / A003003 r_4(n)", "model": a.model, "eval_n": EVAL_N, "calls": calls,
         "candidates": len(cands), "valid": len(valid), "distinct_valid_not_seed": len(distinct), "stop": stop,
         "feedback": a.feedback, "guard_overrides": {k: os.environ[k] for k in os.environ if k.startswith("GEMINI_")
                                                     and k != "GEMINI_API_KEY"},
         "invalid_reasons": sorted({c["reason"] for c in cands if not c["valid"]})[:10],
         "seed": {k: seed.get(k) for k in ("score", "matches", "sizes")},
         "best": {k: best.get(k) for k in ("gen", "score", "matches", "sizes", "beyond")},
         "improved_on_seed": best["score"] > seed["score"],
         "est_usd_paid_tier": round(spent, 6), "price_source": "unverified-from-memory (unknown model: max price)",
         "wall_h": round(wall_h, 4), "gpu_h": 0.0,
         "distinct_valid_per_usd": round(len(distinct) / spent, 1) if spent else None,
         "distinct_valid_per_hour": round(len(distinct) / wall_h, 1) if wall_h else None,
         "month_spent_usd": gemini_run.month_spent()}
    s["headline"] = (f"{len(valid)}/{len(cands)} valid ({len(distinct)} distinct, not seed); best score {best['score']} (seed {seed['score']}), "
                     f"matches {best['matches']}/7; est ${s['est_usd_paid_tier']}; stop={stop}")
    json.dump(s, open(os.path.join(OUT, "summary.json"), "w"), indent=1)
    print(json.dumps(s)[:1500])
    return 0


if __name__ == "__main__":
    sys.exit(main())
