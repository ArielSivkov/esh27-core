# Reproduce the seed-28 draw locally (same code as stress_s4s5.py) and save its abstracts + labels.
import os,sys,json,collections,numpy as np; os.environ["HF_HUB_DISABLE_XET"]="1"
from huggingface_hub import hf_hub_download, HfApi; import pyarrow.parquet as pq
S=sys.argv[1]; R="librarian-bots/arxiv-metadata-snapshot"; REV="c428226b689a0e17db2cd55265133b9eca15d97f"
files=sorted(f for f in HfApi().list_repo_files(R,repo_type="dataset",revision=REV) if f.startswith("data/") and f.endswith(".parquet"))
ids=[];prim=[];ab={}
for f in files:
    p=hf_hub_download(R,f,repo_type="dataset",revision=REV,cache_dir=S+'/arx'); t=pq.read_table(p,columns=["id","categories","abstract"])
    ii=t["id"].to_pylist(); ids+=ii; prim+=[c.split()[0] if c else "" for c in t["categories"].to_pylist()]
    for a,b in zip(ii,t["abstract"].to_pylist()): ab[a]=b
    os.remove(os.path.realpath(p)); print(f,flush=True)
cc=collections.Counter(prim); cats=sorted(c for c,v in cc.items() if c and v>=1000); ci={c:i for i,c in enumerate(cats)}
by=collections.defaultdict(list)
for i,c in enumerate(prim):
    if c in ci: by[c].append(i)
rng=np.random.default_rng(28); ch={}
for c in cats:
    for i in rng.choice(np.array(by[c]),300,replace=False)[:150]: ch[ids[int(i)]]=ci[c]
out={"cats":cats,"ids":[a for a in ch if ab.get(a)],}
out["y"]=[ch[a] for a in out["ids"]]; out["abs"]=[" ".join(ab[a].split()) for a in out["ids"]]
json.dump(out,open(S+'/arx/draw28.json','w')); print(len(out["ids"]))
