import time,sys
from llama_cpp import Llama
SYS="אתה אליעזר, העוזר הקולי של אריאל, קבלן שיפוצים. ענה בעברית מדוברת, במשפט אחד קצר. אם חסר לך מידע, אמור שאין לך אותו."
Q=["מה יש לי מחר בבוקר?","הלקוח מרמת גן אישר את הצעת המחיר, מה הצעד הבא?","תזכיר לי להתקשר לרואת החשבון ביום חמישי.","כמה זה שלוש מאות ועשרים כפול שתיים?"]
for name,path,extra in [("instruct-OURS","llm/instruct-ours-q4.gguf","")]:
    llm=Llama(path,n_ctx=2048,n_threads=4,verbose=False)
    print("==",name, "| template:", (llm.metadata.get("tokenizer.chat_template") or "")[:60].replace("\n"," "))
    for q in Q:
        t=time.time(); r=llm.create_chat_completion(messages=[{"role":"system","content":SYS},{"role":"user","content":q+extra}],max_tokens=160,temperature=0.2,repeat_penalty=1.1)
        a=r["choices"][0]["message"]["content"]; n=r["usage"]["completion_tokens"]
        print(f"{time.time()-t:.1f}s {n}tok | {a[-170:]!r}",flush=True)
