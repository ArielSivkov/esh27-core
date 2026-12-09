# Path 1+3, step 2: first external anchor. Benson et al. 2018 public data tags-math-sx. Pre-registered in PREREG_path13.md.
import os, subprocess, sys, glob, gzip, json, itertools, collections, time, numpy as np
t0=time.time(); subprocess.run("git clone -q --depth 1 https://github.com/arbenson/ScHoLP-Data /tmp/sch",shell=True)
fs=sorted(glob.glob("/tmp/sch/**/*tags-math-sx*",recursive=True)); print("files",fs,flush=True)
for f in fs:
    if f.endswith(".tar.gz") or f.endswith(".tgz"): subprocess.run(f"tar -xzf {f} -C /tmp/sch",shell=True)
    if f.endswith(".zip"): subprocess.run(f"unzip -oq {f} -d /tmp/sch",shell=True)
def rd(sfx):
    c=[f for f in glob.glob("/tmp/sch/**/tags-math-sx-"+sfx+"*",recursive=True)]
    f=c[0]; op=gzip.open if f.endswith(".gz") else open
    return np.array([int(float(x)) for x in op(f,"rt").read().split()])
nv=rd("nverts"); sx=rd("simplices"); tm=rd("times"); off=np.concatenate([[0],np.cumsum(nv)])
S=[tuple(sorted(set(sx[off[i]:off[i+1]].tolist()))) for i in range(len(nv))]
uniq=set(S); nodes={v for s in uniq for v in s}
pair=collections.Counter(); tri3=set()
for s in S:
    pair.update(itertools.combinations(s,2))
    if len(s)>=3: tri3.update(itertools.combinations(s,3))
adj=collections.defaultdict(set)
for a,b in pair: adj[a].add(b); adj[b].add(a)
ntri=0; nopen=0
for a,b in pair:
    for c in adj[a]&adj[b]:
        if c>b:
            ntri+=1; nopen+= (a,b,c) not in tri3
print("anchor",len(S),len(uniq),len(nodes),len(pair),ntri,nopen,round(time.time()-t0),flush=True)
np.seterr(all="ignore")
def ipf_c(N,cx,cy,cz,nxy,nxz,nyz):
    A=np.array([[N-cx-cy+nxy,cy-nxy],[cx-nxy,nxy]],float); B=np.array([[N-cx-cz+nxz,cz-nxz],[cx-nxz,nxz]],float); C=np.array([[N-cy-cz+nyz,cz-nyz],[cy-nyz,nyz]],float)
    X=np.ones((2,2,2))*N/8
    for _ in range(300):
        X*=(A/X.sum(2))[:,:,None]; X*=(B/X.sum(1))[:,None,:]; X*=(C/X.sum(0))[None,:,:]
    return float(X[1,1,1])
def finder(P,minpair=100,minexp=10):
    N=len(P); cnt=collections.Counter(); pr=collections.Counter(); tc=collections.Counter()
    for p in P:
        cnt.update(p); pr.update(itertools.combinations(p,2))
        if len(p)>=3: tc.update(itertools.combinations(p,3))
    strong={e for e,w in pr.items() if w>=minpair}; ad=collections.defaultdict(set)
    for a,b in strong: ad[a].add(b); ad[b].add(a)
    v=[]
    for a,b in strong:
        for c in ad[a]&ad[b]:
            if c>b:
                e=ipf_c(N,cnt[a],cnt[b],cnt[c],pr[(a,b)],pr[(a,c)],pr[(b,c)])
                if e>=minexp: v.append((tc[(a,b,c)]+.5)/(e+.5))
    v=np.array(v); return {"n":len(v),"share_lt_0.5":round(float((v<0.5).mean()),4) if len(v) else None,"median":round(float(np.median(v)),4) if len(v) else None}
real=finder(S); print("real",real,flush=True)
rng=np.random.default_rng(20261209); sizes=[len(s) for s in S]; pool0=np.array([v for s in S for v in s])
# shuffle A (Chodrow-style): keep every set size and every tag frequency, redeal tags (duplicates inside a set dropped)
# shuffle B: same, but redeal only within groups of posts that share their most frequent tag (a stand-in for a primary label)
freq=collections.Counter(pool0.tolist()); lead=[max(s,key=lambda t:freq[t]) for s in S]
def redeal(groups):
    out=[None]*len(S)
    for idx,keep in groups:
        pool=np.array([v for i in idx for v in S[i] if not (keep and v==lead[i])]); rng.shuffle(pool); k=0
        for i in idx:
            n=len(S[i])-(1 if keep else 0); d=set(pool[k:k+n].tolist()); k+=n
            if keep: d.add(lead[i])
            out[i]=tuple(sorted(d))
    return out
byl=collections.defaultdict(list)
for i,l in enumerate(lead): byl[l].append(i)
A=[finder(redeal([(range(len(S)),False)])) for _ in range(10)]; print("A",A,flush=True)
B=[finder(redeal([(ix,True) for ix in byl.values()])) for _ in range(10)]; print("B",B,flush=True)
m=lambda L:round(float(np.mean([x["share_lt_0.5"] or 0 for x in L])),4)
print("SUMMARY_JSON: "+json.dumps({"task":"path13_s2_anchor_benson","files":[os.path.basename(f) for f in fs][:8],"n_sets":len(S),"n_unique_sets":len(uniq),"n_nodes":len(nodes),"n_edges":len(pair),"n_triangles":ntri,"n_open_triangles":nopen,
 "real":real,"shuffleA_share":m(A),"shuffleA_n":[x["n"] for x in A],"shuffleB_share":m(B),"shuffleB_n":[x["n"] for x in B],
 "ratio_A":round(m(A)/real["share_lt_0.5"],3) if real["share_lt_0.5"] else None,"ratio_B":round(m(B)/real["share_lt_0.5"],3) if real["share_lt_0.5"] else None,"seconds":round(time.time()-t0)}))
