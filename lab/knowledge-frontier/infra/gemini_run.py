"""Call the Gemini API (generativelanguage.googleapis.com) and record the result for labrun.

    python gemini_run.py models                                   # list models (read-only, free)
    python gemini_run.py generate --model M --prompt TEXT [--max-output-tokens N]
    python gemini_run.py ping [--model M]                         # models + one short generate call

The key is read from $GEMINI_API_KEY and sent only in the x-goog-api-key header (never in a URL).
Proxy mode: when GEMINI_API_KEY is unset or a placeholder (dummy, proxy, changeme, ...), the header carries the
placeholder "proxy-injected" and the session's network proxy replaces it with the network secret for
generativelanguage.googleapis.com. If no secret is configured either, Google answers 400/401/403 and the tool
stops with a clear "no key" message (status no_key).
It is never printed, logged or written: every response and error text passes through secretscan.safe()
before it is shown or stored, and the summary records only whether a key was present.
Results go to $LAB_RUN_OUT/summary.json: HTTP status, latency, token counts from usageMetadata and an
estimated cost at paid-tier list prices (PRICES below; the free tier costs nothing but has rate limits).

Spending guard: a call whose worst-case cost (prompt estimate + max output tokens at list price) exceeds
$GEMINI_MAX_USD_PER_CALL (default 0.001) is refused before it is sent.
Monthly cap: every sent call is appended to costs/gemini_ledger.jsonl (tokens and estimated USD, no text, no key).
A call is refused when this month's estimated total would pass GEMINI_STOP_FRACTION (default 0.9) of the monthly
cap of GEMINI_MONTHLY_CAP_ILS (default 307) converted at GEMINI_ILS_PER_USD (default 4.0, deliberately high so the
cap in USD is low). Estimates use the price table below, so they are only as good as that table.
"""
import argparse, json, os, sys, time, urllib.error, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import secretscan  # noqa: E402

API = "https://generativelanguage.googleapis.com/v1beta/"
OUT = os.environ.get("LAB_RUN_OUT", ".")
MAX_USD = float(os.environ.get("GEMINI_MAX_USD_PER_CALL", "0.001"))
# USD per 1M tokens (input, output incl. thinking), paid tier, text, standard. The free tier is free of charge.
# VERIFIED 2026-11-30 for gemini-3.5-flash-lite from https://aistudio.google.com/docs/pricing (page sha256 prefix 25c38f04bee17764;
# ai.google.dev/gemini-api/docs/pricing redirects there). The 2.5 entries are from memory (UNVERIFIED) and only
# serve as the fallback: a model not in this table is priced at the most expensive entry.
PRICES = {
    "gemini-3.5-flash-lite": (0.30, 2.50),   # verified, see above
    "gemini-2.5-flash-lite": (0.10, 0.40),   # unverified
    "gemini-2.5-flash": (0.30, 2.50),        # unverified
    "gemini-2.5-pro": (1.25, 10.00),         # unverified
}
# Rate limits (https://aistudio.google.com/docs/rate-limits, read 2026-11-30, page sha256 prefix ba7031645d01b8b8):
# limits apply per Google Cloud project, not per key; requests per day reset at midnight Pacific time; per-model
# free-tier RPM/RPD for gemini-3.5-flash-lite are NOT on the page (shown per account in AI Studio). Paid Tier 1:
# $250 billing cap and a $10 spend limit per 10 minutes; a 429 RESOURCE_EXHAUSTED means a limit was hit.
VERIFIED = {"gemini-3.5-flash-lite": "https://aistudio.google.com/docs/pricing (2026-11-30)"}
LEDGER = os.environ.get("GEMINI_LEDGER", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                                      "costs", "gemini_ledger.jsonl"))
CAP_USD = float(os.environ.get("GEMINI_MONTHLY_CAP_ILS", "307")) / float(os.environ.get("GEMINI_ILS_PER_USD", "4.0"))
STOP_FRACTION = float(os.environ.get("GEMINI_STOP_FRACTION", "0.9"))
DEFAULT_MODEL = "gemini-3.5-flash-lite"  # 2.5-flash-lite is closed to new users (404, run gemini-ping-30-11)


class NoKey(SystemExit):
    pass


PROXY_PLACEHOLDER = "proxy-injected"
NO_KEY_MSG = ("gemini_run: no Gemini key: GEMINI_API_KEY is unset or a placeholder and the network proxy did not "
              "inject one. Add a network secret for generativelanguage.googleapis.com (header x-goog-api-key), "
              "or set GEMINI_API_KEY, and run again.")


def key_source():
    k = os.environ.get("GEMINI_API_KEY", "").strip()
    return "env" if k and not secretscan.PLACEHOLDER.match(k) else "proxy"


def key():
    return os.environ["GEMINI_API_KEY"].strip() if key_source() == "env" else PROXY_PLACEHOLDER


def no_key_stop(code, err):
    write_summary({"status": "no_key", "key_source": key_source(), "http": code, "error": err})
    raise NoKey(NO_KEY_MSG)


def is_key_error(code, d):
    e = str(d.get("error", ""))
    return code in (400, 401, 403) and ("API key" in e or "API_KEY" in e or "UNAUTHENTICATED" in e
                                        or "PERMISSION_DENIED" in e and key_source() == "proxy")


def call(path, body=None, timeout=60):
    req = urllib.request.Request(API + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key()},
                                 method="GET" if body is None else "POST")
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode() or "{}"), round(time.time() - t, 3)
    except urllib.error.HTTPError as e:
        d = {"error": secretscan.safe(e.read().decode(errors="replace"))[:600]}
        if is_key_error(e.code, d):
            no_key_stop(e.code, d["error"])
        return e.code, d, round(time.time() - t, 3)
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


def month_spent(month=None):
    month = month or time.strftime("%Y-%m", time.gmtime())
    total = 0.0
    if os.path.exists(LEDGER):
        for line in open(LEDGER):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("ts", "").startswith(month):
                total += float(e.get("est_usd", 0))
    return round(total, 6)


def ledger_add(entry):
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with open(LEDGER, "a") as f:
        f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **entry}) + "\n")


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


def generate(model, prompt, max_out, keep_text=False, temperature=0):
    (pin, pout), known = price(model)
    worst = (len(prompt) / 2 * pin + max_out * pout) / 1e6  # ~2 chars/token is a pessimistic prompt estimate
    if worst > MAX_USD:
        return {"status": "refused_budget", "model": model, "worst_case_usd": round(worst, 6), "limit_usd": MAX_USD}
    spent = month_spent()
    if spent + worst > STOP_FRACTION * CAP_USD:
        return {"status": "refused_monthly_cap", "model": model, "month_spent_usd": spent,
                "stop_at_usd": round(STOP_FRACTION * CAP_USD, 4)}
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": max_out, "temperature": temperature}}
    code, d, lat = call(f"models/{model}:generateContent", body)
    u = d.get("usageMetadata", {}) if code == 200 else {}
    est = round((u.get("promptTokenCount", 0) * pin + (u.get("candidatesTokenCount", 0) + u.get("thoughtsTokenCount", 0))
                 * pout) / 1e6, 8)
    ledger_add({"model": model, "http": code, "tokens_in": u.get("promptTokenCount", 0),
                "tokens_out": u.get("candidatesTokenCount", 0) + u.get("thoughtsTokenCount", 0), "est_usd": est,
                "price_known": known, "caller": os.environ.get("GEMINI_CALLER", "cli")})
    r = {"http": code, "model": model, "latency_s": lat, "max_output_tokens": max_out, "price_known": known,
         "price_source": VERIFIED.get(model.split("/")[-1], "unverified (from memory or fallback)"),
         "price_usd_per_1m": {"input": pin, "output": pout}}
    if code != 200:
        r.update(status="http_error", error=d.get("error"))
        return r
    cands = d.get("candidates") or [{}]
    text = "".join(p.get("text", "") for p in (cands[0].get("content") or {}).get("parts", []))
    tin, tout = u.get("promptTokenCount", 0), u.get("candidatesTokenCount", 0)
    tthink = u.get("thoughtsTokenCount", 0)  # thinking tokens are billed as output
    r.update(status="ok", text=text[:500], text_chars=len(text), finish_reason=cands[0].get("finishReason"),
             model_version=d.get("modelVersion"), tokens={"input": tin, "output": tout, "thinking": tthink,
                                                          "total": u.get("totalTokenCount")},
             est_cost_usd_paid_tier=est, month_spent_usd=round(spent + est, 6))
    if keep_text:
        r["text_full"] = text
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
    if a.cmd == "models":
        code, models, lat, err = list_models()
        write_summary({"http": code, "key_source": key_source(), "latency_s": lat, "n_models": len(models), "error": err,
                       "generate_models": sorted(m["name"] for m in models if "generateContent" in m["methods"])})
        return 0 if code == 200 and models else 1
    if a.cmd == "generate":
        r = generate(a.model, a.prompt, a.max_output_tokens)
        write_summary({"key_source": key_source(), **r})
        return 0 if r.get("status") == "ok" else 1
    code, models, lat, err = list_models()
    names = sorted(m["name"] for m in models if "generateContent" in m["methods"])
    s = {"key_source": key_source(), "models": {"http": code, "latency_s": lat, "n_models": len(models),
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
