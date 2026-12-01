"""Run: python3 news-mirror/tests/test_build.py  (builds the 3 dummy stories and checks the output)."""
import json, os, sys, tempfile, xml.dom.minidom
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import build

out = os.path.join(tempfile.mkdtemp(), "site")
r = build.build(os.path.join(HERE, "sample_export.json"), out)
ok = lambda c, m: (print(("PASS " if c else "FAIL ") + m), c)[1]
res = [
    ok(r["counts"] == {"he": 3, "en": 2, "ar": 1}, f"counts {r['counts']}"),
    ok(r["match"] and all(r["match"].values()), f"matches index:map {r['match']}"),
    ok(len(r["errors"]) == 1 and r["errors"][0]["lang"] == "ru", "short ru doc rejected like the worker"),
]
for p in ["index.html", "en/index.html", "ar/index.html", "article/test-one.html", "en/article/test-one.html", "ar/article/test-one.html",
          "article/test-three.html", "desk/a1.html", "en/desk/c1.html", "desk/deep.html", "feed.xml", "rss.xml", "en/feed.xml",
          "sitemap.xml", "sitemap-he.xml", "sitemap-en.xml", "llms.txt", "robots.txt", "404.html", ".nojekyll"]:
    res.append(ok(os.path.isfile(os.path.join(out, p)), "exists /" + p))
res.append(ok(not os.path.exists(os.path.join(out, "ru/article/test-three.html")), "rejected doc not built"))
for p in ["feed.xml", "en/feed.xml", "sitemap.xml", "sitemap-he.xml"]:
    xml.dom.minidom.parse(os.path.join(out, p)); res.append(ok(True, "valid XML /" + p))
he = open(os.path.join(out, "article/test-one.html"), encoding="utf-8").read()
res += [ok('dir="rtl"' in he and '<link rel="canonical" href="https://news.esh27.com/article/test-one">' in he, "he article rtl + canonical"),
        ok('hreflang="en" href="https://news.esh27.com/en/article/test-one"' in he, "hreflang to en"),
        ok("<h2>כותרת ביניים</h2>" in he and "<strong>מודגש</strong>" in he, "markdown rendered"),
        ok('"@type": "NewsArticle"' in he, "JSON-LD")]
sm = open(os.path.join(out, "sitemap-en.xml")).read()
res.append(ok(sm.count("/en/article/") == 2, "en sitemap has 2 articles"))
idx = open(os.path.join(out, "index.html"), encoding="utf-8").read()
res.append(ok(idx.index("test-one") < idx.index("test-two") < idx.index("test-three"), "home sorted newest first"))
import subprocess
res.append(ok(subprocess.run(["grep","-rl","SECRET-DRAFT",out]).returncode==1, "pending: drafts never reach the site"))
print(f"{sum(res)}/{len(res)} passed")
sys.exit(0 if all(res) else 1)
