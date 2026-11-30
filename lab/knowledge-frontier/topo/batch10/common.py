# Shared prelude of batch10 jobs: arXiv->arXiv citation sets by arXiv category (same pipeline as ../kaggle_arxiv_tri.py).
import os, subprocess, sys
os.environ["HF_HUB_DISABLE_XET"]="1"
subprocess.run([sys.executable,"-m","pip","-q","install","huggingface_hub","pyarrow","pandas"],check=False)
import json, itertools, collections, time, re, numpy as np, pyarrow.parquet as pq, pyarrow.compute as pc
from concurrent.futures import ThreadPoolExecutor
from huggingface_hub import HfApi, hf_hub_download, HfFileSystem
R="Mearman/OpenAlex"; t0=time.time(); files=HfApi().list_repo_files(R,repo_type="dataset"); OUT="/kaggle/working"
TA=("math.CO","math.NT","math.RT"); TB=("cond-mat.stat-mech","physics.bio-ph","quant-ph"); TC=("physics.bio-ph","q-bio.NC","quant-ph")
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
need=set(W.values()); cats={}; hfs=HfFileSystem()
for f in sorted(hfs.ls("datasets/librarian-bots/arxiv-metadata-snapshot/data",detail=False)):
    if f.endswith(".parquet"):
        with hfs.open(f,"rb",block_size=8*2**20) as h: t=pq.read_table(h,columns=["id","categories"])
        for a,c in zip(t["id"].to_pylist(),t["categories"].to_pylist()):
            if a.lower() in need: cats[a.lower()]=c.split()
allc=sorted({c for v in cats.values() for c in v}); ci={c:i for i,c in enumerate(allc)}
ids=np.array(sorted(w for w,a in W.items() if a in cats),np.int64)
catlist=[np.array([ci[c] for c in cats[W[int(w)]]],np.int16) for w in ids]
def year_of(a):
    m=re.match(r"^(\d{2})(\d{2})\.\d+",a)
    if m: y=int(m.group(1))
    else:
        m=re.search(r"/(\d{2})\d{5}",a); y=int(m.group(1)) if m else None
    return None if y is None else (1900+y if y>=90 else 2000+y)
years=np.array([year_of(W[int(w)]) or 0 for w in ids],np.int16)
print("works",len(W),"with cats",len(ids),round(time.time()-t0),flush=True)
def ref1(f):
    t=dl(f,["work_id","referenced_work_id"])
    if t is None: return None
    a=t["work_id"].to_numpy(); b=t["referenced_work_id"].to_numpy()
    ia=np.searchsorted(ids,a); ia[ia>=len(ids)]=0; ib=np.searchsorted(ids,b); ib[ib>=len(ids)]=0
    m=(ids[ia]==a)&(ids[ib]==b); return ia[m],ib[m]
EA=[];EB=[];failed=0
with ThreadPoolExecutor(4) as ex:
    for k,r in enumerate(ex.map(ref1,sorted(f for f in files if f.startswith("data/works/referenced_works/")))):
        if r is None: failed+=1; continue
        EA.append(r[0]); EB.append(r[1])
        if k%300==0: print("refs",k,round(time.time()-t0),flush=True)
EA=np.concatenate(EA); EB=np.concatenate(EB)
def build_P(ea,eb):
    sets=collections.defaultdict(set)
    for x,j in zip(ea.tolist(),eb.tolist()): sets[x].update(catlist[j].tolist())
    return sets
SETS=build_P(EA,EB); print("edges",len(EA),"citing",len(SETS),"failed",failed,round(time.time()-t0),flush=True)
def ipf_c(N,cx,cy,cz,nxy,nxz,nyz):
    A=np.array([[N-cx-cy+nxy,cy-nxy],[cx-nxy,nxy]],float); B=np.array([[N-cx-cz+nxz,cz-nxz],[cx-nxz,nxz]],float); C=np.array([[N-cy-cz+nyz,cz-nyz],[cy-nyz,nyz]],float)
    X=np.ones((2,2,2))*N/8
    for _ in range(300):
        X*=(A/X.sum(2))[:,:,None]; X*=(B/X.sum(1))[:,None,:]; X*=(C/X.sum(0))[None,:,:]
    return float(X[1,1,1])
def analyse(P,minpair=300,minexp=20,tris=None,maxset=40):
    """P: list of sorted category-index tuples. returns {triple:(obs,exp,ratio)} for triangles of strong pairs with exp>=minexp"""
    N=len(P); cnt=collections.Counter(); pair=collections.Counter()
    for p in P: cnt.update(p); pair.update(itertools.combinations(p,2))
    if tris is None:
        strong={e for e,w in pair.items() if w>=minpair}; adj=collections.defaultdict(set)
        for a,b in strong: adj[a].add(b); adj[b].add(a)
        tris={tuple(sorted((a,b,c))) for a,b in strong for c in adj[a]&adj[b]}
    tset=set(tris); tc=collections.Counter()
    for p in P:
        if 3<=len(p)<=maxset:
            for t in itertools.combinations(p,3):
                if t in tset: tc[t]+=1
    out={}
    for t in tris:
        x,y,z=t; e=ipf_c(N,cnt[x],cnt[y],cnt[z],pair[(x,y)],pair[(x,z)],pair[(y,z)])
        if e>=minexp: out[t]=(tc[t],e,(tc[t]+.5)/(e+.5))
    return out,N,cnt,pair
def idx(t): return tuple(sorted(ci[c] for c in t))
def pct_rank(rows,t):
    r=sorted(v[2] for v in rows.values()); q=rows[t][2] if t in rows else None
    return None if q is None else round(sum(x<q for x in r)/len(r),4)
def spearman(a,b):
    ra=np.argsort(np.argsort(a)).astype(float); rb=np.argsort(np.argsort(b)).astype(float); return float(np.corrcoef(ra,rb)[0,1])
def emit(d,private=None):
    if private is not None: json.dump(private,open(OUT+"/private.json","w"))
    d["seconds"]=round(time.time()-t0); d["edges"]=int(len(EA)); d["citing_works"]=len(SETS)
    print("SUMMARY_JSON: "+json.dumps(d))
P0=[tuple(sorted(s)) for s in SETS.values()]
T3={"A":idx(TA),"B":idx(TB),"C":idx(TC)}
def rep(rows,N=None):
    out={}
    for k,t in T3.items():
        out[k]=({"obs":rows[t][0],"exp":round(rows[t][1],1),"ratio":round(rows[t][2],4),"pct_low":pct_rank(rows,t)} if t in rows else "not testable (pairs<300 or exp<20)")
    return out
