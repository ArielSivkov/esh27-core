"""Addendum jobs on Kaggle GPU (T4), at most 2 concurrent; retry on push_failed. Logs start/end to GPU_LOG.md."""
import subprocess, time, os, json, glob
D = os.path.dirname(os.path.abspath(__file__)); os.chdir(D)
fam = ["s17","q15","q05","s360","s135"]
pending = [f"{k}_{kd}_{s}" for s in ("A29","A41") for k in fam for kd in ("base","inst")]
running = {}; log = open("GPU_LOG.md", "a")
def failed_push(n):
    try: return json.load(open(f"runs/add_{n}/summary.json")).get("status") == "push_failed"
    except Exception: return False
while pending or running:
    for n, (p, t) in list(running.items()):
        if p.poll() is not None:
            del running[n]
            if failed_push(n): pending.insert(0, n); time.sleep(30)
            else: log.write(f"- {n}: wall {round(time.time()-t)} s, T4 x1, rc={p.returncode}\n"); log.flush()
    while pending and len(running) < 2:
        n = pending.pop(0)
        p = subprocess.Popen(["python3","kaggle_run.py","run","--slug","add-"+n.replace("_","-"),"--script",f"jobs2/add_{n}.py","--internet","--gpu","--timeout","14400"],
            env={**os.environ,"LAB_RUN_OUT":f"runs/add_{n}"}, stdout=open(f"runs/add_{n}.out","w"), stderr=subprocess.STDOUT)
        running[n] = (p, time.time()); time.sleep(40)
    time.sleep(30)
