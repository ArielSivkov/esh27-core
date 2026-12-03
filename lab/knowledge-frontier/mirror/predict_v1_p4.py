# PREREG_predict_v1 P4: does text add to predicting B beyond A2 and A1 citation maps? OLS on pair ranks; category bootstrap (999) for the text coefficient.
import json,sys,numpy as np
from scipy.stats import rankdata
from sklearn.feature_extraction.text import TfidfVectorizer
S=sys.argv[1]; d=json.load(open(S+'/arx/draw29_le2018.json')); per=json.load(open(S+'/kg/pair_counts_3periods.json'))
P1,P2,PB=per['A1_le2012'],per['A2_2013_2018'],per['B_ge2019']
cats=[c for c in d['cats'] if all(P['cnt'].get(c,0)>0 for P in (P1,P2,PB))]; keep=[d['cats'].index(c) for c in cats]; n=len(cats); iu=np.triu_indices(n,1)
def liftM(P):
    idx={c:i for i,c in enumerate(cats)}; C=np.zeros((n,n)); cnt=np.array([P['cnt'][c] for c in cats],float)
    for a,b,v in P['pair']:
        if a in idx and b in idx and a!=b: C[idx[a],idx[b]]=C[idx[b],idx[a]]=v
    return np.log((C+.5)/(np.outer(cnt,cnt)/P['N']+.5))
L1,L2,LB=liftM(P1),liftM(P2),liftM(PB); y=np.array(d['y']); K=len(d['cats'])
X=TfidfVectorizer(ngram_range=(1,2),min_df=3,sublinear_tf=True,stop_words='english').fit_transform(d['abs'])
Z=np.stack([np.asarray(X[y==c].mean(0)).ravel() for c in range(K)])-np.asarray(X.mean(0)).ravel(); Zn=Z/np.linalg.norm(Z,axis=1,keepdims=True)
E=np.load(S+'/arx/bge29.npy').astype(np.float32); Zb=np.stack([E[y==c].mean(0) for c in range(K)])-E.mean(0); Zb/=np.linalg.norm(Zb,axis=1,keepdims=True)
T={'TF-IDF':(Zn@Zn.T)[np.ix_(keep,keep)],'bge-small':(Zb@Zb.T)[np.ix_(keep,keep)]}
def fit(sel,tm):
    I,J=sel; r=lambda M: rankdata(M[I,J])/len(I)
    Xd=np.c_[np.ones(len(I)),r(L2),r(L1),r(tm)]; b=np.linalg.lstsq(Xd,r(LB),rcond=None)[0]; return b
def pairs_of(cs):
    cs=np.asarray(cs); I,J=np.triu_indices(len(cs),1); I,J=cs[I],cs[J]; m=I!=J; return I[m],J[m]
g=np.random.default_rng(29); out={'n_cats':n,'N':{k:v['N'] for k,v in per.items()},'maps':{}}
rr=lambda v: rankdata(v)/len(v)
def stat(tm,base): return float(np.corrcoef(rankdata(rr(tm[iu])-rr(base[iu])),rankdata(rr(LB[iu])-rr(base[iu])))[0,1])
for k,tm in T.items():
    b=fit(iu,tm); bs=[]
    for _ in range(999): bs.append(fit(pairs_of(g.choice(n,n,replace=True)),tm)[3])
    bs=np.array(bs); p=(np.sum(bs<=0)+1)/1000
    out['maps'][k]={'coef_A2':round(float(b[1]),4),'coef_A1':round(float(b[2]),4),'coef_text':round(float(b[3]),4),'boot_ci95_text':[round(float(np.quantile(bs,.025)),4),round(float(np.quantile(bs,.975)),4)],'p_text_le0':p,'P4_pass':bool(b[3]>0 and p<=0.01),
      'gap_stat_text_vs_A2':round(stat(tm,L2),4)}
out['gap_stat_A1_as_predictor_vs_A2']=round(stat(L1,L2),4)
print(json.dumps(out))
