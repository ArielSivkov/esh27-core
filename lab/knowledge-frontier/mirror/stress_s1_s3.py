# Stress tests S1-S3 (PREREG_stress_v0): TF-IDF baseline, within/between archive, citation-definition sensitivity.
import json,sys,numpy as np
from scipy.stats import spearmanr,rankdata
from sklearn.feature_extraction.text import TfidfVectorizer
S=sys.argv[1]; rng=np.random.default_rng(27)
a=json.load(open(S+'/colab/llm1/mirror_llm.partial.json')); cats=a['cats']; n=len(cats); iu=np.triu_indices(n,1)
maps={k:np.array(v) for k,v in a['maps'].items()}
for f in ['qwen','olmo','mistral','phi']:
    try: maps.update({k:np.array(v) for k,v in json.load(open(f'{S}/kg/maps_{f}.json'))['maps'].items()})
    except FileNotFoundError: pass
# S1 TF-IDF map on the identical sample
ab=json.load(open(S+'/arx/abstracts.json')); y=np.array(a['y']); txt=[ab[i] for i in a['sample_ids']]
X=TfidfVectorizer(ngram_range=(1,2),min_df=3,sublinear_tf=True,stop_words='english').fit_transform(txt)
Z=np.stack([np.asarray(X[y==c].mean(0)).ravel() for c in range(n)]); Z=Z-np.asarray(X.mean(0)).ravel(); Zn=Z/np.linalg.norm(Z,axis=1,keepdims=True)
maps['TF-IDF']=Zn@Zn.T
# citation maps
pc=json.load(open(S+'/h3data/pair_counts.json')); N=pc['N']; cnt=np.array([pc['cnt'][c] for c in cats],float); idx={c:i for i,c in enumerate(cats)}
C=np.zeros((n,n))
for p,q,v in pc['pair']:
    if p in idx and q in idx and p!=q: C[idx[p],idx[q]]=C[idx[q],idx[p]]=v
cit={'lift':np.log((C+.5)/(np.outer(cnt,cnt)/N+.5)),'jaccard':C/(cnt[:,None]+cnt[None,:]-C),'cosine':C/np.sqrt(np.outer(cnt,cnt))}
arch=np.array([c.split('.')[0] for c in cats]); same=(arch[:,None]==arch[None,:])[iu]
def partial(A,B):  # Spearman of A,B after regressing the same-archive indicator out of both ranks
    D=np.c_[np.ones(len(same)),same.astype(float)]
    def res(v): r=rankdata(v); return r-D@np.linalg.lstsq(D,r,rcond=None)[0]
    return float(np.corrcoef(res(A),res(B))[0,1])
def perm_p(A_mat,B,stat,P=999):
    r=stat(A_mat[iu],B); ge=0
    for _ in range(P):
        p=rng.permutation(n); ge+=stat(A_mat[np.ix_(p,p)][iu],B)>=r
    return round(r,4),(ge+1)/(P+1)
out={'n_pairs':len(iu[0]),'within_archive_pairs':int(same.sum()),'maps':{}}
L=cit['lift'][iu]
for k,M in maps.items():
    m=M[iu]; o={}
    for cn,cm in cit.items(): o['rho_'+cn]=round(float(spearmanr(m,cm[iu])[0]),4)
    o['rho_within_archive']=round(float(spearmanr(m[same],L[same])[0]),4)
    o['rho_between_archive']=round(float(spearmanr(m[~same],L[~same])[0]),4)
    o['partial_mantel_lift'],o['partial_p']=perm_p(M,L,partial)
    out['maps'][k]=o
print(json.dumps(out,ensure_ascii=False))
