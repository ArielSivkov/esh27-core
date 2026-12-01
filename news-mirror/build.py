#!/usr/bin/env python3
"""27news static mirror generator (stdlib only).

Input: export JSON produced by export_kv.py:
  {"exported_at": ISO, "map": <index:map or null>, "docs": {"art:<slug>": {...}, "art:en:<slug>": {...}}}
  (a plain list of article docs, each with "lang", is also accepted)
Output: a static site whose URLs match news.esh27.com:
  /index.html, /<lang>/index.html
  /article/<slug>.html            (served as /article/<slug> by GitHub Pages)
  /<lang>/article/<slug>.html
  /desk/<desk>.html, /<lang>/desk/<desk>.html
  /feed.xml, /rss.xml, /<lang>/feed.xml, /<lang>/rss.xml
  /sitemap.xml (index) + /sitemap-<lang>.xml
  /llms.txt, /robots.txt, /404.html, /mirror.json, CNAME (optional)
Validation mirrors normDoc() in the live worker, so counts per language match index:map.langs.
"""
import argparse, html, json, os, re, shutil, sys
from datetime import datetime, timezone
from email.utils import format_datetime

SITE = "https://news.esh27.com"
DEFAULT_LANG = "he"
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DESKS = ["A1", "A2", "A3", "B1", "B2", "B3", "C1", "C2", "C3", "DEEP"]
RTL = {"he", "ar", "fa", "ur", "yi"}
LANG_NAMES = {"he": "עברית", "en": "English", "ru": "Русский", "fr": "Français", "es": "Español", "ar": "العربية"}
LANG_ORDER = ["he", "en", "ru", "fr", "es", "ar"]
DESK_NAMES = {
    "he": {"A1": "בינה מלאכותית ותוכנה", "A2": "סייבר והגנה מפני נחילים", "A3": "ענן ונתונים", "B1": "תשתיות ואנרגיה",
           "B2": 'בנייה, נדל"ן והתיישבות', "B3": "רחפנים ורובוטיקה", "C1": "כלכלה ופינטק", "C2": "ביטחון וגיאופוליטיקה",
           "C3": "משפט ורגולציה", "DEEP": "עומק ותחקירים"},
    "en": {"A1": "AI & Software", "A2": "Cyber & Counter-Swarm Defense", "A3": "Cloud & Data", "B1": "Infrastructure & Energy",
           "B2": "Construction, Real Estate & Settlement", "B3": "Drones & Robotics", "C1": "Economy & Fintech",
           "C2": "Security & Geopolitics", "C3": "Law & Regulation", "DEEP": "In Depth & Investigations"},
}
UI = {
    "he": {"home": "ראשי", "desks": "דסקים", "sources": "מקורות", "latest": "כתבות אחרונות", "mirror": "עותק סטטי של 27news", "nf": "העמוד לא נמצא"},
    "en": {"home": "Home", "desks": "Desks", "sources": "Sources", "latest": "Latest stories", "mirror": "Static mirror of 27news", "nf": "Page not found"},
}
ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?)?$")

def ui(lang, k): return UI.get(lang, UI["en"])[k]
def desk_name(lang, d): return DESK_NAMES.get(lang, DESK_NAMES["en"]).get(d, d)
def esc(s): return html.escape(str(s or ""), quote=True)
def prefix(lang): return "" if lang == DEFAULT_LANG else "/" + lang
def art_path(lang, slug): return f"{prefix(lang)}/article/{slug}"
def desk_path(lang, d): return f"{prefix(lang)}/desk/{d.lower()}"

# ---------- input ----------
def norm(doc, lang, he_doc=None):
    """Port of the worker's normDoc(): returns (meta, err) — meta None + err None means skipped."""
    if not isinstance(doc, dict): return None, "not an object"
    if doc.get("status") and str(doc["status"]).lower() != "publish": return None, None
    slug = str(doc.get("slug") or "").strip()
    desk = str(doc.get("desk") or "").strip().upper()
    if desk in ("D", "DEPTH"): desk = "DEEP"
    title = str(doc.get("title") or "").strip()
    body = str(doc.get("md") or doc.get("body") or "").strip()
    errs = []
    if not SLUG_RE.match(slug): errs.append("bad slug")
    if desk not in DESKS: errs.append("bad desk " + desk)
    if not title: errs.append("no title")
    if len(body) < 200: errs.append("body < 200 chars")
    if not ISO_RE.match(str(doc.get("date") or "")): errs.append("bad date")
    if errs: return None, "; ".join(errs)
    srcs = []
    for s in doc.get("sources") or []:
        if isinstance(s, str): s = {"title": s, "url": s if s.startswith("http") else ""}
        if isinstance(s, dict) and (s.get("url") or s.get("title")):
            u = str(s.get("url") or "")
            srcs.append({"title": str(s.get("title") or u).strip(), "url": u if re.match(r"^https?://", u) else ""})
    kw = doc.get("keywords") or []
    if isinstance(kw, str): kw = kw.split(",")
    ents = [e if isinstance(e, dict) else {"name": e} for e in (doc.get("entities") or [])]
    return {
        "slug": slug, "lang": lang, "title": title, "desk": desk, "date": str(doc["date"]),
        "summary": re.sub(r"\s+", " ", str(doc.get("summary") or "")).strip()[:300],
        "keywords": [str(k).strip() for k in kw if str(k).strip()][:20],
        "entities": [{"name": str(e["name"]).strip(), "type": str(e.get("type") or "Thing")} for e in ents if e.get("name")],
        "sources": srcs, "md": re.sub(r"^#\s+.*\n+", "", body), "modified": doc.get("modified"),
    }, None

def load(path):
    with open(path, encoding="utf-8") as f: data = json.load(f)
    raw = {}  # (lang, slug) -> doc
    if isinstance(data, list):
        for d in data: raw[(d.get("lang") or DEFAULT_LANG, d.get("slug"))] = d
        data = {"docs": {}}
    for k, v in (data.get("docs") or {}).items():
        if isinstance(v, str):
            try: v = json.loads(v)
            except Exception: v = None
        parts = k.split(":")
        if parts[0] != "art" or len(parts) not in (2, 3): continue  # pending:/index:/anything else is never published
        lang, slug = (DEFAULT_LANG, parts[1]) if len(parts) == 2 else (parts[1], parts[2])
        raw[(lang, slug)] = v
    arts, errors = {}, []
    for (lang, slug), doc in raw.items():
        meta, err = norm(doc, lang, raw.get((DEFAULT_LANG, slug)))
        if err: errors.append({"slug": slug, "lang": lang, "err": err}); continue
        if meta is None: continue
        if meta["slug"] != slug: errors.append({"slug": slug, "lang": lang, "err": "slug mismatch"}); continue
        arts.setdefault(lang, []).append(meta)
    for lang in arts:
        arts[lang].sort(key=lambda a: a["slug"])
        arts[lang].sort(key=lambda a: a["date"], reverse=True)
    return arts, errors, data.get("map"), data.get("exported_at")

# ---------- markdown (subset used by 27news) ----------
def inline(s):
    s = esc(s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", lambda m: f'<a href="{m.group(2)}" rel="noopener">{m.group(1)}</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s

def md_to_html(md):
    out, para, lst, tbl = [], [], None, []
    def cells(row): return [c.strip() for c in row.strip().strip("|").split("|")]
    def flush():
        nonlocal para, lst, tbl
        if para: out.append("<p>" + inline(" ".join(para)) + "</p>"); para = []
        if lst: out.append(f"<{lst[0]}>" + "".join(f"<li>{inline(i)}</li>" for i in lst[1]) + f"</{lst[0]}>"); lst = None
        if tbl:
            rows = [cells(r) for r in tbl if not re.match(r"^\|?[\s:|-]+\|?$", r)]
            head = len(tbl) > 1 and re.match(r"^\|?[\s:|-]+\|?$", tbl[1])
            h = "<thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in rows[0]) + "</tr></thead>" if head and rows else ""
            b = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in (rows[1:] if h else rows))
            out.append(f'<div class="tw"><table>{h}<tbody>{b}</tbody></table></div>'); tbl = []
    for line in md.replace("\r", "").split("\n"):
        l = line.strip()
        if not l: flush(); continue
        if l.startswith("|"):
            if not tbl: flush()
            tbl.append(l); continue
        if tbl: flush()
        if re.match(r"^(-{3,}|\*{3,}|_{3,})$", l): flush(); out.append("<hr>"); continue
        m = re.match(r"^(#{1,6})\s+(.*)$", l)
        if m:
            flush(); lv = min(6, max(2, len(m.group(1))))
            out.append(f"<h{lv}>{inline(m.group(2).rstrip('# '))}</h{lv}>"); continue
        m = re.match(r"^([-*]|\d+[.)])\s+(.*)$", l)
        if m:
            kind = "ul" if m.group(1) in "-*" else "ol"
            if para: flush()
            if lst and lst[0] != kind: flush()
            lst = lst or (kind, []); lst[1].append(m.group(2)); continue
        if l.startswith(">"): flush(); out.append(f"<blockquote>{inline(l.lstrip('> '))}</blockquote>"); continue
        if lst: flush()
        para.append(l)
    flush()
    return "\n".join(out)

# ---------- templates ----------
CSS = """:root{--bg:#fbfaf7;--fg:#1b1b1b;--mut:#666;--line:#e6e2da;--acc:#b3261e;--card:#fff;--link:#0b4f8a}
@media(prefers-color-scheme:dark){:root{--bg:#121212;--fg:#ececec;--mut:#a3a3a3;--line:#2c2c2c;--acc:#ff6b5e;--card:#1b1b1b;--link:#7fb8ff}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.7 system-ui,-apple-system,"Segoe UI",Arial,sans-serif}
a{color:var(--link)}header,main,footer{max-width:820px;margin:0 auto;padding:0 16px}
header{border-bottom:3px solid var(--acc);padding-top:12px}header .brand{font-weight:800;font-size:28px;text-decoration:none;color:var(--fg)}
nav{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:14px;margin:6px 0 10px}.mut{color:var(--mut);font-size:14px}
.card{border-bottom:1px solid var(--line);padding:12px 0}.card h2{font-size:20px;margin:0 0 4px;line-height:1.35}.card h2 a{color:var(--fg);text-decoration:none}
article h1{font-size:30px;line-height:1.25;margin:16px 0 6px}.lead{font-size:19px;color:var(--mut)}blockquote{border-inline-start:3px solid var(--line);margin:0;padding-inline-start:12px}
.tw{overflow-x:auto}table{border-collapse:collapse;font-size:15px;margin:12px 0}th,td{border:1px solid var(--line);padding:4px 8px;text-align:start}hr{border:0;border-top:1px solid var(--line)}
footer{border-top:1px solid var(--line);margin-top:32px;padding-block:16px;font-size:13px;color:var(--mut)}.notice{font-size:12px;color:var(--mut)}"""

def iso_utc(d):
    try: return datetime.fromisoformat(d.replace("Z", "+00:00")).astimezone(timezone.utc)
    except Exception: return datetime(1970, 1, 1, tzinfo=timezone.utc)

def page(lang, langs, title, desc, path, body, alternates=None, extra_head=""):
    d = "rtl" if lang in RTL else "ltr"
    alt = "".join(f'<link rel="alternate" hreflang="{l}" href="{SITE}{p}">' for l, p in (alternates or {}).items())
    nav_desks = "".join(f'<a href="{desk_path(lang, x)}">{esc(desk_name(lang, x))}</a>' for x in DESKS)
    nav_langs = " · ".join(f'<a href="{prefix(l) or "/"}" hreflang="{l}">{esc(LANG_NAMES.get(l, l))}</a>' for l in langs)
    return f"""<!doctype html><html lang="{lang}" dir="{d}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{SITE}{path}">{alt}
<link rel="alternate" type="application/rss+xml" href="{prefix(lang)}/feed.xml"><style>{CSS}</style>{extra_head}</head><body>
<header><a class="brand" href="{prefix(lang) or '/'}">27news</a><nav>{nav_desks}</nav></header>
<main>{body}</main><footer><div>{nav_langs}</div><div><a href="{prefix(lang)}/feed.xml">RSS</a> · <a href="/llms.txt">llms.txt</a> · <a href="/sitemap.xml">sitemap</a></div>
<p class="notice">{esc(ui(lang, 'mirror'))}</p></footer></body></html>"""

def card(a):
    return (f'<div class="card"><h2><a href="{art_path(a["lang"], a["slug"])}">{esc(a["title"])}</a></h2>'
            f'<div class="mut">{esc(a["date"][:10])} · <a href="{desk_path(a["lang"], a["desk"])}">{esc(desk_name(a["lang"], a["desk"]))}</a></div>'
            f'<div>{esc(a["summary"])}</div></div>')

def article_page(a, langs, avail):
    L = a["lang"]
    alts = {l: art_path(l, a["slug"]) for l in avail}
    srcs = "".join(f'<li>{f"<a href={chr(34)}{esc(s["url"])}{chr(34)} rel=noopener>{esc(s["title"])}</a>" if s["url"] else esc(s["title"])}</li>' for s in a["sources"])
    ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": a["title"], "description": a["summary"],
          "datePublished": a["date"], "inLanguage": L, "mainEntityOfPage": SITE + art_path(L, a["slug"]),
          "publisher": {"@type": "Organization", "name": "27news", "url": SITE},
          "about": [{"@type": e["type"], "name": e["name"]} for e in a["entities"]]}
    if a.get("modified"): ld["dateModified"] = a["modified"]
    head = '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>"
    body = (f'<article><div class="mut"><a href="{desk_path(L, a["desk"])}">{esc(desk_name(L, a["desk"]))}</a> · {esc(a["date"][:10])}</div>'
            f'<h1>{esc(a["title"])}</h1><p class="lead">{esc(a["summary"])}</p>{md_to_html(a["md"])}'
            + (f'<h2>{esc(ui(L, "sources"))}</h2><ul>{srcs}</ul>' if srcs else "")
            + f'<p class="mut">{" · ".join(f"<a href={chr(34)}{p}{chr(34)}>{esc(LANG_NAMES.get(l, l))}</a>" for l, p in alts.items() if l != L)}</p></article>')
    return page(L, langs, f'{a["title"]} | 27news', a["summary"], art_path(L, a["slug"]), body, alts, head)

def rss(lang, arts):
    items = "\n".join(
        f'<item><title>{esc(a["title"])}</title><link>{SITE}{art_path(lang, a["slug"])}</link><guid>{SITE}{art_path(lang, a["slug"])}</guid>'
        f'<pubDate>{format_datetime(iso_utc(a["date"]))}</pubDate><category>{esc(desk_name(lang, a["desk"]))}</category><description>{esc(a["summary"])}</description></item>'
        for a in arts[:50])
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel><title>27news ({lang})</title>'
            f'<link>{SITE}{prefix(lang) or "/"}</link><description>27news</description><language>{lang}</language>'
            f'<atom:link href="{SITE}{prefix(lang)}/feed.xml" rel="self" type="application/rss+xml"/>\n{items}\n</channel></rss>\n')

def write(out, rel, text):
    p = os.path.join(out, rel.lstrip("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f: f.write(text)

def build(src, out, cname=None):
    arts, errors, kvmap, exported_at = load(src)
    if os.path.isdir(out): shutil.rmtree(out)
    os.makedirs(out)
    langs = [l for l in LANG_ORDER if l in arts] + sorted(l for l in arts if l not in LANG_ORDER)
    avail = {}
    for l in langs:
        for a in arts[l]: avail.setdefault(a["slug"], []).append(l)
    files = 0
    for l in langs:
        for a in arts[l]:
            write(out, art_path(l, a["slug"]) + ".html", article_page(a, langs, [x for x in langs if x in avail[a["slug"]]])); files += 1
        home = f'<h1 class="mut">{esc(ui(l, "latest"))}</h1>' + "".join(card(a) for a in arts[l][:60])
        write(out, (prefix(l) or "") + "/index.html", page(l, langs, "27news", "27news", prefix(l) + "/", home, {x: prefix(x) + "/" for x in langs})); files += 1
        for d in DESKS:
            da = [a for a in arts[l] if a["desk"] == d]
            body = f"<h1>{esc(desk_name(l, d))}</h1>" + "".join(card(a) for a in da)
            write(out, desk_path(l, d) + ".html", page(l, langs, f"{desk_name(l, d)} | 27news", desk_name(l, d), desk_path(l, d), body)); files += 1
        feed = rss(l, arts[l])
        write(out, prefix(l) + "/feed.xml", feed); write(out, prefix(l) + "/rss.xml", feed); files += 2
        urls = [prefix(l) + "/"] + [desk_path(l, d) for d in DESKS] + [art_path(l, a["slug"]) for a in arts[l]]
        lm = {art_path(l, a["slug"]): (a.get("modified") or a["date"])[:10] for a in arts[l]}
        write(out, f"/sitemap-{l}.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
              + "\n".join(f"<url><loc>{SITE}{u}</loc>" + (f"<lastmod>{lm[u]}</lastmod>" if u in lm else "") + "</url>" for u in urls) + "\n</urlset>\n"); files += 1
    write(out, "/sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "\n".join(f"<sitemap><loc>{SITE}/sitemap-{l}.xml</loc></sitemap>" for l in langs) + "\n</sitemapindex>\n")
    llms = ["# 27news", "", "> Israeli technology, infrastructure and policy news desk, in Hebrew and translations. (static mirror)", ""]
    for l in langs:
        llms += [f"## {LANG_NAMES.get(l, l)} ({l}): {SITE}{prefix(l) or '/'} · RSS {SITE}{prefix(l)}/feed.xml · {len(arts[l])} articles", ""]
        llms += [f"- [{a['title']}]({SITE}{art_path(l, a['slug'])}): {a['summary']}" for a in arts[l]] + [""]
    write(out, "/llms.txt", "\n".join(llms))
    write(out, "/robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    write(out, "/404.html", page(DEFAULT_LANG, langs, "404 | 27news", "", "/404", f"<h1>{esc(ui(DEFAULT_LANG, 'nf'))}</h1>"))
    write(out, "/.nojekyll", "")
    if cname: write(out, "/CNAME", cname + "\n")
    files += 5
    counts = {l: len(arts[l]) for l in langs}
    expected = (kvmap or {}).get("langs") if isinstance(kvmap, dict) else None
    report = {"built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "exported_at": exported_at,
              "counts": counts, "slugs": len(avail), "files": files, "errors": errors, "index_map_langs": expected,
              "match": (None if expected is None else {l: counts.get(l, 0) == n for l, n in expected.items()})}
    write(out, "/mirror.json", json.dumps(report, ensure_ascii=False, indent=1))
    return report

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--cname", help="write a CNAME file (only at failover time)")
    ap.add_argument("--strict", action="store_true", help="exit 1 if counts differ from index:map")
    a = ap.parse_args()
    r = build(a.src, a.out, a.cname)
    print(json.dumps({k: r[k] for k in ("counts", "slugs", "files", "index_map_langs", "match")}, ensure_ascii=False))
    if r["errors"]: print(f"{len(r['errors'])} docs rejected (same rules as the worker)", file=sys.stderr)
    if a.strict and r["match"] and not all(r["match"].values()): sys.exit(1)
