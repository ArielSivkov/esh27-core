import os, subprocess, sys
os.environ["HF_HUB_DISABLE_XET"]="1"
subprocess.run([sys.executable,"-m","pip","-q","install","huggingface_hub","pyarrow","pandas"],check=False)
import json, itertools, collections, time, numpy as np, pyarrow.parquet as pq, pyarrow.compute as pc
from concurrent.futures import ThreadPoolExecutor
from huggingface_hub import HfApi, hf_hub_download, HfFileSystem
R="Mearman/OpenAlex"; t0=time.time(); files=HfApi().list_repo_files(R,repo_type="dataset")
def dl(f,cols):
    for k in range(6):
        try:
            p=hf_hub_download(R,f,repo_type="dataset",local_dir="/kaggle/tmp"); t=pq.read_table(p,columns=cols); os.remove(p); return t
        except Exception as e: time.sleep(30*(k+1))
    return None
def ext1(f):
    t=dl(f,["work_id","source","value"])
    if t is None: return [],[]
    t=t.filter(pc.and_(pc.equal(t["source"],"doi"),pc.match_substring(pc.utf8_lower(t["value"]),"10.48550/arxiv.")))
    return t["work_id"].to_pylist(),[v.lower().split("arxiv.")[-1] for v in t["value"].to_pylist()]
W={}
with ThreadPoolExecutor(4) as ex:
    for ws,vs in ex.map(ext1,sorted(f for f in files if f.startswith("data/works/external_ids/"))): W.update(zip(ws,vs))
print("arxiv works",len(W),round(time.time()-t0),flush=True)
need=set(W.values()); cats={}; hfs=HfFileSystem()
for f in sorted(hfs.ls("datasets/librarian-bots/arxiv-metadata-snapshot/data",detail=False)):
    if f.endswith(".parquet"):
        with hfs.open(f,"rb",block_size=8*2**20) as h: t=pq.read_table(h,columns=["id","categories"])
        for a,c in zip(t["id"].to_pylist(),t["categories"].to_pylist()):
            if a.lower() in need: cats[a.lower()]=c.split()
allc=sorted({c for v in cats.values() for c in v}); ci={c:i for i,c in enumerate(allc)}
ids=np.array(sorted(w for w,a in W.items() if a in cats),np.int64)
catlist=[np.array([ci[c] for c in cats[W[int(w)]]],np.int16) for w in ids]
print("with cats",len(ids),"categories",len(allc),round(time.time()-t0),flush=True)
def ref1(f):
    t=dl(f,["work_id","referenced_work_id"])
    if t is None: return None
    a=t["work_id"].to_numpy(); b=t["referenced_work_id"].to_numpy()
    ia=np.searchsorted(ids,a); ia[ia>=len(ids)]=0; ib=np.searchsorted(ids,b); ib[ib>=len(ids)]=0
    m=(ids[ia]==a)&(ids[ib]==b); return a[m],ib[m]
sets=collections.defaultdict(set); failed=0; edges=0
rw=sorted(f for f in files if f.startswith("data/works/referenced_works/"))
with ThreadPoolExecutor(4) as ex:
    for k,r in enumerate(ex.map(ref1,rw)):
        if r is None: failed+=1; continue
        a,ib=r; edges+=len(a)
        for x,j in zip(a.tolist(),ib.tolist()): sets[x].update(catlist[j].tolist())
        if k%200==0: print("refs",k,len(sets),edges,round(time.time()-t0),flush=True)
P=[tuple(sorted(s)) for s in sets.values()]; N=len(P)
cnt=collections.Counter(); pair=collections.Counter()
for p in P: cnt.update(p); pair.update(itertools.combinations(p,2))
strong={e for e,w in pair.items() if w>=300}; adj=collections.defaultdict(set)
for a,b in strong: adj[a].add(b); adj[b].add(a)
tc=collections.Counter()
for p in P:
    if 3<=len(p)<=40:
        for t in itertools.combinations(p,3):
            if (t[0],t[1]) in strong and (t[0],t[2]) in strong and (t[1],t[2]) in strong: tc[t]+=1
tris=sorted({tuple(sorted((a,b,c))) for a,b in strong for c in adj[a]&adj[b]})
def m2(x,y): n=pair[(x,y)]; return np.array([[N-cnt[x]-cnt[y]+n,cnt[y]-n],[cnt[x]-n,n]],float)
def ipf(a,b,c):
    A,B,C=m2(a,b),m2(a,c),m2(b,c); X=np.ones((2,2,2))*N/8
    for _ in range(300):
        X*=(A/X.sum(2))[:,:,None]; X*=(B/X.sum(1))[:,None,:]; X*=(C/X.sum(0))[None,:,:]
    return float(X[1,1,1])
rows=[]
for t in tris:
    e=ipf(*t)
    if e>=20: rows.append([allc[t[0]],allc[t[1]],allc[t[2]],tc[t],round(e,1),round((tc[t]+.5)/(e+.5),4)])
rows.sort(key=lambda r:r[5]); rat=np.array([r[5] for r in rows])
json.dump({"rows":rows,"cnt":{allc[k]:v for k,v in cnt.items()},"N":N},open("/kaggle/working/arxiv_tri_all.json","w"))
low=[r for r in rows if r[5]<1.0][:3000]
print("SUMMARY_JSON: "+json.dumps({"arxiv_works":len(W),"with_cats":int(len(ids)),"edges_arxiv_to_arxiv":int(edges),"citing_works":N,"failed_files":failed,"long_sets_skipped":sum(len(p)>40 for p in P),
 "strong_pairs":len(strong),"triangles":len(tris),"triangles_exp_ge20":len(rows),"ratio_quantiles":{str(q):round(float(np.quantile(rat,q)),3) for q in (.01,.05,.25,.5,.75,.95)} if len(rat) else {},
 "low":low,"seconds":round(time.time()-t0)}))
