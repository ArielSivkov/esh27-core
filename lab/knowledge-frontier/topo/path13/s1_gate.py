# Path 1+3, step 1 (cheap gate). Pre-registered in PREREG_path13.md. Co-listing sets of all arXiv papers (public metadata).
# Naive finder = pooled IPF triple test. Shuffle = keep each paper's primary category and number of cross-lists, redeal secondaries within primary.
import os, subprocess, sys
os.environ["HF_HUB_DISABLE_XET"]="1"
subprocess.run([sys.executable,"-m","pip","-q","install","huggingface_hub","pyarrow"],check=False)
import json, itertools, collections, time, numpy as np, pyarrow.parquet as pq
from huggingface_hub import HfFileSystem
t0=time.time(); hfs=HfFileSystem(); papers=[]
for f in sorted(hfs.ls("datasets/librarian-bots/arxiv-metadata-snapshot/data",detail=False)):
    if f.endswith(".parquet"):
        with hfs.open(f,"rb",block_size=8*2**20) as h: t=pq.read_table(h,columns=["categories"])
        papers+= [c.split() for c in t["categories"].to_pylist() if c]
allc=sorted({c for p in papers for c in p}); ci={c:i for i,c in enumerate(allc)}
prim=np.array([ci[p[0]] for p in papers],np.int16); sec=[[ci[c] for c in p[1:]] for p in papers]
print("papers",len(papers),"cats",len(allc),round(time.time()-t0),flush=True)
np.seterr(all="ignore")
def ipf_c(N,cx,cy,cz,nxy,nxz,nyz):
    A=np.array([[N-cx-cy+nxy,cy-nxy],[cx-nxy,nxy]],float); B=np.array([[N-cx-cz+nxz,cz-nxz],[cx-nxz,nxz]],float); C=np.array([[N-cy-cz+nyz,cz-nyz],[cy-nyz,nyz]],float)
    X=np.ones((2,2,2))*N/8
    for _ in range(300):
        X*=(A/X.sum(2))[:,:,None]; X*=(B/X.sum(1))[:,None,:]; X*=(C/X.sum(0))[None,:,:]
    return float(X[1,1,1])
def analyse(P,minpair=300,minexp=20):
    N=len(P); cnt=collections.Counter(); pair=collections.Counter(); tri=collections.Counter()
    for p,w in P.items():
        for c in p: cnt[c]+=w
        if len(p)>=2:
            for e in itertools.combinations(p,2): pair[e]+=w
        if 3<=len(p)<=40:
            for e in itertools.combinations(p,3): tri[e]+=w
    N=sum(P.values()); strong={e for e,w in pair.items() if w>=minpair}; adj=collections.defaultdict(set)
    for a,b in strong: adj[a].add(b); adj[b].add(a)
    tris={tuple(sorted((a,b,c))) for a,b in strong for c in adj[a]&adj[b]}; out={}
    for t in tris:
        x,y,z=t; e=ipf_c(N,cnt[x],cnt[y],cnt[z],pair[(x,y)],pair[(x,z)],pair[(y,z)])
        if e>=minexp: out[t]=(tri[t],e,(tri[t]+.5)/(e+.5))
    return out
def sets(secs): return collections.Counter(tuple(sorted({int(p)}|set(s))) for p,s in zip(prim,secs))
def stats(r):
    v=np.array([x[2] for x in r.values()]); return {"n":len(v),"share_lt_0.5":round(float((v<0.5).mean()),4) if len(v) else None,"median":round(float(np.median(v)),4) if len(v) else None}
real=analyse(sets(sec)); R=stats(real); A=tuple(sorted(ci[c] for c in ("math.CO","math.NT","math.RT")))
R["A"]=[real[A][0],round(real[A][1],1),round(real[A][2],4)] if A in real else None; print("real",R,flush=True)
byp=collections.defaultdict(list)
for i,p in enumerate(prim):
    if sec[i]: byp[int(p)].append(i)
rng=np.random.default_rng(20261209); SH=[]; Anull=[]; lost=[]
for s in range(20):
    new=[[] for _ in papers]; drop=0
    for p,idx in byp.items():
        pool=np.array([c for i in idx for c in sec[i]]); rng.shuffle(pool); k=0
        for i in idx:
            n=len(sec[i]); d=set(pool[k:k+n].tolist()); k+=n; drop+=n-len(d); new[i]=list(d)
    r=analyse(sets(new)); st=stats(r); SH.append(st); lost.append(drop)
    if A in r: Anull.append([r[A][0],round(r[A][1],1),round(r[A][2],4)])
    print("shuffle",s,st,round(time.time()-t0),flush=True)
ms=float(np.mean([x["share_lt_0.5"] for x in SH]))
print("SUMMARY_JSON: "+json.dumps({"task":"path13_s1_gate","papers":len(papers),"real":R,"shuffle_share_mean":round(ms,4),"shuffle_share_minmax":[min(x["share_lt_0.5"] for x in SH),max(x["share_lt_0.5"] for x in SH)],
 "shuffle_median_mean":round(float(np.mean([x["median"] for x in SH])),4),"ratio_shuffle_to_real":round(ms/R["share_lt_0.5"],3) if R["share_lt_0.5"] else None,
 "A_in_shuffles":Anull[:20],"labels_lost_to_duplicates_mean":float(np.mean(lost)),"seconds":round(time.time()-t0)}))
