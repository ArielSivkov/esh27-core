import os, subprocess, sys
os.environ["HF_HUB_DISABLE_XET"]="1"
subprocess.run([sys.executable,"-m","pip","-q","install","sentence-transformers","ripser","huggingface_hub","pyarrow"],check=False)
import json, itertools, collections, time, numpy as np, torch, pyarrow.parquet as pq
from huggingface_hub import HfApi, hf_hub_download
t0=time.time(); SEED=27; NPER=300; MINCAT=1000; K=20
MODELS=["sentence-transformers/all-MiniLM-L6-v2","BAAI/bge-small-en-v1.5"]
R="librarian-bots/arxiv-metadata-snapshot"
files=sorted(f for f in HfApi().list_repo_files(R,repo_type="dataset") if f.startswith("data/") and f.endswith(".parquet"))
def dl(f):
    for k in range(6):
        try: return hf_hub_download(R,f,repo_type="dataset",local_dir="/kaggle/tmp")
        except Exception as e: print("retry",f,e,flush=True); time.sleep(30*(k+1))
    raise RuntimeError("download failed "+f)
paths=[dl(f) for f in files]
print("schema",pq.read_schema(paths[0]).names,round(time.time()-t0),flush=True)
ids=[]; prim=[]
for p in paths:
    t=pq.read_table(p,columns=["id","categories"])
    ids+=t["id"].to_pylist(); prim+=[c.split()[0] if c else "" for c in t["categories"].to_pylist()]
n_all=len(ids); cc=collections.Counter(prim)
cats=sorted(c for c,v in cc.items() if c and v>=MINCAT); ci={c:i for i,c in enumerate(cats)}; C=len(cats)
rng=np.random.default_rng(SEED); by=collections.defaultdict(list)
for i,c in enumerate(prim):
    if c in ci: by[c].append(i)
chosen={}
for c in cats:
    for i in rng.choice(np.array(by[c]),NPER,replace=False): chosen[ids[int(i)]]=ci[c]
del by,prim,ids
texts=[]; y=[]; sid=[]
for p in paths:
    t=pq.read_table(p,columns=["id","abstract"])
    for a,b in zip(t["id"].to_pylist(),t["abstract"].to_pylist()):
        if a in chosen and b: texts.append(" ".join(b.split())); y.append(chosen[a]); sid.append(a)
y=np.array(y); N=len(y)
print("papers",n_all,"cats",C,"sample",N,round(time.time()-t0),flush=True)
dev="cuda" if torch.cuda.is_available() else "cpu"
from sentence_transformers import SentenceTransformer

def knn(E,k):
    X=torch.tensor(E,device=dev); out=[]
    for s in range(0,len(E),4096):
        sim=X[s:s+4096]@X.T; sim[torch.arange(sim.shape[0]),torch.arange(s,s+sim.shape[0])]=-2
        out.append(sim.topk(k,dim=1).indices.cpu().numpy())
    return np.concatenate(out)
def centers(E,lab):
    Z=np.stack([E[lab==c].mean(0) for c in range(C)])-E.mean(0)
    return Z
def cosm(Z):
    Zn=Z/np.linalg.norm(Z,axis=1,keepdims=True); return Zn@Zn.T
def twonn(X):
    D=np.sqrt(np.maximum(2-2*X@X.T,0)); np.fill_diagonal(D,np.inf); D.sort(1)
    m=(D[:,0]>1e-9); mu=D[m,1]/D[m,0]; mu=mu[mu>1]
    return float(len(mu)/np.log(mu).sum())
def ph(S):
    from ripser import ripser
    D=1-S; np.fill_diagonal(D,0); D=np.maximum((D+D.T)/2,0)
    dg=ripser(D,distance_matrix=True,maxdim=1)["dgms"]; h1=dg[1]; pers=h1[:,1]-h1[:,0] if len(h1) else np.array([0.])
    h0=dg[0][np.isfinite(dg[0][:,1]),1]
    return {"h1_n":int(len(h1)),"h1_total":float(pers.sum()),"h1_max":float(pers.max()),"h0_total":float(h0.sum())}
def tri(nn,lab):
    P=[tuple(sorted(set(r))) for r in lab[nn].tolist()]; n=len(P)
    cnt=collections.Counter(); pair=collections.Counter()
    for p in P: cnt.update(p); pair.update(itertools.combinations(p,2))
    strong={e for e,w in pair.items() if w>=50}; adj=collections.defaultdict(set)
    for a,b in strong: adj[a].add(b); adj[b].add(a)
    tc=collections.Counter()
    for p in P:
        if len(p)>=3:
            for t in itertools.combinations(p,3):
                if (t[0],t[1]) in strong and (t[0],t[2]) in strong and (t[1],t[2]) in strong: tc[t]+=1
    tris=sorted({tuple(sorted((a,b,c))) for a,b in strong for c in adj[a]&adj[b]})
    def m2(x,y): q=pair[(x,y)]; return np.array([[n-cnt[x]-cnt[y]+q,cnt[y]-q],[cnt[x]-q,q]],float)
    def ipf(a,b,c):
        A,B,Cc=m2(a,b),m2(a,c),m2(b,c); X=np.ones((2,2,2))*n/8
        for _ in range(200):
            X*=(A/X.sum(2))[:,:,None]; X*=(B/X.sum(1))[:,None,:]; X*=(Cc/X.sum(0))[None,:,:]
        return float(X[1,1,1])
    rows=[]
    for t in tris:
        e=ipf(*t)
        if e>=20: rows.append([cats[t[0]],cats[t[1]],cats[t[2]],tc[t],round(e,1),round((tc[t]+.5)/(e+.5),4)])
    rows.sort(key=lambda r:r[5]); rat=np.array([r[5] for r in rows])
    tgt=("math.CO","math.NT","math.RT"); chk={"status":"category missing"}
    if all(c in ci for c in tgt):
        a,b,c=[ci[x] for x in tgt]
        chk={"pairs":[pair[(a,b)],pair[(a,c)],pair[(b,c)]],"all_pairs_strong":all(e in strong for e in [(a,b),(a,c),(b,c)]),"obs":tc[(a,b,c)]}
        hit=[i for i,r in enumerate(rows) if tuple(r[:3])==tgt]
        if hit:
            r=rows[hit[0]]; mo=[q for q in rows if all(s.startswith("math.") for s in q[:3])]
            chk.update({"exp":r[4],"ratio":r[5],"rank_from_most_hollow":hit[0]+1,"of":len(rows),"pct":round((hit[0]+1)/len(rows),4),
                        "rank_in_math_only":mo.index(r)+1,"math_only_of":len(mo),"math_only_median_ratio":round(float(np.median([q[5] for q in mo])),3)})
            chk["status"]="testable"
        else: chk["status"]="not testable (pair not strong or exp<20)"
    summ={"strong_pairs":len(strong),"triangles":len(tris),"triangles_exp_ge20":len(rows),"mean_set_size":round(float(np.mean([len(p) for p in P])),2),
          "ratio_quantiles":{str(q):round(float(np.quantile(rat,q)),3) for q in (.01,.05,.25,.5,.75,.95)} if len(rat) else {},"check_math.CO+math.NT+math.RT":chk}
    return summ,rows
def mantel(A,B,perms=999,seed=SEED):
    from scipy.stats import spearmanr, rankdata
    iu=np.triu_indices(len(A),1); a=rankdata(A[iu]); r=float(np.corrcoef(a,rankdata(B[iu]))[0,1]); g=np.random.default_rng(seed); ge=0
    for _ in range(perms):
        p=g.permutation(len(B)); ge+=np.corrcoef(a,rankdata(B[p][:,p][iu]))[0,1]>=r
    return r,(ge+1)/(perms+1)
def cka(X,Y):
    X=X-X.mean(0); Y=Y-Y.mean(0); return float(np.linalg.norm(X.T@Y)**2/(np.linalg.norm(X.T@X)*np.linalg.norm(Y.T@Y)))

OUT={"cats":cats,"sample_ids":sid,"y":y.tolist(),"models":{}}; SUM={"papers_total":n_all,"categories":C,"sample":N,"per_category":NPER,"device":dev,"models":{}}
Zs={}; Ss={}
for name in MODELS:
    m=SentenceTransformer(name,device=dev); m.max_seq_length=256
    E=m.encode(texts,batch_size=256,normalize_embeddings=True,show_progress_bar=False).astype(np.float32); del m; torch.cuda.empty_cache()
    print(name,E.shape,round(time.time()-t0),flush=True)
    g=np.random.default_rng(SEED); nn=knn(E,K); Z=centers(E,y); S=cosm(Z); Zs[name]=Z; Ss[name]=S
    pur=float((y[nn]==y[:,None]).mean()); shuf=[]; ph_sh=[]
    for _ in range(20):
        ys=g.permutation(y); shuf.append(float((ys[nn]==ys[:,None]).mean())); ph_sh.append(None)
    ids_cat=[twonn(E[y==c]) for c in range(C)]; ids_ctl=[twonn(E[g.choice(N,NPER,replace=False)]) for _ in range(50)]
    try:
        ph_real=ph(S); sh=[ph(cosm(centers(E,g.permutation(y)))) for _ in range(20)]
        L=np.linalg.cholesky(np.cov(Z.T)+1e-8*np.eye(Z.shape[1])); ga=[ph(cosm(g.standard_normal(Z.shape)@L.T)) for _ in range(100)]
        def st(v,key): a=np.array([d[key] for d in v]); return {"mean":round(float(a.mean()),4),"p95":round(float(np.quantile(a,.95)),4),"max":round(float(a.max()),4)}
        phs={"real":ph_real,"shuffle_h1_total":st(sh,"h1_total"),"shuffle_h1_max":st(sh,"h1_max"),"gauss_h1_total":st(ga,"h1_total"),"gauss_h1_max":st(ga,"h1_max"),"gauss_h1_n":st(ga,"h1_n"),
             "frac_gauss_h1_total_ge_real":float(np.mean([d["h1_total"]>=ph_real["h1_total"] for d in ga]))}
    except Exception as e: phs={"error":repr(e)[:300]}
    ts,rows=tri(nn,y); o=np.argsort(ids_cat)
    SUM["models"][name]={"dim":int(E.shape[1]),"knn_purity":round(pur,4),"knn_purity_shuffle_max":round(max(shuf),4),"H1_pass":pur>max(shuf),
        "intrinsic_dim":{"median":round(float(np.median(ids_cat)),2),"min":round(float(min(ids_cat)),2),"max":round(float(max(ids_cat)),2),
            "lowest5":[[cats[i],round(ids_cat[i],1)] for i in o[:5]],"highest5":[[cats[i],round(ids_cat[i],1)] for i in o[-5:]],
            "control_random300_median":round(float(np.median(ids_ctl)),2),"control_min":round(float(min(ids_ctl)),2),"control_max":round(float(max(ids_ctl)),2)},
        "ph_centroids":phs,"triangles":ts}
    OUT["models"][name]={"S":np.round(S,4).tolist(),"Z":np.round(Z,5).tolist(),"intrinsic_dim":[round(v,3) for v in ids_cat],"tri_rows":rows}
    print("done",name,round(time.time()-t0),flush=True)
a,b=MODELS; r,p=mantel(Ss[a],Ss[b]); iu=np.triu_indices(C,1)
from scipy.stats import rankdata
d=rankdata(Ss[a][iu])-rankdata(Ss[b][iu]); o=np.argsort(d)
pr=lambda k:[cats[iu[0][k]],cats[iu[1][k]],round(float(Ss[a][iu][k]),3),round(float(Ss[b][iu][k]),3)]
SUM["model_vs_model"]={"mantel_spearman":round(r,4),"p":p,"linear_cka_centroids":round(cka(Zs[a],Zs[b]),4),"H2_pass":bool(r>=0.6 and p<=0.001),
    "closer_in_"+b.split("/")[-1]:[pr(k) for k in o[:8]],"closer_in_"+a.split("/")[-1]:[pr(k) for k in o[-8:]]}
m4=[SUM["models"][n]["triangles"]["check_math.CO+math.NT+math.RT"] for n in MODELS]
SUM["H4"]=[("not testable" if c.get("status")!="testable" else ("hole" if c["ratio"]<0.5 and c["pct"]<=0.05 else "no hole")) for c in m4]
SUM["seconds"]=round(time.time()-t0)
json.dump(OUT,open("/kaggle/working/mirror_pilot.json","w"))
print("SUMMARY_JSON: "+json.dumps(SUM))
