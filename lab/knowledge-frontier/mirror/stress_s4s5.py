# Stress S4 (new draw, seed 28) + S5 (planted-hole positive control). PREREG_stress_v0 + addendum. Kaggle GPU.
import os, subprocess, sys, json, itertools, collections, time
subprocess.run([sys.executable,"-m","pip","-q","install","sentence-transformers","pyarrow"],check=False); os.environ["HF_HUB_DISABLE_XET"]="1"
import numpy as np, torch, pyarrow.parquet as pq
from huggingface_hub import hf_hub_download, HfApi
t0=time.time(); NPER_PILOT=300; NPER=150; MINCAT=1000; K=20; STRONG=25; EXPMIN=10
REV="c428226b689a0e17db2cd55265133b9eca15d97f"; R="librarian-bots/arxiv-metadata-snapshot"
EMB=["sentence-transformers/all-MiniLM-L6-v2","BAAI/bge-small-en-v1.5"]
def log(*a): print(*a,round(time.time()-t0),flush=True)
files=sorted(f for f in HfApi().list_repo_files(R,repo_type="dataset",revision=REV) if f.startswith("data/") and f.endswith(".parquet"))
paths=[hf_hub_download(R,f,repo_type="dataset",revision=REV) for f in files]
ids=[]; prim=[]
for p in paths:
    t=pq.read_table(p,columns=["id","categories"]); ids+=t["id"].to_pylist(); prim+=[c.split()[0] if c else "" for c in t["categories"].to_pylist()]
cc=collections.Counter(prim); cats=sorted(c for c,v in cc.items() if c and v>=MINCAT); ci={c:i for i,c in enumerate(cats)}; C=len(cats)
by=collections.defaultdict(list)
for i,c in enumerate(prim):
    if c in ci: by[c].append(i)
def draw(seed):
    rng=np.random.default_rng(seed); ch={}
    for c in cats:
        pick=rng.choice(np.array(by[c]),NPER_PILOT,replace=False)
        for i in pick[:NPER]: ch[ids[int(i)]]=ci[c]
    return ch
draws={27:draw(27),28:draw(28)}; allid=set(draws[27])|set(draws[28]); abst={}
for p in paths:
    t=pq.read_table(p,columns=["id","abstract"])
    for a,b in zip(t["id"].to_pylist(),t["abstract"].to_pylist()):
        if a in allid and b: abst[a]=" ".join(b.split())
log("cats",C,"overlap_27_28",len(set(draws[27])&set(draws[28])))
dev="cuda" if torch.cuda.is_available() else "cpu"
def unit(E): return E/np.linalg.norm(E,axis=1,keepdims=True)
def knn(E,k):
    X=torch.tensor(E,device=dev); out=[]
    for s in range(0,len(E),4096):
        sim=X[s:s+4096]@X.T; sim[torch.arange(sim.shape[0]),torch.arange(s,s+sim.shape[0])]=-2
        out.append(sim.topk(k,dim=1).indices.cpu().numpy())
    return np.concatenate(out)
def cmap(E,y): Z=np.stack([E[y==c].mean(0) for c in range(C)])-E.mean(0); Zn=unit(Z); return Zn@Zn.T
def tri(nn,lab,drop=None):
    P=[tuple(sorted(set(r))) for r in lab[nn].tolist()]
    if drop is not None: P=drop(P)
    n=len(P); cnt=collections.Counter(); pair=collections.Counter()
    for p in P: cnt.update(p); pair.update(itertools.combinations(p,2))
    strong={e for e,w in pair.items() if w>=STRONG}; adj=collections.defaultdict(set)
    for a,b in strong: adj[a].add(b); adj[b].add(a)
    tc=collections.Counter()
    for p in P:
        for t in itertools.combinations(p,3):
            if (t[0],t[1]) in strong and (t[0],t[2]) in strong and (t[1],t[2]) in strong: tc[t]+=1
    tris=sorted({tuple(sorted((a,b,c))) for a,b in strong for c in adj[a]&adj[b]})
    def m2(x,y_): q=pair[(x,y_)]; return np.array([[n-cnt[x]-cnt[y_]+q,cnt[y_]-q],[cnt[x]-q,q]],float)
    def ipf(a,b,c):
        A,B,Cc=m2(a,b),m2(a,c),m2(b,c); X=np.ones((2,2,2))*n/8
        for _ in range(200): X*=(A/X.sum(2))[:,:,None]; X*=(B/X.sum(1))[:,None,:]; X*=(Cc/X.sum(0))[None,:,:]
        return float(X[1,1,1])
    rows=[]
    for t in tris:
        e=ipf(*t)
        if e>=EXPMIN: rows.append([cats[t[0]],cats[t[1]],cats[t[2]],tc[t],round(e,1),round((tc[t]+.5)/(e+.5),4)])
    rows.sort(key=lambda r:r[5]); tgt=("math.CO","math.NT","math.RT"); chk={"status":"category missing"}
    if all(c in ci for c in tgt):
        a,b,c=[ci[x] for x in tgt]; chk={"pairs":[pair[(a,b)],pair[(a,c)],pair[(b,c)]],"obs":tc[(a,b,c)],"status":"not testable"}
        hit=[i for i,r in enumerate(rows) if tuple(r[:3])==tgt]
        if hit:
            r=rows[hit[0]]; mo=[q for q in rows if all(s.startswith("math.") for s in q[:3])]
            chk.update({"status":"testable","exp":r[4],"ratio":r[5],"rank":hit[0]+1,"of":len(rows),"pct":round((hit[0]+1)/len(rows),4),
                        "rank_in_math_only":mo.index(r)+1,"math_only_of":len(mo)})
    rat=np.array([r[5] for r in rows])
    return {"strong_pairs":len(strong),"triangles_testable":len(rows),"ratio_median":round(float(np.median(rat)),3) if len(rat) else None,"mathCO_NT_RT":chk},rows
from sentence_transformers import SentenceTransformer
OUT={"cats":cats,"S4":{},"S5":{}}
for seed,ch in draws.items():
    sid=[a for a in ch if a in abst]; y=np.array([ch[a] for a in sid]); txt=[abst[a] for a in sid]
    for name in EMB:
        if seed==27 and name!=EMB[1]: continue
        m=SentenceTransformer(name,device=dev); m.max_seq_length=256
        E=m.encode(txt,batch_size=256,normalize_embeddings=True,show_progress_bar=False).astype(np.float32); del m
        if seed==28: OUT["S4"][name]=np.round(cmap(E,y),4).tolist(); log("S4 map",name); continue
        # S5: planted holes on the seed-27 bge neighbourhoods. 10 random all-math triples with all pairs strong and exp>=EXPMIN.
        nn=knn(E,K); base,rows=tri(nn,y); g=np.random.default_rng(2027)
        cand=[r for r in rows if all(s.startswith("math.") for s in r[:3]) and tuple(r[:3])!=("math.CO","math.NT","math.RT")]
        pick=[cand[i] for i in g.choice(len(cand),min(10,len(cand)),replace=False)]; res=[]
        for r in pick:
            T3={ci[r[0]],ci[r[1]],ci[r[2]]}
            def drop(P,T3=T3):  # remove 70% of the neighbour sets that contain all three categories
                return [p for p in P if not (T3<=set(p) and g.random()<0.7)]
            _,rows2=tri(nn,y,drop)
            h=[i for i,q in enumerate(rows2) if tuple(q[:3])==tuple(r[:3])]
            if not h: res.append({"triple":r[:3],"status":"not testable after drop"}); continue
            q=rows2[h[0]]; pct=(h[0]+1)/len(rows2)
            res.append({"triple":r[:3],"before_ratio":r[5],"after_ratio":q[5],"after_pct":round(pct,4),"detected":bool(q[5]<0.5 and pct<=0.05)})
        OUT["S5"]={"n_candidates":len(cand),"results":res,"detected":sum(x.get("detected",False) for x in res),"of":len(res)}
        log("S5 done",OUT["S5"]["detected"],"/",len(res))
json.dump(OUT,open("/kaggle/working/stress_s4s5.json","w"))
print("SUMMARY_JSON: "+json.dumps({"S5":OUT["S5"],"S4_maps":list(OUT["S4"]),"seconds":round(time.time()-t0)}))
