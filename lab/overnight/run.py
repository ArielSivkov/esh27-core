"""ESH27 overnight model lab: local model (Ollama, CPU, no credits) vs NVIDIA free API models.
Runs until DURATION_MIN, appends results, judges answers, writes a leaderboard. Never prints keys."""
import json, os, time, urllib.request, urllib.error, random, subprocess, pathlib

ROOT = pathlib.Path(__file__).parent
RES = ROOT / "results"; RES.mkdir(exist_ok=True)
OUT = RES / "results.jsonl"
KEY = os.environ.get("NVIDIA_API_KEY", "")
NV = "https://integrate.api.nvidia.com/v1/chat/completions"
LOCAL = os.environ.get("LOCAL_MODEL", "qwen2.5:3b")
NV_MODELS = ["nvidia/nemotron-3.5-lightning-30b-a3b", "moonshotai/kimi-k3.1-pro",
             "nvidia/nemotron-3.5-super-vl-120b-a12b", "google/gemma-3-12b-it"]
JUDGE = "nvidia/nemotron-3-ultra-550b-a55b"
GEN = "nvidia/nemotron-3.5-lightning-30b-a3b"
END = time.time() + 60 * float(os.environ.get("DURATION_MIN", "60"))

def post(url, body, headers, timeout=120):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers)
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r), round(time.time() - t, 1), None
    except urllib.error.HTTPError as e:
        return None, round(time.time() - t, 1), f"HTTP {e.code}"
    except Exception as e:
        return None, round(time.time() - t, 1), type(e).__name__

CALLS = {"n": 0, "t0": time.time()}

def nvidia(model, prompt, max_tokens=700):
    CALLS["n"] += 1
    time.sleep(1.7)  # stay under ~40 requests/minute
    d, s, err = post(NV, {"model": model, "max_tokens": max_tokens, "temperature": 0.3,
                          "messages": [{"role": "user", "content": prompt}]},
                     {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    return (d["choices"][0]["message"]["content"] if d else ""), s, err

def local(prompt):
    d, s, err = post("http://127.0.0.1:11434/api/chat",
                     {"model": LOCAL, "stream": False, "options": {"num_predict": 500},
                      "messages": [{"role": "user", "content": prompt}]},
                     {"Content-Type": "application/json"}, timeout=600)
    return (d["message"]["content"] if d else ""), s, err

def judge(task, answers):
    listing = "\n\n".join(f"[{k}]\n{v[:2500]}" for k, v in answers.items())
    p = ("You are a strict evaluator. Score each answer 1-10 for correctness, usefulness and language quality "
         "(Hebrew answers must be natural Hebrew). Penalize invented facts. Return ONLY JSON: "
         '{"scores": {"<name>": <int>}, "note": "<one short sentence>"}\n\n'
         f"TASK:\n{task}\n\nANSWERS:\n{listing}")
    import re
    err = None
    for jm in (JUDGE, "mistralai/mistral-large-4-1t-a52b", "moonshotai/kimi-k3.1-pro"):
        txt, _, err = nvidia(jm, p, 1500)
        txt = re.sub(r"<think>.*?</think>", "", txt, flags=re.S).replace("```json", "").replace("```", "")
        try:
            j = json.loads(txt[txt.index("{"): txt.rindex("}") + 1]); j["judge"] = jm; return j
        except Exception:
            continue
    return {"scores": {}, "note": f"judge failed ({err or 'parse'})"}

def new_tasks():
    p = ("Generate 8 new, varied test prompts for an Israeli construction-tech / urban-renewal / AI-agents startup "
         "(mix Hebrew and English, include 2 with exact numeric answers). Return ONLY a JSON list of "
         '{"cat": "...", "prompt": "..."} objects.')
    txt, _, _ = nvidia(GEN, p, 1200)
    try:
        return json.loads(txt[txt.index("["): txt.rindex("]") + 1])
    except Exception:
        return []

def leaderboard():
    tot = {}
    for line in OUT.read_text().splitlines():
        r = json.loads(line)
        for m, sc in r.get("scores", {}).items():
            if isinstance(sc, (int, float)):
                a = tot.setdefault(m, [0, 0, 0.0]); a[0] += sc; a[1] += 1
        for m, t in r.get("latency", {}).items():
            tot.setdefault(m, [0, 0, 0.0])[2] += t
    rows = sorted(((v[0] / v[1], m, v[1], v[2] / max(v[1], 1)) for m, v in tot.items() if v[1]), reverse=True)
    md = ["# לוח תוצאות – מעבדת הלילה", "", f"עודכן: {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}", "",
          "| מודל | ציון ממוצע | משימות | זמן ממוצע (שניות) |", "|---|---|---|---|"]
    md += [f"| {m} | {avg:.2f} | {n} | {lat:.1f} |" for avg, m, n, lat in rows]
    (RES / "LEADERBOARD.md").write_text("\n".join(md) + "\n")

def save():
    subprocess.run("git add lab/overnight/results && git commit -qm 'overnight lab: results update' "
                   "&& git pull -q --rebase && git push -q", shell=True)

tasks = [json.loads(l) for l in (ROOT / "tasks.jsonl").read_text().splitlines() if l.strip()]
done = 0
while time.time() < END:
    if not tasks:
        tasks = new_tasks() or [{"cat": "fallback", "prompt": "Summarize the pros and cons of modular construction in Israel in 5 bullets."}]
    t = tasks.pop(0)
    answers, lat, errs = {}, {}, {}
    a, s, e = local(t["prompt"]); answers[f"local:{LOCAL}"], lat[f"local:{LOCAL}"] = a, s
    if e: errs[f"local:{LOCAL}"] = e
    for m in NV_MODELS:
        a, s, e = nvidia(m, t["prompt"]); answers[m], lat[m] = a, s
        if e: errs[m] = e
    j = judge(t["prompt"], {k: v for k, v in answers.items() if v})
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **t, "answers": answers,
           "latency": lat, "errors": errs, "scores": j.get("scores", {}), "judge_note": j.get("note", "")}
    with OUT.open("a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    done += 1
    print(f"[{done}] {t['cat']}: scores={rec['scores']} errors={list(errs)}", flush=True)
    mins = (time.time() - CALLS["t0"]) / 60
    (RES / "HEARTBEAT.md").write_text(
        f"# 💓 דופק המעבדה\n\nפעימה אחרונה: {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}\n\n"
        f"- משימות בריצה הזאת: {done}\n- קריאות NVIDIA: {CALLS['n']} ({CALLS['n']/max(mins,1):.1f} לדקה)\n"
        f"- זמן ריצה: {mins:.0f} דקות\n- משימה אחרונה: {t['cat']}\n- שגיאות אחרונות: {list(errs) or 'אין'}\n")
    if done % 5 == 0:
        leaderboard(); save()
leaderboard(); save()
print("finished, tasks done:", done)
