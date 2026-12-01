# news-mirror: מראה סטטית של 27news

- `build.py`: מחולל (Python, stdlib בלבד). מקבל JSON של כתבות ובונה אתר סטטי בכתובות זהות לאתר החי. אימות המסמכים זהה ל-`normDoc` בוורקר.
- `export_kv.py`: ייצוא חסכוני מ-KV (list + bulk get). הטוקן נלקח רק מ-`CF_API_TOKEN` בסביבה.
- `tests/test_build.py`: בדיקה על 3 כתבות דמה (`tests/sample_export.json`).
- `FAILOVER.md`: איך עוברים למראה וחוזרים, ומי מחליט.
- `.github/workflows/news-mirror.yml` (בשורש הריפו): ייצוא → בנייה → GitHub Pages, פעם ביום.

```bash
python3 news-mirror/tests/test_build.py
CF_API_TOKEN=... python3 news-mirror/export_kv.py export.json
python3 news-mirror/build.py export.json site --strict
```

ריצה ראשונה (1.12.2026, 21:58 UTC): 1,002 מפתחות, 1,003 קריאות, 178 כתבות. נבנו he 178, en 178, ru 169, fr 169, es 169, ar 139, זהה ל-`index:map`. 1,092 קבצים, 18MB, אפס מסמכים שנדחו.
