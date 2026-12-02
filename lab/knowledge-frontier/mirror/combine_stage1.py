# Stage-1 combined analysis (PREREG_llm_v1 H2/H4, PREREG_pilot_v0 H3) over all saved maps.
import json,sys,itertools,numpy as np
from scipy.stats import rankdata
S=sys.argv[1]; a=json.load(open(S+'/colab/llm1/mirror_llm.partial.json')); cats=a['cats']; n=len(cats); iu=np.triu_indices(n,1)
maps={k:np.array(v) for k,v in a['maps'].items()}; summ={}
for f in ['qwen','olmo','mistral','phi']:
    d=json.load(open(f'{S}/kg/maps_{f}.json')); assert d['cats']==cats and set(d['sample_ids'])==set(a['sample_ids'])
    maps.update({k:np.array(v) for k,v in d['maps'].items()}); summ.update(json.load(open(f'{S}/kg/sum_{f}.json'))['maps'])
s0=json.load(open(S+'/colab/llm1/mirror_llm.partial.json'))
pc=json.load(open(S+'/h3data/pair_counts.json')); N=pc['N']; cnt=np.array([pc['cnt'][c] for c in cats],float); idx={c:i for i,c in enumerate(cats)}
C=np.zeros((n,n))
for p,q,v in pc['pair']:
    if p in idx and q in idx and p!=q: C[idx[p],idx[q]]=C[idx[q],idx[p]]=v
L=np.log((C+.5)/(np.outer(cnt,cnt)/N+.5))
def mantel(A,B,P):
    g=np.random.default_rng(27); a_=rankdata(A[iu]); r=float(np.corrcoef(a_,rankdata(B[iu]))[0,1]); ge=0
    for _ in range(P): p=g.permutation(n); ge+=np.corrcoef(a_,rankdata(B[np.ix_(p,p)][iu]))[0,1]>=r
    return round(r,4),(ge+1)/(P+1)
prim=[k for k in maps if '@' not in k or k.endswith('@0.5')]
out={'primary':prim}
out['H2_pairs']=[[x,y,*mantel(maps[x],maps[y],999)] for x,y in itertools.combinations(prim,2)]
out['H2_pass_all']=all(r>=0.6 and p<=0.001 for _,_,r,p in out['H2_pairs'])
out['H3']={k:mantel(L,maps[k],999) for k in maps}
out['layers_vs_primary']=[[x,y,*mantel(maps[x],maps[y],199)] for x in maps if x not in prim for y in prim if y.split('@')[0]!=x.split('@')[0]]
out['H4']={k:summ[k]['triangles']['mathCO_NT_RT'] for k in prim if k in summ}
print(json.dumps(out))
