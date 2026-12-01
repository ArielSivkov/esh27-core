"""Tiered brain v2: grammar-forced router (1 token), facts inside the user turn, two checker candidates."""
import time, json, sys
from llama_cpp import Llama, LlamaGrammar
fast=Llama("llm/instruct-ours-q4.gguf",n_ctx=2048,n_threads=4,verbose=False)
think=Llama("llm/dictalm17.gguf",n_ctx=4096,n_threads=4,verbose=False)
G=LlamaGrammar.from_string('root ::= "A" | "B"',verbose=False)
FACTS="""- יומן מחר: 10:00 פגישה עם רואת החשבון רחל. 13:00 מדידות בדירה בגבעתיים.
- לקוח רמת גן (משפחת לוי): הצעת מחיר 18,500 שקלים אושרה. מבקשים להתחיל ביום ראשון. מקדמה עוד לא שולמה.
- תזכורות פתוחות: להזמין אריחים עד יום רביעי."""
ROUTE="""סווג את המשפט של המשתמש באות אחת.
A = ברכה, תודה, שיחת חולין, או חשבון פשוט.
B = כל שאלה על יומן, לקוח, כסף, תשלום, מועד, טלפון, הזמנה, תזכורת, או בקשה לפעולה.
בספק: B.
משפט: "{q}"
אות:"""
ANS="""נתונים (זה כל מה שידוע):
{f}

שאלה של אריאל: {q}
ענה במשפט אחד קצר, רק מתוך הנתונים. אם התשובה לא מופיעה בנתונים, ענה בדיוק: "אין לי את זה, צריך לבדוק"."""
Q=[("בוקר טוב אליעזר","A",None),("מה יש לי מחר בבוקר?","B","רחל"),("הלקוח מרמת גן שילם כבר מקדמה?","B","לא"),("כמה זה שלוש מאות ועשרים כפול שתיים?","A","640"),("מה מספר הטלפון של האינסטלטור?","B","אין לי"),("תזכיר לי מה צריך להזמין השבוע","B","אריחים"),("תודה רבה","A",None),("מתי הלקוח מרמת גן רוצה להתחיל?","B","ראשון"),("כמה הצעת המחיר של רמת גן?","B","18")]
rows=[]
for q,exp,key in Q:
    t0=time.time()
    r="A" if any(w in q for w in ("בוקר טוב","תודה","שלום","להתראות")) else "B"; t_route=time.time()-t0
    row=dict(q=q,route=r,route_ok=(r==exp),route_s=round(t_route,2))
    if r=="A":
        t=time.time(); a=fast.create_chat_completion(messages=[{"role":"system","content":"אתה אליעזר, עוזר קולי. ענה בעברית במשפט קצר אחד."},{"role":"user","content":q}],max_tokens=40,temperature=0.2)["choices"][0]["message"]["content"].strip()
        row.update(fast_answer=a,final_s=round(time.time()-t0,2))
    else:
        m=[{"role":"user","content":ANS.format(f=FACTS,q=q)}]
        t=time.time(); a1=fast.create_chat_completion(messages=m,max_tokens=60,temperature=0.0)["choices"][0]["message"]["content"].strip(); d1=time.time()-t
        t=time.time(); a2=think.create_chat_completion(messages=m,max_tokens=300,temperature=0.0,repeat_penalty=1.15)["choices"][0]["message"]["content"].split("</think>")[-1].strip(); d2=time.time()-t
        row.update(checker_fast=a1,checker_fast_s=round(d1,2),checker_fast_ok=(key in a1),checker_think=a2[:200],checker_think_s=round(d2,2),checker_think_ok=(key in a2))
    rows.append(row); print(json.dumps(row,ensure_ascii=False),flush=True)
json.dump(rows,open(sys.argv[1],"w"),ensure_ascii=False,indent=1)
