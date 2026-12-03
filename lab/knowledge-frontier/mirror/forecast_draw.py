# forecast v1: two windows by arXiv id month: recent = last 12 months in snapshot, early = 24..13 months before. 150 per primary category per window.
import os,sys,json,re,collections,numpy as np; os.environ["HF_HUB_DISABLE_XET"]="1"
from huggingface_hub import hf_hub_download, HfApi; import pyarrow.parquet as pq
S=sys.argv[1]; SEED=int(sys.argv[2]); R="librarian-bots/arxiv-metadata-snapshot"; REV="c428226b689a0e17db2cd55265133b9eca15d97f"
def ym(a):
    m=re.match(r"^(\d{2})(\d{2})\.\d+",a); return (2000+int(m.group(1)))*12+int(m.group(2))-1 if m else None
files=sorted(f for f in HfApi().list_repo_files(R,repo_type="dataset",revision=REV) if f.startswith("data/") and f.endswith(".parquet"))
rows=[]
for f in files:
    p=hf_hub_download(R,f,repo_type="dataset",revision=REV,cache_dir=S+'/arx'); t=pq.read_table(p,columns=["id","categories","abstract"])
    for a,c,b in zip(t["id"].to_pylist(),t["categories"].to_pylist(),t["abstract"].to_pylist()):
        k=ym(a)
        if k and c and b: rows.append((a,k,c.split()[0],b))
    os.remove(os.path.realpath(p))
last=max(r[1] for r in rows); win={'recent':(last-11,last),'early':(last-23,last-12)}
out={'last_month':f"{last//12}-{last%12+1:02d}",'windows':{k:[f"{v[0]//12}-{v[0]%12+1:02d}",f"{v[1]//12}-{v[1]%12+1:02d}"] for k,v in win.items()}}
by={k:collections.defaultdict(list) for k in win}
for i,r in enumerate(rows):
    for k,(lo,hi) in win.items():
        if lo<=r[1]<=hi: by[k][r[2]].append(i)
cats=sorted(c for c in by['recent'] if len(by['recent'][c])>=150 and len(by['early'].get(c,[]))>=150); out['cats']=cats
rng=np.random.default_rng(SEED)
for k in win:
    ids=[];y=[];ab=[]
    for j,c in enumerate(cats):
        for i in rng.choice(np.array(by[k][c]),150,replace=False): ids.append(rows[i][0]); y.append(j); ab.append(" ".join(rows[i][3].split()))
    out[k]={'ids':ids,'y':y,'abs':ab}
json.dump(out,open(S+f'/arx/forecast_{SEED}.json','w')); print(out['last_month'],out['windows'],len(cats))
