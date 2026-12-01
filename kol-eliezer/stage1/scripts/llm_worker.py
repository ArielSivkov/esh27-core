import sys, json
from llama_cpp import Llama
llm=Llama(sys.argv[1],n_ctx=2048,n_threads=4,verbose=False); print("READY",flush=True)
for line in sys.stdin:
    p=json.loads(line)["prompt"]
    t=llm.create_chat_completion(messages=[{"role":"user","content":p}],max_tokens=60,temperature=0.0)["choices"][0]["message"]["content"].strip()
    print(json.dumps({"text":t},ensure_ascii=False),flush=True)
