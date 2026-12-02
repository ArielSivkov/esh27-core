# S4: Spearman vs citations (lift) on the seed-28 draw, for MiniLM, bge and TF-IDF; compare with seed 27.
import json,sys,numpy as np
from scipy.stats import spearmanr
from sklearn.feature_extraction.text import TfidfVectorizer
S=sys.argv[1]; o=json.load(open(S+'/kg/s4s5_out.json')); d=json.load(open(S+'/arx/draw28.json')); cats=o['cats']; assert cats==d['cats']; n=len(cats); iu=np.triu_indices(n,1)
pc=json.load(open(S+'/h3data/pair_counts.json')); N=pc['N']; cnt=np.array([pc['cnt'][c] for c in cats],float); idx={c:i for i,c in enumerate(cats)}
C=np.zeros((n,n))
for p,q,v in pc['pair']:
    if p in idx and q in idx and p!=q: C[idx[p],idx[q]]=C[idx[q],idx[p]]=v
L=np.log((C+.5)/(np.outer(cnt,cnt)/N+.5))[iu]
y=np.array(d['y']); X=TfidfVectorizer(ngram_range=(1,2),min_df=3,sublinear_tf=True,stop_words='english').fit_transform(d['abs'])
Z=np.stack([np.asarray(X[y==c].mean(0)).ravel() for c in range(n)])-np.asarray(X.mean(0)).ravel(); Zn=Z/np.linalg.norm(Z,axis=1,keepdims=True)
maps={**{k:np.array(v) for k,v in o['S4'].items()},'TF-IDF':Zn@Zn.T}
s27={'sentence-transformers/all-MiniLM-L6-v2':0.7176,'BAAI/bge-small-en-v1.5':0.7208,'TF-IDF':0.7156}
p27=json.load(open(S+'/colab/llm1/mirror_llm.partial.json'))['maps']
res={}
for k,M in maps.items():
    r=float(spearmanr(M[iu],L)[0]); res[k]={'rho_seed28':round(r,4),'rho_seed27':s27[k],'diff':round(r-s27[k],4),
      'map_vs_seed27_map':round(float(spearmanr(M[iu],np.array(p27[k])[iu])[0]),4) if k in p27 else None}
print(json.dumps(res))
