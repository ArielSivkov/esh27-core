import sys,os
d=os.path.dirname(os.path.abspath(__file__)); out=sys.argv[1]; os.makedirs(out,exist_ok=True); c=open(d+"/../batch10/common.py").read()
for n in ["15","16","17","18","19","20","22","23","24"]: open(f"{out}/t{n}.py","w").write(c+"\n"+open(f"{d}/t{n}.py").read())
for f in ["t21.py","L1_law_sign.py","L2_law_sign_ms300.py"]: open(f"{out}/{f}","w").write(open(f"{d}/{f}").read())
