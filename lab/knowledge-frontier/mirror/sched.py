"""Run pending mirror jobs with at most 5 concurrent Kaggle CPU sessions; retry on push_failed."""
import subprocess, time, os, json, glob
D = os.path.dirname(os.path.abspath(__file__)); os.chdir(D)
order = ["s17_A29","s17_B29","s17_A41","q15_A29","q15_A41","s360_A29","s360_B29","s360_A41","s135_B29","s135_A41"]
def alive(): return int(subprocess.run("pgrep -fc '^python3 kaggle_run.py run'", shell=True, capture_output=True, text=True).stdout.strip() or 0)
def failed_push(n):
    try: return json.load(open(f"runs/mirror_{n}/summary.json")).get("status") == "push_failed"
    except Exception: return False
pending = list(order); running = {}
while pending or running:
    for n, p in list(running.items()):
        if p.poll() is not None:
            del running[n]
            if failed_push(n): pending.insert(0, n); time.sleep(20)
    while pending and alive() < 5:
        n = pending.pop(0)
        running[n] = subprocess.Popen(["python3","kaggle_run.py","run","--slug",("mirror-"+n.replace("_","-")),"--script",f"jobs/mirror_{n}.py","--internet","--timeout","14400"],
            env={**os.environ,"LAB_RUN_OUT":f"runs/mirror_{n}"}, stdout=open(f"runs/mirror_{n}.out","w"), stderr=subprocess.STDOUT)
        time.sleep(40)
    time.sleep(30)
print("sched done")
