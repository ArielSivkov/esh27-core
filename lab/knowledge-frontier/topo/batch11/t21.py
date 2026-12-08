# OpenAlex subfield level, all of science: primary subfield (top topic score>=0.9) for every work; sample of K reference files
import os, subprocess, sys
os.environ["HF_HUB_DISABLE_XET"]="1"
subprocess.run([sys.executable,"-m","pip","-q","install","huggingface_hub","pyarrow","pandas"],check=False)
import json, random, itertools, collections, time, numpy as np, pyarrow.parquet as pq, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from huggingface_hub import HfApi, hf_hub_download
R="Mearman/OpenAlex"; t0=time.time(); files=HfApi().list_repo_files(R,repo_type="dataset"); OUT="/kaggle/working"
def dl(f):
    for k in range(6):
        try:
            p=hf_hub_download(R,f,repo_type="dataset",local_dir="/kaggle/tmp"); t=pq.read_table(p); os.remove(p); return t
        except Exception as e: time.sleep(30*(k+1))
    return None
def one(f):
    t=dl(f)
    if t is None: return 0,np.zeros(0,np.int64),np.zeros(0,np.int16)
    df=t.to_pandas(); top=df.sort_values("score",ascending=False).drop_duplicates("work_id"); n=len(top); top=top[top.score>=0.9]
    return n,top.work_id.to_numpy(np.int64),top.topic_id.to_numpy(np.int16)
Ws=[];Ss=[];nall=0
with ThreadPoolExecutor(4) as ex:
    for k,(n,w,s) in enumerate(ex.map(one,sorted(f for f in files if f.startswith("data/works/topics/")))):
        nall+=n; Ws.append(w); Ss.append(s)
        if k%300==0: print("topics",k,nall,round(time.time()-t0),flush=True)
w=np.concatenate(Ws); s=np.concatenate(Ss); o=np.argsort(w); w,s=w[o],s[o]; u,first=np.unique(w,return_index=True); Wm,Sm=w[first],s[first]; del w,s,Ws,Ss
print("primary map",len(Wm),round(time.time()-t0),flush=True)
rw=sorted(f for f in files if f.startswith("data/works/referenced_works/")); random.seed(27); K=1600; pick=random.sample(rw,K); P=[]
def refone(f):
    t=dl(f)
    if t is None: return []
    a=t.column("work_id").to_numpy(); b=t.column("referenced_work_id").to_numpy(); i=np.searchsorted(Wm,b); i[i>=len(Wm)]=0; ok=Wm[i]==b
    df=pd.DataFrame({"a":a[ok],"s":Sm[i[ok]]}).groupby(["a","s"]).size().reset_index(name="n"); df=df[df.n>=2]
    return [tuple(sorted(set(g))) for g in df.groupby("a").s.apply(list)]
with ThreadPoolExecutor(4) as ex:
    for k,r in enumerate(ex.map(refone,pick)):
        P+=r
        if k%50==0: print("refs",k,len(P),round(time.time()-t0),flush=True)
N=len(P); cnt=collections.Counter(); pair=collections.Counter()
for p in P: cnt.update(p); pair.update(itertools.combinations(p,2))
strong={e for e,x in pair.items() if x>=300}; adj=collections.defaultdict(set)
for a,b in strong: adj[a].add(b); adj[b].add(a)
tris=sorted({tuple(sorted((a,b,c))) for a,b in strong for c in adj[a]&adj[b]}); tset=set(tris); tc=collections.Counter()
for p in P:
    if 3<=len(p)<=40:
        for t in itertools.combinations(p,3):
            if t in tset: tc[t]+=1
def ipf(a,b,c):
    def m2(x,y): n=pair[(x,y)]; return np.array([[N-cnt[x]-cnt[y]+n,cnt[y]-n],[cnt[x]-n,n]],float)
    A,B,C=m2(a,b),m2(a,c),m2(b,c); X=np.ones((2,2,2))*N/8
    for _ in range(300):
        X*=(A/X.sum(2))[:,:,None]; X*=(B/X.sum(1))[:,None,:]; X*=(C/X.sum(0))[None,:,:]
    return float(X[1,1,1])
rows=[]
for t in tris:
    e=ipf(*t)
    if e>=20: rows.append((t,tc[t],e,(tc[t]+.5)/(e+.5)))
rows.sort(key=lambda r:r[3]); rat=np.array([r[3] for r in rows]); med=float(np.median(rat)) if len(rat) else None
json.dump({"hollow40":[[list(map(int,r[0])),r[1],round(r[2],1),round(r[3],4),round(r[3]/med,4)] for r in rows[:40]]},open(OUT+"/private.json","w"))
print("SUMMARY_JSON: "+json.dumps({"task":"t21_openalex_subfield_1600","files_sampled":K,"works_with_any_topic":int(nall),"primary_map":int(len(Wm)),"citing_works":N,"strong_pairs":len(strong),"triangles":len(tris),"triangles_exp_ge20":len(rows),
 "ratio_median":round(med,3) if med else None,"ratio_quantiles":{str(q):round(float(np.quantile(rat,q)),3) for q in (.01,.05,.25,.5,.75,.95)} if len(rat) else {},
 "n_ratio_lt_0.5":int((rat<.5).sum()),"n_ratio_over_median_lt_0.5":int((rat/med<.5).sum()) if med else None,"min_ratio":round(float(rat.min()),4) if len(rat) else None,"seconds":round(time.time()-t0)}))
