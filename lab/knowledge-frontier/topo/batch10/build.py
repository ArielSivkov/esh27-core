# assembles each job into a single standalone script: python build.py OUTDIR
import sys, os
d=os.path.dirname(os.path.abspath(__file__)); out=sys.argv[1]; os.makedirs(out,exist_ok=True); c=open(d+"/common.py").read()
for n in ["01","02","03","04","05","06","07","09","10","11","12"]: open(f"{out}/t{n}.py","w").write(c+"\n"+open(f"{d}/t{n}.py").read())
open(f"{out}/t08.py","w").write(open(d+"/t08.py").read())
