# forecast v1 scoring: content-only vocabulary (drop 10% most archive-uniform terms + fixed style list), score = dRank(text) + rank(text now) - rank(lift), top-10 with count filter.
import json,sys,numpy as np
from scipy.stats import rankdata
from sklearn.feature_extraction.text import CountVectorizer,TfidfTransformer
S=sys.argv[1]; SEED=sys.argv[2]; F=json.load(open(S+f'/arx/forecast_{SEED}.json')); B=json.load(open(S+'/kg/pair_counts_by_period.json'))['B_ge2019']
STYLE=set("prove theorem lemma show result paper propose study obtain method approach novel present consider also new case general give use".split())
cats=[c for c in F['cats'] if B['cnt'].get(c,0)>0]; keep=[F['cats'].index(c) for c in cats]; n=len(cats); iu=np.triu_indices(n,1)
docs=F['recent']['abs']+F['early']['abs']; yall=np.array(F['recent']['y']+F['early']['y'])
cv=CountVectorizer(ngram_range=(1,2),min_df=20,stop_words='english'); Xc=cv.fit_transform(docs); vocab=np.array(cv.get_feature_names_out())
arch=np.array([F['cats'][k].split('.')[0] for k in yall]); ua=sorted(set(arch))
P=np.stack([np.asarray((Xc[arch==a]>0).sum(0)).ravel()/max((arch==a).sum(),1) for a in ua])  # doc-rate per archive (size-normalised)
Pn=P/np.maximum(P.sum(0),1e-12); H=-(Pn*np.log(np.maximum(Pn,1e-12))).sum(0)/np.log(len(ua))
drop=(H>=np.quantile(H,.9))|np.array([any(w in STYLE for w in t.split()) for t in vocab])
def tmap(Xsub,ysub,mask):
    X=TfidfTransformer(sublinear_tf=True).fit_transform(Xsub[:,mask]) if mask is not None else TfidfTransformer(sublinear_tf=True).fit_transform(Xsub)
    K=len(F['cats']); Z=np.stack([np.asarray(X[ysub==c].mean(0)).ravel() for c in range(K)])-np.asarray(X.mean(0)).ravel(); Zn=Z/np.maximum(np.linalg.norm(Z,axis=1,keepdims=True),1e-12)
    return (Zn@Zn.T)[np.ix_(keep,keep)][iu]
nR=len(F['recent']['abs']); yR=yall[:nR]; yE=yall[nR:]
idx={c:i for i,c in enumerate(cats)}; C=np.zeros((n,n)); cnt=np.array([B['cnt'][c] for c in cats],float)
for a,b,v in B['pair']:
    if a in idx and b in idx and a!=b: C[idx[a],idx[b]]=C[idx[b],idx[a]]=v
E=np.outer(cnt,cnt)/B['N']; L=np.log((C+.5)/(E+.5))[iu]; I,J=iu; ok=(cnt[I]>=2000)&(cnt[J]>=2000)&(E[I,J]>=20)
r=lambda v: rankdata(v)/len(v); out={'round':SEED,'snapshot_last_month':F['last_month'],'windows':F['windows'],'n_cats':n,'vocab':int(len(vocab)),'dropped_terms':int(drop.sum()),'lists':{}}
for name,mask in [('filtered',~drop),('unfiltered',None)]:
    tR=tmap(Xc[:nR],yR,mask); tE=tmap(Xc[nR:],yE,mask)
    sc=r(tR-tE)+r(tR)-r(L)
    o=[k for k in np.argsort(-sc) if ok[k]][:10]
    out['lists'][name]=[{'pair':[cats[I[k]],cats[J[k]]],'score':round(float(sc[k]),3),'dtext_rank':round(float(r(tR-tE)[k]),3),'text_rank':round(float(r(tR)[k]),3),'lift_rank':round(float(r(L)[k]),3),'lift_rank_pct_for_eval':round(float(r(L)[k]),4)} for k in o]
out['overlap_filtered_unfiltered']=len({tuple(x['pair']) for x in out['lists']['filtered']}&{tuple(x['pair']) for x in out['lists']['unfiltered']})
json.dump(out,open(S+f'/private/forecast_{SEED}.json','w'),indent=1,sort_keys=True)
print(json.dumps({k:v for k,v in out.items() if k!='lists'}))
