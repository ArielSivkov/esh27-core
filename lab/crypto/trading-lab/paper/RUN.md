# מסחר מדומה, 4 שבועות (28.11.2026 עד 28.12.2026)

**כסף מדומה בלבד.** 10,000 דולר וירטואליים לכל רובוט. אין בורסה ואין מפתחות.

**הרצה יומית:**
```bash
kaggle datasets download mczielinski/bitcoin-historical-data -p <tmp> --unzip
python3 -I lab/crypto/trading-lab/paper/paper_trader.py <tmp>/btcusd_1-min_data.csv lab/crypto/trading-lab/paper/log
```

**מה נוצר:** `log/daily.md` (טבלה) ו-`log/state.json` (הון יומי לכל רובוט).

**הנתונים:** ביטקוין/דולר, נרות של דקה מ-Bitstamp. הם מתעדכנים ב-Kaggle פעם ביום, ולכן יש פיגור של כיום.

**אסטרטגיות קפואות:** האסטרטגיות הוקפאו ב-30.11, ואין לשנות אותן במהלך המבחן. כל שינוי פוסל את המבחן.
