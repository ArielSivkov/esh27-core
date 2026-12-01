import json, sys, numpy as np
from scipy.stats import spearmanr, rankdata
S=sys.argv[1]
pc=json.load(open(S+'/h3data/pair_counts.json')); d=json.load(open(S+'/colab/llm1/mirror_llm.partial.json'))
N=pc['N']; cnt=pc['cnt']; cats=d['cats']
keep=[i for i,c in enumerate(cats) if c in cnt]; names=[cats[i] for i in keep]; n=len(names)
idx={c:k for k,c in enumerate(names)}
C=np.zeros((n,n))
for a,b,v in pc['pair']:
    if a in idx and b in idx and a!=b: C[idx[a],idx[b]]=C[idx[b],idx[a]]=v
E=np.outer([cnt[c] for c in names],[cnt[c] for c in names])/N
L=np.log((C+.5)/(E+.5))
iu=np.triu_indices(n,1); rng=np.random.default_rng(27)
def mantel(A,B,P=9999):
    r=spearmanr(A[iu],B[iu])[0]; rb=rankdata(B[iu]); ge=0
    for _ in range(P):
        p=rng.permutation(n); ge+= spearmanr(A[np.ix_(p,p)][iu],rb)[0]>=r
    return r,(ge+1)/(P+1)
out={'n_cats':n,'missing':[c for c in cats if c not in cnt],'models':{}}
rk={}
for k,M in d['maps'].items():
    M=np.array(M)[np.ix_(keep,keep)]; r,p=mantel(L,M)
    out['models'][k]={'mantel_spearman':round(float(r),4),'p':p,'H3_pass':bool(r>=0.3 and p<=0.01)}
    rk[k]=rankdata(M[iu])/len(iu[0])
rc=rankdata(L[iu])/len(iu[0]); ks=list(rk)
dm=np.mean([rk[k]-rc for k in ks],0); same=np.sign(rk[ks[0]]-rc)==np.sign(rk[ks[1]]-rc)
def top(sign):
    o=np.argsort(-sign*dm); return [[names[iu[0][j]],names[iu[1][j]],round(float(rc[j]),3),round(float(np.mean([rk[k][j] for k in ks])),3)] for j in o if same[j]][:15]
out['model_closer_than_citations']=top(1); out['citations_closer_than_model']=top(-1)
print(json.dumps(out,ensure_ascii=False))
