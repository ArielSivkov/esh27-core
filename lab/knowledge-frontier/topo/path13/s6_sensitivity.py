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

# Step 4 (same test as step 3, shuffle repaired so no labels are lost): planted holes with known truth. World W0 = one structure-free shuffle of arXiv co-listing (primary and number of cross-lists kept).
byp=collections.defaultdict(list)
for i,p in enumerate(prim):
    if sec[i]: byp[int(p)].append(i)
rng=np.random.default_rng(20261209)
def shuffle(secs):
    # redeal secondaries within primary, keeping every paper's number of secondaries: collisions (duplicate or equal to primary) are repaired by swaps
    new=[[] for _ in secs]; global LOST; LOST=0
    for p,idx in byp.items():
        pool=np.array([c for i in idx for c in secs[i]],dtype=np.int64); rng.shuffle(pool)
        own=np.repeat(np.arange(len(idx)),[len(secs[i]) for i in idx]); cur=[collections.Counter() for _ in idx]
        for s_,o in enumerate(own): cur[o][int(pool[s_])]+=1
        bad=[s_ for s_,o in enumerate(own) if cur[o][int(pool[s_])]>1 or pool[s_]==p]
        for s_ in bad:
            o=own[s_]; c=int(pool[s_])
            if not (cur[o][c]>1 or c==p): continue
            for _ in range(60):
                t=int(rng.integers(len(pool))); o2=own[t]; c2=int(pool[t])
                if o2==o or c2==p or c2==c or cur[o][c2]>0 or cur[o2][c]>0: continue
                pool[s_],pool[t]=c2,c; cur[o][c]-=1; cur[o][c2]+=1; cur[o2][c2]-=1; cur[o2][c]+=1; break
        k=0
        for j,i in enumerate(idx):
            n=len(secs[i]); d=set(pool[k:k+n].tolist())-{p}; LOST+=n-len(d); new[i]=list(d); k+=n
    return new
def tricount(secs,keys):
    c=collections.Counter()
    for p,s in zip(prim,secs):
        if len(s)>=2:
            for e in itertools.combinations(sorted({int(p)}|set(s)),3):
                if e in keys: c[e]+=1
    return c

# Step 6: planted-hole sensitivity. Planting by REPLACEMENT (the dropped label is swapped for a random other category, so each paper keeps its label count),
# three deficit strengths x three seeds, count >= 15. Same calibrated and naive detectors as step 4.
out=[]
for seed in (11,22,33):
    rng=np.random.default_rng(seed)
    W0=shuffle(sec); r0=analyse(sets(W0)); cand=[t for t,v in r0.items() if v[0]>=15]
    order=rng.permutation(len(cand)); planted=[]; used=set()
    for j in order:
        t=cand[j]; ps=set(itertools.combinations(t,2))
        if ps&used: continue
        planted.append(t); used|=ps
        if len(planted)==200: break
    pset=set(planted); controls=[t for t in cand if t not in pset and not (set(itertools.combinations(t,2))&used)]
    for q in (0.3,0.5,0.7):
        W1=[list(s) for s in W0]
        for i,(p,s) in enumerate(zip(prim,W1)):
            if len(s)>=2:
                full=sorted({int(p)}|set(s))
                for t in itertools.combinations(full,3):
                    if t in pset and rng.random()<q:
                        drop=[c for c in t if c!=int(p) and c in W1[i]]
                        if drop:
                            d=drop[int(rng.integers(len(drop)))]; W1[i].remove(d)
                            for _ in range(20):
                                r_=int(rng.integers(len(allc)))
                                if r_!=int(p) and r_ not in W1[i] and r_ not in t: W1[i].append(r_); break
                        break
        r1=analyse(sets(W1)); keys=pset|set(controls); obs=tricount(W1,keys); null=collections.Counter()
        for s in range(8):
            c=tricount(shuffle(W1),keys)
            for t in keys: null[t]+=c[t]
        def st(L):
            nv=[r1[t][2] for t in L if t in r1]; cv=[(obs[t]+.5)/(null[t]/8+.5) for t in L]
            return {"n":len(L),"naive_flag":round(float(np.mean(np.array(nv)<0.5)),4) if nv else None,"cal_flag":round(float(np.mean(np.array(cv)<0.7)),4),"cal_median":round(float(np.median(cv)),3)}
        o={"seed":seed,"deficit":q,"planted":st(planted),"controls":st(controls)}; out.append(o); print(json.dumps(o),round(time.time()-t0),flush=True)
print("SUMMARY_JSON: "+json.dumps({"task":"path13_s6_sensitivity","runs":out,"seconds":round(time.time()-t0)}))
