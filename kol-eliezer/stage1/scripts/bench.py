import sys, time, json, glob, numpy as np, soundfile as sf, sherpa_onnx
out=sys.argv[1]; d="stt/sherpa-onnx"
r=sherpa_onnx.OnlineRecognizer.from_transducer(tokens=f"{d}/tokens.txt",encoder=f"{d}/encoder.int8.onnx",decoder=f"{d}/decoder.int8.onnx",joiner=f"{d}/joiner.int8.onnx",model_type="zipformer2",num_threads=4)
for f in sorted(glob.glob(out+"/bluev3_*.wav")):
    a,sr=sf.read(f,dtype="float32",always_2d=True); a=a.mean(axis=1)
    t0=time.time(); s=r.create_stream(); s.accept_waveform(sr,a); s.accept_waveform(sr,np.zeros(int(1.5*sr),dtype=np.float32)); s.input_finished()
    while r.is_ready(s): r.decode_stream(s)
    res=r.get_result(s); txt=res if isinstance(res,str) else getattr(res,"text",str(res))
    print("STT",f.split("/")[-1],"audio_s",round(len(a)/sr,2),"decode_s",round(time.time()-t0,2),"|",txt,flush=True)
try:
    from llama_cpp import Llama
except Exception as e:
    print("LLM skipped:",e); sys.exit()
t0=time.time(); llm=Llama("llm/dictalm17.gguf",n_ctx=2048,n_threads=4,verbose=False); print("LLM load_s",round(time.time()-t0,2))
msgs=[{"role":"system","content":"אתה אליעזר, עוזר קולי של אריאל. ענה בעברית, במשפט אחד או שניים קצרים."},{"role":"user","content":"הלקוח מרמת גן אישר את הצעת המחיר. מה הצעד הבא?"}]
for k in range(2):
    t0=time.time(); first=None; n=0; txt=""
    for ch in llm.create_chat_completion(messages=msgs,max_tokens=200,temperature=0.6,stream=True):
        dl=ch["choices"][0]["delta"].get("content")
        if dl:
            n+=1; txt+=dl
            if first is None: first=time.time()-t0
    dt=time.time()-t0
    print("LLM run",k,"first_token_s",round(first,2),"tokens",n,"total_s",round(dt,2),"tok/s",round(n/dt,1)); print(txt,flush=True)
