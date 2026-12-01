import sys, time, re, json, subprocess, numpy as np, soundfile as sf
sys.path.insert(0,"src")
import sherpa_onnx
from blue_onnx import BlueTTS
B=sys.argv[1]; out=sys.argv[2]; d=B+"/stt/sherpa-onnx"
rec=sherpa_onnx.OnlineRecognizer.from_transducer(tokens=f"{d}/tokens.txt",encoder=f"{d}/encoder.int8.onnx",decoder=f"{d}/decoder.int8.onnx",joiner=f"{d}/joiner.int8.onnx",model_type="zipformer2",num_threads=4)
W=subprocess.Popen([B+"/.venv/bin/python",sys.argv[3],B+"/llm/instruct-ours-q4.gguf"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True); W.stdout.readline()
def ask(p):
    W.stdin.write(json.dumps({"prompt":p},ensure_ascii=False)+"\n"); W.stdin.flush(); return json.loads(W.stdout.readline())["text"]
tts=BlueTTS(onnx_dir="bluev3_onnx/onnx",style_json="bluev3_onnx/voices/daniel.json"); tts.synthesize("בדיקה.",lang="he")
FACTS="""- יומן מחר: 10:00 פגישה עם רואת החשבון רחל. 13:00 מדידות בדירה בגבעתיים.
- לקוח רמת גן (משפחת לוי): הצעת מחיר 18,500 שקלים אושרה. מבקשים להתחיל ביום ראשון. מקדמה עוד לא שולמה.
- תזכורות פתוחות: להזמין אריחים עד יום רביעי."""
ANS="""נתונים (זה כל מה שידוע):
{f}

שאלה של אריאל: {q}
ענה במשפט אחד קצר, רק מתוך הנתונים. אם התשובה לא מופיעה בנתונים, ענה בדיוק: "אין לי את זה, צריך לבדוק"."""
Q=["מה יש לי מחר בבוקר?","מתי הלקוח מרמת גן רוצה להתחיל?","מה מספר הטלפון של האינסטלטור?"]
rows=[]
for i,q in enumerate(Q,1):
    a,sr=tts.synthesize(q,lang="he")
    T0=time.time(); s=rec.create_stream(); s.accept_waveform(sr,a.astype(np.float32)); s.accept_waveform(sr,np.zeros(int(1.5*sr),dtype=np.float32)); s.input_finished()
    while rec.is_ready(s): rec.decode_stream(s)
    r=rec.get_result(s); heard=r if isinstance(r,str) else r.text; t_stt=time.time()-T0
    t1=time.time(); txt=ask(ANS.format(f=FACTS,q=heard)); t_llm=time.time()-t1
    t2=time.time(); au,sr2=tts.synthesize(txt,lang="he"); t_tts=time.time()-t2
    sf.write(f"{out}/e2e_{i}.wav",au,sr2); subprocess.run(["ffmpeg","-loglevel","error","-y","-i",f"{out}/e2e_{i}.wav","-b:a","64k",f"{out}/e2e_{i}.mp3"])
    rows.append(dict(q=q,heard=heard,answer=txt,stt=round(t_stt,2),llm=round(t_llm,2),tts=round(t_tts,2),total=round(time.time()-T0,2))); print("ROW",json.dumps(rows[-1],ensure_ascii=False),flush=True)
json.dump(rows,open(out+"/e2e.json","w"),ensure_ascii=False,indent=1)
