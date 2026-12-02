"""ESH27 swarm: 100 agents x 10 tasks on NVIDIA free API (rate-limited). Never prints keys."""
import json, os, time, threading, urllib.request, urllib.error, subprocess, pathlib, re
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "results"; OUT.mkdir(exist_ok=True)
KEY = os.environ["NVIDIA_API_KEY"]
URL = "https://integrate.api.nvidia.com/v1/chat/completions"
RPM = float(os.environ.get("SWARM_RPM", "20"))
WORKERS = ["nvidia/nemotron-3.5-lightning-30b-a3b", "moonshotai/kimi-k3.1-pro",
           "nvidia/nemotron-3.5-super-vl-120b-a12b", "google/gemma-3-12b-it"]
PLANNERS = ["nvidia/nemotron-3.5-lightning-30b-a3b", "moonshotai/kimi-k3.1-pro"]
DOMAINS = ["experimental physics", "materials science for construction", "concrete and drywall engineering",
           "urban renewal economics in Israel", "digital twins and photogrammetry", "3D rendering and real-time graphics",
           "robotics and construction automation", "drones and solar gliders", "AI agents and model evaluation",
           "Hebrew NLP and Torah text analysis"]
lock = threading.Lock(); last = [0.0]; calls = [0]

def chat(model, prompt, max_tokens=900):
    with lock:  # token-bucket style spacing to respect the rate limit
        wait = last[0] + 60.0 / RPM - time.time()
        if wait > 0: time.sleep(wait)
        last[0] = time.time(); calls[0] += 1
    body = json.dumps({"model": model, "max_tokens": max_tokens, "temperature": 0.4,
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request(URL, data=body, headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=150) as r:
                return json.load(r)["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            if e.code in (429, 503, 529): time.sleep(20 * (attempt + 1)); continue
            return f"[error HTTP {e.code}]"
        except Exception as e:
            return f"[error {type(e).__name__}]"
    return "[error rate-limited]"

def roster():
    f = OUT / "roster.json"
    if f.exists() and json.loads(f.read_text()): return json.loads(f.read_text())
    agents = []
    for d_i, dom in enumerate(DOMAINS):
        p = (f"Create 10 distinct research agents for ESH27 (Israeli construction-tech & AI startup) in the domain: {dom}. "
             "Each agent gets a short name, a one-line mission, and exactly 10 concrete research/analysis tasks that a text model can do "
             "(literature-style summaries, calculations, experiment designs, comparisons, checklists, code sketches). "
             'Return ONLY JSON: [{"name": "...", "mission": "...", "tasks": ["...", ...10]}]')
        batch = []
        for planner in PLANNERS:
            txt = re.sub(r"<think>.*?</think>", "", chat(planner, p, 3000), flags=re.S)
            txt = re.sub(r"```(json)?", "", txt)
            try:
                batch = json.loads(txt[txt.index("["): txt.rindex("]") + 1]); break
            except Exception:
                print(f"planner {planner} unparsable: {txt[:200]!r}", flush=True)
        if not batch:
            batch = [{"name": f"{dom} agent {k+1}", "mission": f"Practical research in {dom} for ESH27",
                      "tasks": [f"Task {t+1} in {dom}: " + x for t, x in enumerate([
                          "summarize the 5 most important recent ideas", "list key open problems", "design one low-cost experiment",
                          "estimate costs and timeline for a pilot", "write a checklist for field work", "compare 3 approaches in a table",
                          "list common mistakes and how to avoid them", "propose metrics to measure success",
                          "sketch a minimal Python tool for it", "write a one-paragraph pitch for a partner"])]} for k in range(10)]
            print(f"roster: {dom} -> fallback template agents", flush=True)
        for a in batch[:10]:
            a["domain"] = dom; a["id"] = f"A{len(agents)+1:03d}"; agents.append(a)
        print(f"roster: {dom} -> {len(batch)} agents", flush=True)
    f.write_text(json.dumps(agents, ensure_ascii=False, indent=1)); return agents

def run_agent(i, a):
    path = OUT / f"{a['id']}.md"
    if path.exists(): return a["id"], "skip"
    model = WORKERS[i % len(WORKERS)]
    parts = [f"# {a['id']} · {a.get('name','')}\n\nתחום: {a['domain']}\n\nמשימה: {a.get('mission','')}\n\nמודל: {model}\n"]
    for n, task in enumerate(a.get("tasks", [])[:10], 1):
        ans = chat(model, f"You are {a.get('name')}, mission: {a.get('mission')}. Do this task thoroughly but concisely. "
                          f"Mark any uncertain claim with (unverified). Task: {task}")
        parts.append(f"\n## משימה {n}: {task}\n\n{ans}\n")
    path.write_text("".join(parts)); return a["id"], model

def save(msg):
    subprocess.run(f"git add lab/swarm/results && git commit -qm '{msg}' && git pull -q --rebase && git push -q", shell=True)

agents = roster(); save("swarm: roster")
t0 = time.time(); done = 0
with ThreadPoolExecutor(max_workers=6) as ex:
    for aid, m in ex.map(lambda x: run_agent(*x), enumerate(agents)):
        done += 1
        (OUT / "HEARTBEAT.md").write_text(
            f"# 💓 דופק הנחיל\n\nעודכן: {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}\n\n"
            f"- סוכנים שסיימו: {done}/{len(agents)}\n- קריאות: {calls[0]} ({calls[0]/max((time.time()-t0)/60,1):.1f} לדקה)\n")
        print(f"{aid} done ({done}/{len(agents)})", flush=True)
        if done % 10 == 0: save(f"swarm: {done} agents done")
idx = ["# אינדקס הנחיל – 100 סוכנים", ""] + [f"- [{a['id']}]({a['id']}.md) · {a['domain']} · {a.get('name','')}" for a in agents]
(OUT / "INDEX.md").write_text("\n".join(idx) + "\n"); save("swarm: complete")
print("calls:", calls[0])
