import os
D = os.path.dirname(os.path.abspath(__file__)); src = open(f"{D}/core2.py").read()
FAM = {"s135":("HuggingFaceTB/SmolLM2-135M","HuggingFaceTB/SmolLM2-135M-Instruct"),"s360":("HuggingFaceTB/SmolLM2-360M","HuggingFaceTB/SmolLM2-360M-Instruct"),
       "q05":("Qwen/Qwen2.5-0.5B","Qwen/Qwen2.5-0.5B-Instruct"),"q15":("Qwen/Qwen2.5-1.5B","Qwen/Qwen2.5-1.5B-Instruct"),"s17":("HuggingFaceTB/SmolLM2-1.7B","HuggingFaceTB/SmolLM2-1.7B-Instruct")}
os.makedirs(f"{D}/jobs2", exist_ok=True)
for k, (b, i) in FAM.items():
    for seed, sk in ((29, "A29"), (41, "A41")):
        for kind, mid, st in (("base", b, "all"), ("inst", i, "new")):
            open(f"{D}/jobs2/add_{k}_{kind}_{sk}.py", "w").write(src.replace("@MID@", mid).replace("@SEED@", str(seed)).replace("@KIND@", kind).replace("@SET@", st))
