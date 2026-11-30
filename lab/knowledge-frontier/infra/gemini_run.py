"""Call the Gemini API (generativelanguage.googleapis.com) and record the result for labrun.

    python gemini_run.py models                                   # list models (read-only, free)
    python gemini_run.py generate --model M --prompt TEXT [--max-output-tokens N]
    python gemini_run.py ping [--model M]                         # models + one short generate call

The key is read from $GEMINI_API_KEY and sent only in the x-goog-api-key header (never in a URL).
It is never printed, logged or written: every response and error text passes through secretscan.safe()
before it is shown or stored, and the summary records only whether a key was present.
Results go to $LAB_RUN_OUT/summary.json: HTTP status, latency, token counts from usageMetadata and an
estimated cost at paid-tier list prices (PRICES below; the free tier costs nothing but has rate limits).

Spending guard: a call whose worst-case cost (prompt estimate + max output tokens at list price) exceeds
$GEMINI_MAX_USD_PER_CALL (default 0.001) is refused before it is sent.
"""
import argparse, json, os, sys, time, urllib.error, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import secretscan  # noqa: E402

API = "https://generativelanguage.googleapis.com/v1beta/"
OUT = os.environ.get("LAB_RUN_OUT", ".")
MAX_USD = float(os.environ.get("GEMINI_MAX_USD_PER_CALL", "0.001"))
# USD per 1M tokens (input, output), paid tier, text, prompts <= 200k. UNVERIFIED: written from memory of the 2025
# price list, because ai.google.dev is not reachable from this environment (2026-11-30). Check before trusting any
# cost figure. Unknown models are priced at the most expensive entry so the guard errs on the safe side.
PRICES = {
    "gemini-2.5-flash-lite": (0.10, 0.40),
    "gemini-2.5-flash": (0.30, 2.50),
    "gemini-2.5-pro": (1.25, 10.00),
}
DEFAULT_MODEL = "gemini-3.5-flash-lite"  # 2.5-flash-lite is closed to new users (404, run gemini-ping-30-11)


class NoKey(SystemExit):
    pass


def key():
    k = os.environ.get("GEMINI_API_KEY", "").strip()
    if not k:
        write_summary({"status": "no_key", "key_present": False,
                       "error": "GEMINI_API_KEY is not set in this environment; nothing was sent"})
        raise NoKey("gemini_run: GEMINI_API_KEY is not set. Set it (better: a network secret for "
                    "generativelanguage.googleapis.com, header x-goog-api-key) and run again.")
    return k


def call(path, body=None, timeout=60):
    req = urllib.request.Request(API + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key()},
                                 method="GET" if body is None else "POST")
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode() or "{}"), round(time.time() - t, 3)
    except urllib.error.HTTPError as e:
        return e.code, {"error": secretscan.safe(e.read().decode(errors="replace"))[:600]}, round(time.time() - t, 3)
    except urllib.error.URLError as e:
        return None, {"error": secretscan.safe(str(e.reason))[:300]}, round(time.time() - t, 3)


def write_summary(d):
    d = json.loads(secretscan.safe(json.dumps(d, ensure_ascii=False)))
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "summary.json"), "w") as f:
        json.dump(d, f, indent=1, ensure_ascii=False)
    print(json.dumps(d, ensure_ascii=False)[:2000])


def price(model):
    base = model.split("/")[-1]
    for name in sorted(PRICES, key=len, reverse=True):
        if base == name or base.startswith(name + "-"):
            return PRICES[name], True
    return max(PRICES.values(), key=lambda p: p[1]), False


def list_models():
    models, token, code, lat = [], None, None, 0.0
    for _ in range(10):
        code, d, dt = call("models?pageSize=1000" + (f"&pageToken={token}" if token else ""))
        lat += dt
        if code != 200:
            return code, models, round(lat, 3), d.get("error")
        models += [{"name": m.get("name"), "methods": m.get("supportedGenerationMethods", []),
                    "input_limit": m.get("inputTokenLimit"), "output_limit": m.get("outputTokenLimit")}
                   for m in d.get("models", [])]
        token = d.get("nextPageToken")
        if not token:
            break
    return code, models, round(lat, 3), None


def generate(model, prompt, max_out):
    (pin, pout), known = price(model)
    worst = (len(prompt) / 2 * pin + max_out * pout) / 1e6  # ~2 chars/token is a pessimistic prompt estimate
    if worst > MAX_USD:
        return {"status": "refused_budget", "model": model, "worst_case_usd": round(worst, 6), "limit_usd": MAX_USD}
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": max_out, "temperature": 0}}
    code, d, lat = call(f"models/{model}:generateContent", body)
    r = {"http": code, "model": model, "latency_s": lat, "max_output_tokens": max_out, "price_known": known,
         "price_source": "unverified-from-memory",
         "price_usd_per_1m": {"input": pin, "output": pout}}
    if code != 200:
        r.update(status="http_error", error=d.get("error"))
        return r
    cands = d.get("candidates") or [{}]
    text = "".join(p.get("text", "") for p in (cands[0].get("content") or {}).get("parts", []))
    u = d.get("usageMetadata", {})
    tin, tout = u.get("promptTokenCount", 0), u.get("candidatesTokenCount", 0)
    tthink = u.get("thoughtsTokenCount", 0)  # thinking tokens are billed as output
    r.update(status="ok", text=text[:500], text_chars=len(text), finish_reason=cands[0].get("finishReason"),
             model_version=d.get("modelVersion"), tokens={"input": tin, "output": tout, "thinking": tthink,
                                                          "total": u.get("totalTokenCount")},
             est_cost_usd_paid_tier=round((tin * pin + (tout + tthink) * pout) / 1e6, 8))
    return r


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("models")
    g = sub.add_parser("generate")
    g.add_argument("--model", default=DEFAULT_MODEL); g.add_argument("--prompt", required=True)
    g.add_argument("--max-output-tokens", type=int, default=256)
    q = sub.add_parser("ping")
    q.add_argument("--model", default=DEFAULT_MODEL)
    a = p.parse_args()
    key()  # fail fast and clearly before anything is sent
    if a.cmd == "models":
        code, models, lat, err = list_models()
        write_summary({"http": code, "key_present": True, "latency_s": lat, "n_models": len(models), "error": err,
                       "generate_models": sorted(m["name"] for m in models if "generateContent" in m["methods"])})
        return 0 if code == 200 and models else 1
    if a.cmd == "generate":
        r = generate(a.model, a.prompt, a.max_output_tokens)
        write_summary({"key_present": True, **r})
        return 0 if r.get("status") == "ok" else 1
    code, models, lat, err = list_models()
    names = sorted(m["name"] for m in models if "generateContent" in m["methods"])
    s = {"key_present": True, "models": {"http": code, "latency_s": lat, "n_models": len(models),
                                         "n_generate": len(names), "error": err,
                                         "default_available": f"models/{a.model}" in names,
                                         "generate_models": names}}
    s["generate"] = generate(a.model, "In one short sentence: what is a prime number?", 64)
    g = s["generate"]
    s["ok"] = code == 200 and len(models) > 0 and g.get("http") == 200 and g.get("text_chars", 0) > 0
    s["headline"] = (f"models HTTP {code} ({len(models)} listed); generate {a.model} HTTP {g.get('http')}, "
                     f"{g.get('text_chars', 0)} chars, tokens {g.get('tokens')}, "
                     f"est ${g.get('est_cost_usd_paid_tier')} at paid price")
    write_summary(s)
    return 0 if s["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
