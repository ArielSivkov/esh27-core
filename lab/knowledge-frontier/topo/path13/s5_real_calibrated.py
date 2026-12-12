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

# Step 5: calibrated detector on REAL arXiv co-listing (label-preserving null), and re-check of step 1 with the repaired shuffle.
real=analyse(sets(sec)); keys=set(real); obs=tricount(sec,keys)
K=20; nulls={t:[] for t in keys}
for s in range(K):
    c=tricount(shuffle(sec),keys)
    for t in keys: nulls[t].append(c[t])
    print("null",s,round(time.time()-t0),flush=True)
cal={t:(obs[t]+.5)/(np.mean(nulls[t])+.5) for t in keys}
below_all={t for t in keys if obs[t]<min(nulls[t])}
v=np.array(list(cal.values())); A=tuple(sorted(ci[c] for c in ("math.CO","math.NT","math.RT")))
math=[t for t in keys if all(allc[c].startswith("math.") for c in t)]; mv=np.array([cal[t] for t in math])
naive_real=float(np.mean([x[2]<0.5 for x in real.values()]))
naive_sh=[]
for s in range(5):
    r=analyse(sets(shuffle(sec))); naive_sh.append(float(np.mean([x[2]<0.5 for x in r.values()]))); print("naive shuffle",s,naive_sh[-1],flush=True)
print("SUMMARY_JSON: "+json.dumps({"task":"path13_s5_real_calibrated","n":len(keys),"cal_share_lt0.5":round(float((v<0.5).mean()),4),"cal_share_lt0.7":round(float((v<0.7).mean()),4),
 "cal_median":round(float(np.median(v)),3),"share_below_all_20_nulls":round(len(below_all)/len(keys),4),"math_n":len(math),"math_cal_median":round(float(np.median(mv)),3),
 "A":{"obs":obs[A],"null_mean":round(float(np.mean(nulls[A])),1),"null_min":int(min(nulls[A])),"cal":round(cal[A],4),"rank":1+int((v<cal[A]).sum()),"rank_math":1+int((mv<cal[A]).sum()),"naive":round(real[A][2],4)} if A in keys else None,
 "naive_share_real":round(naive_real,4),"naive_share_fixed_shuffles":[round(x,4) for x in naive_sh],"labels_lost_last_shuffle":LOST,"seconds":round(time.time()-t0)}))
