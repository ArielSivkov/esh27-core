# PREREG_predict_v0: draw 150 abstracts per primary category from papers submitted <=2018 (year from arXiv id), seed 29.
import os,sys,json,re,collections,numpy as np; os.environ["HF_HUB_DISABLE_XET"]="1"
from huggingface_hub import hf_hub_download, HfApi; import pyarrow.parquet as pq
S=sys.argv[1]; R="librarian-bots/arxiv-metadata-snapshot"; REV="c428226b689a0e17db2cd55265133b9eca15d97f"
def yr(a):
    m=re.match(r"^(\d{2})(\d{2})\.\d+",a)
    if m: y=int(m.group(1))
    else:
        m=re.search(r"/(\d{2})\d{5}",a); y=int(m.group(1)) if m else None
    return None if y is None else (1900+y if y>=90 else 2000+y)
files=sorted(f for f in HfApi().list_repo_files(R,repo_type="dataset",revision=REV) if f.startswith("data/") and f.endswith(".parquet"))
ids=[];prim=[];ab={}
for f in files:
    p=hf_hub_download(R,f,repo_type="dataset",revision=REV,cache_dir=S+'/arx'); t=pq.read_table(p,columns=["id","categories","abstract"])
    for a,c,b in zip(t["id"].to_pylist(),t["categories"].to_pylist(),t["abstract"].to_pylist()):
        y=yr(a)
        if y and y<=2018 and c and b: ids.append(a); prim.append(c.split()[0]); ab[a]=" ".join(b.split())
    os.remove(os.path.realpath(p))
cc=collections.Counter(prim); cats=sorted(c for c,v in cc.items() if v>=150)
by=collections.defaultdict(list)
for i,c in enumerate(prim):
    if c in cc and cc[c]>=150: by[c].append(i)
rng=np.random.default_rng(29); out={"cats":cats,"ids":[],"y":[],"abs":[]}
for k,c in enumerate(cats):
    for i in rng.choice(np.array(by[c]),150,replace=False): out["ids"].append(ids[int(i)]); out["y"].append(k); out["abs"].append(ab[ids[int(i)]])
json.dump(out,open(S+'/arx/draw29_le2018.json','w')); print(len(cats),len(out["ids"]))
