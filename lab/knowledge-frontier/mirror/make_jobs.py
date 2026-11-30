import os
D = os.path.dirname(os.path.abspath(__file__))
M = {"s135":"HuggingFaceTB/SmolLM2-135M-Instruct","s360":"HuggingFaceTB/SmolLM2-360M-Instruct","q05":"Qwen/Qwen2.5-0.5B-Instruct","q15":"Qwen/Qwen2.5-1.5B-Instruct","s17":"HuggingFaceTB/SmolLM2-1.7B-Instruct"}
R = {"A29": (29,"poem"), "B29": (29,"note"), "A41": (41,"poem")}
src = open(os.path.join(D, "core.py")).read()
os.makedirs(os.path.join(D, "jobs"), exist_ok=True)
for mk, mid in M.items():
    for rk, (seed, tpl) in R.items():
        open(os.path.join(D, "jobs", f"mirror_{mk}_{rk}.py"), "w").write(src.replace("@MID@", mid).replace("@SEED@", str(seed)).replace("@TPL@", tpl))
