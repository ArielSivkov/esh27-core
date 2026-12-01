# 27news: תוכנית מעבר למראה (failover) וחזרה

עודכן 1.12.2026. **מי מחליט: אריאל בלבד.** סוכן או משימה אוטומטית לא מבצעים מעבר בלי אישור מפורש שלו בשיחה.

## המצב היום (נבדק ב-API, קריאה בלבד, 1.12)
| רכיב | ערך |
|---|---|
| Zone esh27.com | `45454454432ee57694862bdc0a338039` (Free, SSL = full) |
| Route | `b6574258e52e438a94c20f76e3813d60`: `news.esh27.com/*` → ורקר `esh27-news-live` |
| DNS | `e90a96cdecef832fb0abb9a8e650932f`: CNAME `news` → `esh27-news.pages.dev`, proxied |
| Pages ישן | `esh27-news`: הדומיין news.esh27.com **פעיל** עליו, פריסה אחרונה מ-1.11.2026 |

המשמעות: אם רק מסירים את ה-route, האתר לא נופל אבל מגיש את התוכן הישן מ-1.11. לכן צריך שהמראה תשב באחד משני היעדים שלהלן.

## מתי עוברים
אחד מאלה, למשך 10 דקות לפחות:
- `https://news.esh27.com/__status` לא עונה, או ש-20% ומעלה מהבקשות מחזירות 5xx (כמו ב-30.11: 504 על כשליש).
- קריאות KV מחזירות 429 עם קוד 10048 (המכסה היומית נגמרה). המכסה מתאפסת ב-00:00 UTC (02:00 שעון ישראל).

## מה עובד ומה לא במראה
עובד: דף בית בכל שפה, כל הכתבות בכתובות זהות (`/article/<slug>`, `/<lang>/article/<slug>`), דסקים (`/desk/a1`), RSS (`/feed.xml`, `/rss.xml`), `sitemap.xml` + `sitemap-<lang>.xml`, `llms.txt`, `robots.txt`.
לא עובד (דורש ורקר): `/admin`, טפסים (`/f/*`, `/tip`, `/report`), `/live`, `/corrections`, `/entity/*`, `/tenders`, `/api/*`. אלה מחזירים 404 עד החזרה.
עדכניות: התוכן הוא מהייצוא האחרון (פעם ביום, 00:23 UTC). כתבות שפורסמו אחרי הייצוא לא יופיעו עד החזרה.

## מסלול A: Cloudflare Pages כגיבוי חם (הכי מהיר, כ-30 שניות)
תנאי מוקדם: ה-workflow מרענן את פרויקט Pages `esh27-news` עם המראה (החלטה 3 בסוף). בלי זה, המסלול מגיש תוכן מ-1.11.

**מעבר:** מוחקים את ה-route. התנועה עוברת לבד ל-Pages, שכבר מחזיק את הדומיין.
- לוח הבקרה: esh27.com → Workers Routes → `news.esh27.com/*` → Remove.
- או API (בתוך `execute` של Cloudflare MCP):
```js
async () => cloudflare.request({ method: 'DELETE', path: '/zones/45454454432ee57694862bdc0a338039/workers/routes/b6574258e52e438a94c20f76e3813d60' })
```
**חזרה:** יוצרים את ה-route מחדש (ה-ID ישתנה, זה תקין):
```js
async () => cloudflare.request({ method: 'POST', path: '/zones/45454454432ee57694862bdc0a338039/workers/routes', body: { pattern: 'news.esh27.com/*', script: 'esh27-news-live' } })
```

## מסלול B: GitHub Pages (לא תלוי בכלל בוורקרים וב-KV של Cloudflare, כדקה)
תנאי מוקדם: ב-esh27-core, Settings → Pages → Source = GitHub Actions, ו-Custom domain = `news.esh27.com` (החלטה 2). GitHub מגיש לפי ה-Host, כך שהמראה מוכנה גם כשה-DNS עדיין מצביע ל-Cloudflare. "Enforce HTTPS" יישאר כבוי, וזה תקין: Cloudflare מצפין מול הגולש, ו-SSL=full מקבל את התעודה של GitHub.

**מעבר** (שני צעדים, באותו סדר):
1. מוחקים את ה-route (כמו במסלול A).
2. משנים את רשומת ה-DNS ל-GitHub, ומשאירים אותה proxied (כך השינוי חל תוך שניות ואין המתנה ל-TTL):
```js
async () => cloudflare.request({ method: 'PATCH', path: '/zones/45454454432ee57694862bdc0a338039/dns_records/e90a96cdecef832fb0abb9a8e650932f', body: { content: 'arielsivkov.github.io', proxied: true } })
```
**חזרה:**
```js
async () => {
  await cloudflare.request({ method: 'PATCH', path: '/zones/45454454432ee57694862bdc0a338039/dns_records/e90a96cdecef832fb0abb9a8e650932f', body: { content: 'esh27-news.pages.dev', proxied: true } });
  return cloudflare.request({ method: 'POST', path: '/zones/45454454432ee57694862bdc0a338039/workers/routes', body: { pattern: 'news.esh27.com/*', script: 'esh27-news-live' } });
}
```

## בדיקה אחרי כל מעבר (דקה)
```bash
for p in / /article/<slug-כלשהו> /en/ /feed.xml /sitemap.xml /llms.txt; do curl -s -o /dev/null -w "%{http_code} $p\n" "https://news.esh27.com$p"; done
curl -s https://news.esh27.com/mirror.json   # קיים רק במראה: מראה מתי נבנתה ומספר הכתבות לכל שפה
```
במראה כל השורות צריכות להחזיר 200, ו-`mirror.json` צריך להראות `match` = true בכל השפות. אחרי החזרה, `mirror.json` מחזיר 404 ו-`/__status` עונה.

## הייצוא היומי וחשבון המכסה
- `export_kv.py`: מעבר list אחד על `art:` (1–2 פעולות list), ואז bulk get של 100 מפתחות בכל בקשה. ב-1.12 זה היה 1,002 מפתחות, כלומר 1,003 קריאות כולל `index:map`. יש תקרה של 1,500 קריאות, והסקריפט עוצר מיד על 429 בלי ניסיונות חוזרים.
- מכסה חינמית: 100 אלף קריאות ביום. ב-1.12 עד 21:57 UTC נצרכו בכל החשבון כ-16.7 אלף, מהן 14,930 על ה-namespace של 27news.
- ה-build נכשל (`--strict`) אם מספר הכתבות לשפה שונה מ-`index:map.langs`. במקרה כזה הפריסה לא מתבצעת, והמראה הקודמת נשארת באוויר.

## החלטות פתוחות לאריאל
1. טוקן Cloudflare לקריאה בלבד (Workers KV Storage: Read) כ-secret בשם `CF_API_TOKEN` ב-esh27-core, ומיזוג `.github/workflows/news-mirror.yml` ל-main. בלי זה אין רענון יומי.
2. הפעלת GitHub Pages ב-esh27-core (Source = GitHub Actions, Custom domain = news.esh27.com). הריפו ציבורי, כך ש-Pages חינמי. זה מסלול B.
3. האם לרענן גם את פרויקט Pages הישן `esh27-news` (משתנה `DEPLOY_CF_PAGES=true` וטוקן `CF_PAGES_TOKEN` עם Pages:Edit). זה מסלול A, הכי מהיר, והוא לא משפיע על האתר החי כל עוד ה-route קיים.
4. (לטווח ארוך) להוסיף לוורקר fallback: כש-KV זורק שגיאה, להגיש את העמוד מהמראה במקום 504. זה פותר "גם וגם" בלי מעבר ידני, אבל זה שינוי בוורקר ולכן לא נעשה כאן.
5. esh27-vision: לבדוק למה קרא כ-306 אלף פעמים ב-30.11. הוא חולק את אותה מכסה יומית של החשבון עם 27news.

## אם esh27-core יהפוך לפרטי
GitHub Pages חינמי לא עובד מריפו פרטי. במקרה כזה מסלול B צריך ריפו ציבורי נפרד (למשל `esh27-news-mirror`) שמכיל **רק** את האתר הבנוי:
- ה-workflow נשאר ב-esh27-core הפרטי, ובמקום `deploy-pages` הוא דוחף את התיקייה `site/` לענף `gh-pages` של הריפו הציבורי, עם deploy key או fine-grained token שמוגבל לריפו הזה בלבד.
- את ה-Custom domain `news.esh27.com` מגדירים בריפו הציבורי. ב-DNS משנים רק את היעד, וגם הוא נשאר `arielsivkov.github.io`.
- יצירת הריפו והטוקן הן החלטה של אריאל.

## מה לא נכנס למראה
רק מפתחות `art:` נקראים ומתפרסמים, ורק כתבות עם `status: publish`. מפתחות `pending:` (טיוטות רגישות שעוד לא אושרו), `index:*`, `corrections` וכל השאר לא נקראים בכלל. גם `build.py` מתעלם מהם אם יופיעו בקובץ, ויש לכך בדיקה ב-`tests/test_build.py`. קובץ הייצוא נשמר מחוץ לריפו (ב-`.gitignore`), וב-workflow הוא קיים רק בזמן הריצה ולא נשמר כ-artifact.
