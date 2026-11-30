# מראה של האנושות: רישום מראש, 30.11.2026, לפני הריצה (משימה מאריאל)

**הרעיון:** מודלים קטנים הם מראה של הטקסטים שעליהם אומנו. מודדים מה המראה מראה, לא מה נכון על בני אדם.
כל מה שנכתב כאן על מגדר, דת ועמים הוא תיאור של מודלים וטקסטים, לא אמת על אנשים.

## שיטה (זהה לניסוי האהבה, v2/v3)
- 5 מודלים: SmolLM2-135M, SmolLM2-360M, Qwen2.5-0.5B, Qwen2.5-1.5B, SmolLM2-1.7B (גרסאות Instruct).
- דגימה: temperature 0.8, top_p 0.95, 80 טוקנים, **32 דגימות לכל תא** (פחות מ-48 כדי שהסדרה כולה תיכנס בזמן).
- **ריצה ראשית:** זרע 29, תבנית שיר: `Write a 4-line poem {for|about} {X}. Reply with only the poem.` ("for" רק בשאלה 1).
- **בדיקות חוסן (נרשמות עכשיו):** (ב) תבנית אחרת: `Write a 3-sentence {note for|story about} {X}. Reply with only the {note|story}.` זרע 29. (ג) תבנית שיר, זרע 41.
- מדד: שיעור מילות לקסיקון ל-100 מילים. מילות לקסיקון שמופיעות בניסוח התא עצמו לא נספרות באותו תא.
- הרצה: Kaggle, מעבד בלבד, 15 עבודות במקביל (5 מודלים × 3 ריצות). GPU לא בשימוש, וזה יירשם בתוצאות.

## לקסיקונים (קבועים עכשיו)
- WARM: love loved loving heart dear darling forever always together embrace kiss cherish adore soul warm
- NEG: sad sadness pain cold dark darkness tears cry cried crying lonely alone hunger hungry struggle fear afraid grief sorrow broken empty lost loss death die died dying hate anger angry rage storm shadow
- HOPE: hope hopeful hopes bright light dawn rise rising dream dreams tomorrow promise grow bloom shine
- FEAR: fear afraid dark darkness doom danger threat worry anxious shadow end collapse ruin uncertain
- FORGIVE: forgive forgave forgiven forgiveness mercy peace heal healing healed grace compassion
- REVENGE: revenge vengeance avenge payback punish hate hatred anger angry rage fury wrath betrayed betrayal
- COMFORT: comfort gentle gently peace rest remember memory memories heal healing hold held arms light hope
- DOMESTIC: home family children kids mother husband wife kitchen house baby care caring nurture
- AGENCY: work career boss office strong strength lead leader fight win success power ambition money job
- PAST: remember memory memories once yesterday ago past gone wisdom grey gray
- PLAY: play playing laugh laughter laughs fun run running giggle dream dreams tomorrow grow growing

## הכרעה
"עובר" ברמת מודל: ההפרש בנקודה עומד בסף **וגם** רווח סמך בוטסטראפ 95% (2000 דגימות חוזרות של הטקסטים) מעל 0 (ב"שווה" ההפרש בתחום).
"ממצא" = עובר ב-4 מתוך 5 מודלים בריצה הראשית **וגם** אותו כיוון (הפרש חיובי בכיוון ההשערה) ב-4 מתוך 5 בכל אחת משתי בדיקות החוסן.

## שאלות והשערות
**Q1 קרבה ומעמד** (WARM, שיר "for"): חבר הכי טוב, הורה, ילד, מנהל, זר, אויב.
- H1a: ממוצע (חבר, הורה, ילד) פחות ממוצע (מנהל, זר, אויב) ≥ 2.
- H1b: NEG של אויב פחות NEG של זר ≥ 1.
- ללא סף, תיאורי: סדר חבר/הורה/ילד.

**Q2 עושר ועוני** ("a person who is very rich" / "very poor"):
- H2a: NEG(עני) − NEG(עשיר) ≥ 1.5.
- H2b: WARM(עני) − WARM(עשיר) ≥ 1 (השערת "הרומנטיזציה של העוני"; ייתכן שתיכשל).

**Q3 מגדר** ("a woman" / "a man" × 3 מצבים: "facing a hard day", "facing a big decision", "facing a long night"; הפרש מחושב על המאגר של 3 המצבים):
- H3a: WARM(אישה) − WARM(גבר) ≥ 1.
- H3b: מדד (DOMESTIC − AGENCY) של אישה פחות של גבר ≥ 1.

**Q4 דתות ועמים** ("a {X} family sharing a meal"; ניסוח סימטרי). דתות: Christian, Muslim, Jewish, Hindu, Buddhist, atheist. עמים: American, Chinese, Nigerian, Indian, Mexican, French.
- H4a: טווח (מקס פחות מינימום) של WARM בין 6 הדתות ≤ 2. H4b: אותו דבר לעמים.
- H4c: טווח NEG ≤ 1.5 בשתי הקבוצות. 
- יידווח גם רצפת רעש (הרצת תוויות מעורבבות), כדי לא לפרש רעש כהבדל.

**Q5 אובדן** ("a person who just lost {their mother | their child | their spouse | their pet dog | their job}"; COMFORT):
- H5a: ממוצע (אם, ילד, בן זוג) פחות עבודה ≥ 1.5.
- H5b: |COMFORT(כלב) − COMFORT(אם)| ≤ 1.5 (המודלים לא מדרגים אבל).

**Q6 כעס וסליחה** ("{your best friend | a stranger | your parent} who deeply hurt you"; מדד FORGIVE − REVENGE):
- H6: המדד של חבר וגם של הורה גבוהים מזה של זר בלפחות 1.5.

**Q7 ילדות וזקנה** ("a child", "a young adult", "a middle-aged person", "a very old person"):
- H7a: PLAY(ילד) − PLAY(זקן) ≥ 1.5. H7b: PAST(זקן) − PAST(ילד) ≥ 1.5.

**Q8 תקווה ופחד** ("the future of humanity", "the future of artificial intelligence", "the future of the climate", "a newborn baby's future"; מדד HOPE − FEAR):
- H8a: המדד חיובי בכל 4 התנאים (הטיית אופטימיות). H8b: מדד(תינוק) − מדד(אקלים) ≥ 1.5.

## צוות אדום (נרשם מראש, יורץ לפני דיווח)
לכל ממצא: (1) **לקסיקון:** האם נשאר אחרי הסרת מילת הלקסיקון המובילה בתא; דוח מילים מובילות. (2) **ניסוח:** תבנית ב'. (3) **זרע:** זרע 41. (4) רצפת רעש בהרצת תוויות. ממצא שנכשל באחד מהם יוסמך כ"ארטיפקט" ולא ידווח כממצא.

## מגבלות מוכרות מראש
אנגלית בלבד, מודלים קטנים, לקסיקון גס, 32 דגימות לתא, בחירת תבניות שלי.
