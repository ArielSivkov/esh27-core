"""Stateless Kaggle job tick (survives container restarts): collect finished logs, push pending jobs within capacity (5 CPU / 2 GPU).
Usage: python3 tick.py   Prints one compact status line per class."""
import json, os, sys, time
D = os.path.dirname(os.path.abspath(__file__)); os.chdir(D); sys.path.insert(0, D)
import kaggle_run as K
CPU = [f"mirror_{m}_{r}" for r in ("A29","B29","A41") for m in ("s17","q15","q05","s360","s135")]
GPU = [f"add_{k}_{kd}_{s}" for s in ("A29","A41") for k in ("s17","q15","q05","s360","s135") for kd in ("base","inst")]
slug = lambda n: n.replace("_", "-")
def status(n):
    c, s = K.call("GetKernelSessionStatus", {"userName": K.USER, "kernelSlug": slug(n)})
    if c == 429 or c >= 500: return "UNKNOWN"
    if c != 200 or s.get("error"): return "NONE"
    return s.get("status", "QUEUED").replace("KERNEL_WORKER_STATUS_", "")
def collect(n):
    p = f"runs/{n}/kernel_log.txt"
    if os.path.exists(p) and "SUMMARY_JSON" in open(p, errors="ignore").read(): return True
    _, o = K.call("ListKernelSessionOutput", {"userName": K.USER, "kernelSlug": slug(n)}, timeout=180)
    try: log = "".join(x.get("data", "") for x in json.loads(o.get("log", "[]")))
    except Exception: log = str(o.get("log", ""))
    os.makedirs(f"runs/{n}", exist_ok=True); open(p, "w").write(log)
    return "SUMMARY_JSON" in log
def push(n, gpu):
    src = open(f"{'jobs2' if gpu else 'jobs'}/{n}.py").read()
    cells = ["!pip -q uninstall -y torchao 2>/dev/null; echo setup-done", src]
    nb = {"cells": [{"cell_type": "code", "metadata": {}, "source": c, "outputs": [], "execution_count": None} for c in cells],
          "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}}, "nbformat": 4, "nbformat_minor": 4}
    code, d = K.call("SaveKernel", {"slug": f"{K.USER}/{slug(n)}", "newTitle": slug(n), "text": json.dumps(nb), "language": "python",
                     "kernelType": "notebook", "isPrivate": True, "enableGpu": gpu, "enableInternet": True})
    return code == 200 and not d.get("error"), str(d)[:120]
for names, gpu, cap in ((CPU, False, 5), (GPU, True, 2)):
    st = {}
    for n in names:
        lp = f"runs/{n}/kernel_log.txt"
        if os.path.exists(lp) and "SUMMARY_JSON" in open(lp, errors="ignore").read(): st[n] = "COMPLETE"
        else: st[n] = status(n); time.sleep(1)
    done = []; running = [n for n, s in st.items() if s in ("RUNNING", "QUEUED")]
    for n, s in st.items():
        if s == "COMPLETE" and collect(n): done.append(n)
    started = []; failed = {}
    for n, s in st.items():
        if n in done or n in running or s == "UNKNOWN": continue
        if s in ("ERROR", "CANCEL_ACKNOWLEDGED") and os.path.exists(f"runs/{n}/error_seen"): continue
        if len(running) + len(started) >= cap: break
        ok, msg = push(n, gpu)
        if ok: started.append(n); time.sleep(5)
        else:
            failed[n] = msg
            if "Maximum" in msg or "429" in msg: break
    print("GPU" if gpu else "CPU", "done", len(done), "/", len(names), "running", len(running), "started", started, "failed", {k: v[:60] for k, v in failed.items()},
          "other", {n: s for n, s in st.items() if s not in ("COMPLETE", "RUNNING", "QUEUED", "NONE")})
