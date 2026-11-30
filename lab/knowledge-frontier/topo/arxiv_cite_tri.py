# Triangles at arXiv-category level: citing arXiv work -> set of arXiv categories of the arXiv works it cites (>=2 cites per cat). Symmetric IPF null.
import os, json, random, itertools, collections, time, numpy as np, pyarrow.parquet as pq, pyarrow.compute as pc, pandas as pd
from huggingface_hub import HfApi, hf_hub_download, HfFileSystem
R="Mearman/OpenAlex"; t0=time.time(); api=HfApi()
files=api.list_repo_files(R,repo_type="dataset")
ext=sorted(f for f in files if f.startswith("data/works/external_ids/"))
W={}  # work_id -> arxiv id
for k,f in enumerate(ext):
    p=hf_hub_download(R,f,repo_type="dataset",local_dir="oa_ext"); t=pq.read_table(p,columns=["work_id","source","value"]); os.remove(p)
    t=t.filter(pc.and_(pc.equal(t["source"],"doi"),pc.match_substring(pc.utf8_lower(t["value"]),"10.48550/arxiv.")))
    for w,v in zip(t["work_id"].to_pylist(),t["value"].to_pylist()): W[w]=v.lower().split("arxiv.")[-1]
    if k%200==0: print("ext",k,len(W),round(time.time()-t0),flush=True)
need=set(W.values()); cats={}; hfs=HfFileSystem()
for f in sorted(hfs.ls("datasets/librarian-bots/arxiv-metadata-snapshot/data",detail=False)):
    if f.endswith(".parquet"):
        with hfs.open(f,"rb",block_size=8*2**20) as h: t=pq.read_table(h,columns=["id","categories"])
        for a,c in zip(t["id"].to_pylist(),t["categories"].to_pylist()):
            if a.lower() in need: cats[a.lower()]=c.split()
WC={w:cats[a] for w,a in W.items() if a in cats}
print("arxiv works in OpenAlex",len(W),"with cats",len(WC),flush=True)
rw=sorted(f for f in files if f.startswith("data/works/referenced_works/")); random.seed(27)
P=[]
for f in random.sample(rw,400):
    p=hf_hub_download(R,f,repo_type="dataset",local_dir="oa_refs"); t=pq.read_table(p).to_pandas(); os.remove(p)
    t=t[t.work_id.isin(WC.keys()) & t.referenced_work_id.isin(WC.keys())]
    for a,g in t.groupby("work_id"):
        c=collections.Counter(x for b in g.referenced_work_id for x in WC[b])
        s=tuple(sorted(k for k,v in c.items() if v>=2))
        if s: P.append(s)
N=len(P); cnt=collections.Counter(); pair=collections.Counter()
for p in P: cnt.update(p); pair.update(itertools.combinations(p,2))
def m2(x,y): n=pair[tuple(sorted((x,y)))]; return np.array([[N-cnt[x]-cnt[y]+n,cnt[y]-n],[cnt[x]-n,n]],float)
def ipf(a,b,c):
    A,B,C=m2(a,b),m2(a,c),m2(b,c); X=np.ones((2,2,2))*N/8
    for _ in range(500):
        X*=(A/X.sum(2))[:,:,None]; X*=(B/X.sum(1))[:,None,:]; X*=(C/X.sum(0))[None,:,:]
    return X[1,1,1]
def obs(t): t=set(t); return sum(1 for p in P if t<=set(p))
strong=[e for e,w in pair.items() if w>=300]; adj=collections.defaultdict(set)
for a,b in strong: adj[a].add(b); adj[b].add(a)
tris=sorted({tuple(sorted((a,b,c))) for a,b in strong for c in adj[a]&adj[b]})
random.seed(1); samp=random.sample(tris,min(2000,len(tris)))
tc=collections.Counter()
for p in P:
    if len(p)>=3:
        for t in itertools.combinations(p,3): tc[t]+=1
ratios=np.array([(tc[t]+.5)/(ipf(*t)+.5) for t in samp])
res={"citing_arxiv_works":N,"strong_pairs":len(strong),"triangles":len(tris),"ratio_median_sample2000":round(float(np.median(ratios)),3),"checks":{}}
for t in [("cond-mat.stat-mech","physics.bio-ph","quant-ph"),("math.CO","math.NT","math.RT"),("physics.bio-ph","q-bio.NC","quant-ph")]:
    t=tuple(sorted(t)); e=ipf(*t); r=(tc[t]+.5)/(e+.5)
    res["checks"]["+".join(t)]={"pairs":[pair[x] for x in itertools.combinations(t,2)],"obs":tc[t],"exp":round(e,1),"ratio":round(r,3),"pct_lower_in_sample":round(float((ratios<r).mean()),3)}
res["seconds"]=round(time.time()-t0); print(json.dumps(res,indent=1)); json.dump(res,open("arxiv_cite_tri_out.json","w"),indent=1)
