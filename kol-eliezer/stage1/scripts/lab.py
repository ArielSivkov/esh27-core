import sys, time, json, subprocess
from pathlib import Path
import soundfile as sf
sys.path.insert(0,"src")
from blue_onnx import BlueTTS, load_voice_style
out=Path(sys.argv[1]); out.mkdir(parents=True,exist_ok=True)
F=["maya","noa","lily","tamar","shira","yael","emma","sara"]; M=["adam","daniel","david","jonathan","ethan","michael","ariel"]
S1="שלום אריאל, כאן אליעזר. הלקוח מרמת גן אישר את הצעת המחיר."
FILL={"rega":"רגע, תן לי לבדוק.","mistakel":"שנייה, אני מסתכל ביומן.","od":"עוד רגע, אני בודק מול המקור.","lo_batuach":"אני לא בטוח, אז אני בודק לפני שאני עונה."}
tts=BlueTTS(onnx_dir="bluev3_onnx/onnx",style_json="bluev3_onnx/voices/daniel.json"); tts.synthesize("בדיקה.",lang="he")
meta=[]
def save(name,a,sr):
    w=out/f"{name}.wav"; sf.write(w,a,sr); subprocess.run(["ffmpeg","-loglevel","error","-y","-i",str(w),"-b:a","64k",str(out/f"{name}.mp3")]); w.unlink()
for v in F+M:
    st=load_voice_style([f"bluev3_onnx/voices/{v}.json"])
    t=time.time(); a,sr=tts.synthesize(S1,lang="he",style=st); dt=time.time()-t
    save(f"voice_{v}",a,sr); meta.append(dict(voice=v,gender="f" if v in F else "m",gen_s=round(dt,2),audio_s=round(len(a)/sr,2))); print(meta[-1],flush=True)
for sp in (0.85,1.15):
    a,sr=tts.synthesize(S1,lang="he",speed=sp); save(f"speed_daniel_{sp}",a,sr)
for k,txt in FILL.items():
    a,sr=tts.synthesize(txt,lang="he"); save(f"filler_{k}",a,sr)
json.dump(dict(voices=meta,sentence=S1,fillers=FILL),open(out/"lab.json","w"),ensure_ascii=False)
