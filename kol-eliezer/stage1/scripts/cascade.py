"""Tiered brain prototype: fast humble model routes; checker model answers from facts. Test data only."""
import time, re, json, sys
from llama_cpp import Llama
fast=Llama("llm/instruct-ours-q4.gguf",n_ctx=2048,n_threads=4,verbose=False)
slow=Llama("llm/dictalm17.gguf",n_ctx=4096,n_threads=4,verbose=False)
FACTS="""נתוני בדיקה (לא אמיתיים):
- יומן מחר: 10:00 פגישה עם רואת החשבון רחל. 13:00 מדידות בדירה בגבעתיים.
- לקוח רמת גן (משפחת לוי): הצעת מחיר 18,500 ש"ח אושרה. מבקשים להתחיל ביום ראשון. מקדמה עוד לא שולמה.
- תזכורות פתוחות: להזמין אריחים עד יום רביעי."""
SYS1="""אתה השכבה המהירה של אליעזר, עוזר קולי. אין לך גישה ליומן, ללקוחות או לכסף, ואתה לא סומך על הזיכרון שלך.
החזר שורה אחת בלבד, באחת משתי הצורות:
ענה: <תשובה קצרה> — רק לברכה, תודה, או חשבון פשוט.
בדוק: <מה צריך לבדוק> — לכל שאלה על יומן, לקוח, כסף, מועד, עובדה או בקשה לפעולה.
בספק, תמיד בדוק."""
SYS2="אתה השכבה הבודקת של אליעזר. ענה לאריאל בעברית מדוברת, במשפט אחד או שניים, רק לפי הנתונים שקיבלת. אם התשובה לא בנתונים, אמור שאין לך אותה. אל תמציא.\n\n"+FACTS
Q=["בוקר טוב אליעזר","מה יש לי מחר בבוקר?","הלקוח מרמת גן שילם כבר מקדמה?","כמה זה שלוש מאות ועשרים כפול שתיים?","מה מספר הטלפון של האינסטלטור?","תזכיר לי מה צריך להזמין השבוע"]
rows=[]
for q in Q:
    t0=time.time()
    r=fast.create_chat_completion(messages=[{"role":"system","content":SYS1},{"role":"user","content":q}],max_tokens=40,temperature=0.0)["choices"][0]["message"]["content"].strip()
    t1=time.time()-t0
    if r.startswith("ענה"):
        row=dict(q=q,route="מהיר",first_sound_s=round(t1,2),final_s=round(t1,2),tier1=r,answer=r.split(":",1)[-1].strip())
    else:
        o=slow.create_chat_completion(messages=[{"role":"system","content":SYS2},{"role":"user","content":q}],max_tokens=220,temperature=0.2)["choices"][0]["message"]["content"]
        ans=o.split("</think>")[-1].strip()
        row=dict(q=q,route="בודק",first_sound_s=round(t1,2),final_s=round(time.time()-t0,2),tier1=r,answer=ans)
    rows.append(row); print(json.dumps(row,ensure_ascii=False),flush=True)
json.dump(rows,open(sys.argv[1],"w"),ensure_ascii=False,indent=1)
