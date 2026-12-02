# PREREG_predict_v0: does text-vs-citation gap up to 2018 predict citation change from 2019 on? P1 (Spearman>=0.10, label-perm p<=0.01), P2 (beat 99th pct of 100 random maps with same rank distribution).
import json,sys,os,numpy as np
from scipy.stats import rankdata
from sklearn.feature_extraction.text import TfidfVectorizer
S=sys.argv[1]; d=json.load(open(S+'/arx/draw29_le2018.json')); per=json.load(open(S+'/kg/pair_counts_by_period.json'))
A,B=per['A_le2018'],per['B_ge2019']
cats=[c for c in d['cats'] if A['cnt'].get(c,0)>0 and B['cnt'].get(c,0)>0]; keep=[d['cats'].index(c) for c in cats]; n=len(cats); iu=np.triu_indices(n,1)
y=np.array(d['y'])
def lift(P):
    idx={c:i for i,c in enumerate(cats)}; C=np.zeros((n,n)); cnt=np.array([P['cnt'][c] for c in cats],float)
    for a,b,v in P['pair']:
        if a in idx and b in idx and a!=b: C[idx[a],idx[b]]=C[idx[b],idx[a]]=v
    return np.log((C+.5)/(np.outer(cnt,cnt)/P['N']+.5))[iu]
LA,LB=lift(A),lift(B)
def cmap_from(Mfull): return Mfull[np.ix_(keep,keep)][iu]
X=TfidfVectorizer(ngram_range=(1,2),min_df=3,sublinear_tf=True,stop_words='english').fit_transform(d['abs'])
K=len(d['cats']); Z=np.stack([np.asarray(X[y==c].mean(0)).ravel() for c in range(K)])-np.asarray(X.mean(0)).ravel(); Zn=Z/np.linalg.norm(Z,axis=1,keepdims=True)
maps={'TF-IDF':cmap_from(Zn@Zn.T)}
if os.path.exists(S+'/arx/bge29.npy'):
    E=np.load(S+'/arx/bge29.npy').astype(np.float32); Zb=np.stack([E[y==c].mean(0) for c in range(K)])-E.mean(0); Zb/=np.linalg.norm(Zb,axis=1,keepdims=True); maps['bge-small']=cmap_from(Zb@Zb.T)
r=lambda v: rankdata(v)/len(v)
rA,rB=r(LA),r(LB); change=rB-rA
def stat(t): return float(np.corrcoef(rankdata(r(t)-rA),rankdata(change))[0,1])
g=np.random.default_rng(29); out={'n_cats':n,'cats_dropped_lt150_or_no_cit':len(d['cats'])-n,'N_A':A['N'],'N_B':B['N'],'maps':{}}
def square(v): M=np.zeros((n,n)); M[iu]=v; return M+M.T
for k,t in maps.items():
    s=stat(t); M=square(t); ge=0
    for _ in range(999):
        p=g.permutation(n); ge+=stat(M[np.ix_(p,p)][iu])>=s
    rnd=[stat(g.permutation(t)) for _ in range(100)]
    out['maps'][k]={'P1_spearman':round(s,4),'P1_perm_p':(ge+1)/1000,'P2_random_p99':round(float(np.quantile(rnd,.99)),4),'P2_random_mean':round(float(np.mean(rnd)),4),
      'P1_pass':bool(s>=0.10 and (ge+1)/1000<=0.01),'P2_pass':bool(s>np.quantile(rnd,.99))}
if len(maps)==2: out['P3_bge_minus_tfidf']=round(out['maps']['bge-small']['P1_spearman']-out['maps']['TF-IDF']['P1_spearman'],4)
print(json.dumps(out))
