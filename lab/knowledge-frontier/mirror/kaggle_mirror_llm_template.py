# Stage 1 "machine mirror": open-weight LLM hidden states vs 2 small embedding models, arXiv primary categories.
# Kaggle T4x2 version (fp16, base model, one model per kernel). Pre-registration: PREREG_llm_v1.md. TEST=1 runs a tiny local smoke version.
import os, subprocess, sys, json, itertools, collections, time, gc
TEST=os.environ.get("TEST")=="1"
if not TEST: subprocess.run([sys.executable,"-m","pip","-q","uninstall","-y","torchao"],check=False)
subprocess.run([sys.executable,"-m","pip","-q","install","-U","transformers","accelerate","ripser","pyarrow","sentence-transformers"],check=False)
os.environ["HF_HUB_DISABLE_XET"]="1"
import numpy as np, torch, pyarrow.parquet as pq
from huggingface_hub import hf_hub_download, HfApi
t0=time.time(); SEED=27; NPER_PILOT=300; NPER=150; MINCAT=1000; K=20; STRONG=25; EXPMIN=10
REV="c428226b689a0e17db2cd55265133b9eca15d97f"; R="librarian-bots/arxiv-metadata-snapshot"
EMB=["sentence-transformers/all-MiniLM-L6-v2","BAAI/bge-small-en-v1.5"]
LLM=["__MODEL__"]; EMB=[]
FR=(0.25,0.5,0.75,1.0); PRIMARY=0.5
if TEST: EMB=EMB[:1]; LLM=["sshleifer/tiny-gpt2"]; NPER_PILOT=40; NPER=20; MINCAT=200; STRONG=3; EXPMIN=2
OUTP="/kaggle/working/mirror_llm.json" if os.path.isdir("/kaggle/working") else "mirror_llm_test.json"
def log(*a): print(*a,round(time.time()-t0),flush=True)
files=sorted(f for f in HfApi().list_repo_files(R,repo_type="dataset",revision=REV) if f.startswith("data/") and f.endswith(".parquet"))
if TEST: files=files[:1]
paths=[hf_hub_download(R,f,repo_type="dataset",revision=REV) for f in files]; log("downloaded",len(paths))
ids=[]; prim=[]
for p in paths:
    t=pq.read_table(p,columns=["id","categories"]); ids+=t["id"].to_pylist(); prim+=[c.split()[0] if c else "" for c in t["categories"].to_pylist()]
cc=collections.Counter(prim); cats=sorted(c for c,v in cc.items() if c and v>=MINCAT); ci={c:i for i,c in enumerate(cats)}; C=len(cats)
# identical draw to the pilot (same seed, same order of calls); keep the first NPER of each category's draw
rng=np.random.default_rng(SEED); by=collections.defaultdict(list)
for i,c in enumerate(prim):
    if c in ci: by[c].append(i)
chosen={}
for c in cats:
    pick=rng.choice(np.array(by[c]),NPER_PILOT,replace=False)
    for i in pick[:NPER]: chosen[ids[int(i)]]=ci[c]
del by,prim,ids
texts=[]; y=[]; sid=[]
for p in paths:
    t=pq.read_table(p,columns=["id","abstract"])
    for a,b in zip(t["id"].to_pylist(),t["abstract"].to_pylist()):
        if a in chosen and b: texts.append(" ".join(b.split())); y.append(chosen[a]); sid.append(a)
y=np.array(y); N=len(y); log("cats",C,"sample",N)
dev="cuda" if torch.cuda.is_available() else "cpu"

def unit(E): return E/np.linalg.norm(E,axis=1,keepdims=True)
def knn(E,k):
    X=torch.tensor(E,device=dev); out=[]
    for s in range(0,len(E),4096):
        sim=X[s:s+4096]@X.T; sim[torch.arange(sim.shape[0]),torch.arange(s,s+sim.shape[0])]=-2
        out.append(sim.topk(k,dim=1).indices.cpu().numpy())
    return np.concatenate(out)
def centers(E,lab): return np.stack([E[lab==c].mean(0) for c in range(C)])-E.mean(0)
def cosm(Z): Zn=unit(Z); return Zn@Zn.T
def twonn(X):
    D=np.sqrt(np.maximum(2-2*X@X.T,0)); np.fill_diagonal(D,np.inf); D.sort(1)
    m=D[:,0]>1e-9; mu=D[m,1]/D[m,0]; mu=mu[mu>1]; return float(len(mu)/np.log(mu).sum())
def ph(S):
    from ripser import ripser
    D=np.maximum((1-S+(1-S).T)/2,0); np.fill_diagonal(D,0)
    dg=ripser(D,distance_matrix=True,maxdim=1)["dgms"]; h1=dg[1]; pers=h1[:,1]-h1[:,0] if len(h1) else np.array([0.])
    return {"h1_n":int(len(h1)),"h1_total":float(pers.sum()),"h1_max":float(pers.max())}
def tri(nn,lab):
    P=[tuple(sorted(set(r))) for r in lab[nn].tolist()]; n=len(P); cnt=collections.Counter(); pair=collections.Counter()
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
def analyse(E,g,do_tri=True):
    nn=knn(E,K); Z=centers(E,y); S=cosm(Z); pur=float((y[nn]==y[:,None]).mean())
    shuf=max(float((ys[nn]==ys[:,None]).mean()) for ys in (g.permutation(y) for _ in range(20)))
    idc=[twonn(E[y==c]) for c in range(C)]; ctl=[twonn(E[g.choice(N,NPER,replace=False)]) for _ in range(50)]
    try:
        pr=ph(S); sh=[ph(cosm(centers(E,g.permutation(y))))["h1_total"] for _ in range(20)]
        L=np.linalg.cholesky(np.cov(Z.T)+1e-6*np.eye(Z.shape[1])); ga=[ph(cosm(g.standard_normal(Z.shape)@L.T))["h1_total"] for _ in range(50)]
        phs={"real":pr,"shuffle_h1_total_max":round(max(sh),4),"gauss_h1_total_mean":round(float(np.mean(ga)),4),"gauss_h1_total_p95":round(float(np.quantile(ga,.95)),4),
             "frac_gauss_ge_real":float(np.mean([v>=pr["h1_total"] for v in ga]))}
    except Exception as e: phs={"error":repr(e)[:200]}
    ts,rows=tri(nn,y) if do_tri else ({"skipped":"non-primary layer"},[])
    return S,idc,rows,{"knn_purity":round(pur,4),"shuffle_max":round(shuf,4),"H1_pass":pur>shuf,
        "intrinsic_dim_median":round(float(np.median(idc)),2),"intrinsic_dim_range":[round(min(idc),2),round(max(idc),2)],
        "control_dim_median":round(float(np.median(ctl)),2),"control_dim_range":[round(min(ctl),2),round(max(ctl),2)],"ph":phs,"triangles":ts}

OUT={"cats":cats,"sample_ids":sid,"y":y.tolist(),"maps":{},"idim":{},"tri_rows":{}}; SUM={"categories":C,"sample":N,"per_category":NPER,"revision":REV,"device":dev,"maps":{},"errors":{}}
if dev=="cuda": SUM["gpu"]=[torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
def save():
    json.dump(OUT,open(OUTP,"w")); json.dump(SUM,open(OUTP.replace(".json","_summary.json"),"w"))
def record(key,E):
    S,idc,rows,s=analyse(E,np.random.default_rng(SEED),do_tri=("@" not in key or key.endswith(f"@{PRIMARY}"))); OUT["maps"][key]=np.round(S,4).tolist(); OUT["idim"][key]=[round(v,3) for v in idc]
    OUT["tri_rows"][key]=rows; SUM["maps"][key]=s; save(); log("done",key,s["knn_purity"],s["shuffle_max"])
from sentence_transformers import SentenceTransformer
for name in EMB:
    try:
        m=SentenceTransformer(name,device=dev); m.max_seq_length=256
        E=m.encode(texts,batch_size=256,normalize_embeddings=True,show_progress_bar=False).astype(np.float32); del m
        record(name,E)
    except Exception as e: SUM["errors"][name]=repr(e)[:300]; save(); log("ERR",name,e)
from transformers import AutoTokenizer, AutoModel
order=np.argsort([len(t) for t in texts])
for name in LLM:
    try:
        tok=AutoTokenizer.from_pretrained(name); tok.padding_side="right"
        if tok.pad_token is None: tok.pad_token=tok.eos_token
        m=AutoModel.from_pretrained(name,torch_dtype=torch.float16 if dev=="cuda" else torch.float32,device_map="auto" if dev=="cuda" else None).eval()  # base model only: no lm_head logits (the 2.5GB OOM on Colab)
        SUM["nonfinite"]=0
        nl=m.config.num_hidden_layers; layers={f:max(1,round(f*nl)) for f in FR}; log("loaded",name,"layers",nl,layers)
        acc={f:np.zeros((N,m.config.hidden_size),np.float32) for f in FR}; bs=16
        with torch.no_grad():
            for s in range(0,N,bs):
                idx=order[s:s+bs]; b=tok([texts[i] for i in idx],return_tensors="pt",padding=True,truncation=True,max_length=256).to(m.device)
                hs=m(**b,output_hidden_states=True).hidden_states; msk=b["attention_mask"].unsqueeze(-1).float()
                for f,l in layers.items():
                    v=((hs[l].float().to(msk.device)*msk).sum(1)/msk.sum(1)).cpu().numpy(); bad=~np.isfinite(v); SUM["nonfinite"]+=int(bad.sum()); v[bad]=0; acc[f][idx]=v
                if s%(bs*200)==0: log(name,s)
        del m; gc.collect(); torch.cuda.empty_cache()
        for f in FR:
            E=acc[f]; E=(E-E.mean(0))/(E.std(0)+1e-6); record(f"{name}@{f}",unit(E).astype(np.float32))
    except Exception as e: SUM["errors"][name]=repr(e)[:300]; save(); log("ERR",name,e)
# agreement between maps: primary maps first (embedding models + every LLM at depth PRIMARY), then all maps vs those
from scipy.stats import rankdata
def mantel(A,B,perms=999):
    iu=np.triu_indices(C,1); a=rankdata(A[iu]); r=float(np.corrcoef(a,rankdata(B[iu]))[0,1]); g=np.random.default_rng(SEED); ge=0
    for _ in range(perms): p=g.permutation(C); ge+=np.corrcoef(a,rankdata(B[p][:,p][iu]))[0,1]>=r
    return round(r,4),(ge+1)/(perms+1)
prim=[k for k in OUT["maps"] if "@" not in k or k.endswith(f"@{PRIMARY}")]; M={k:np.array(OUT["maps"][k]) for k in OUT["maps"]}
SUM["mantel_primary"]=[[a,b,*mantel(M[a],M[b])] for a,b in itertools.combinations(prim,2)]
SUM["mantel_layers_vs_primary"]=[[a,b,*mantel(M[a],M[b],199)] for a in M if a not in prim for b in prim if b.split("@")[0]!=a.split("@")[0]]
SUM["seconds"]=round(time.time()-t0); save(); print("SUMMARY_JSON: "+json.dumps(SUM)[:20000])
