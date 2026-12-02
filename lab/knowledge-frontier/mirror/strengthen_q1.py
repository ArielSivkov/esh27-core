# PREREG_strengthen_v1: Q1 (recover official arXiv archives), Louvain-community agreement with citations, baselines (shuffle, TF-IDF, category-description only).
import json,sys,numpy as np,networkx as nx
from scipy.stats import rankdata
from scipy.cluster.hierarchy import linkage,fcluster
from scipy.spatial.distance import squareform
from sklearn.metrics import adjusted_rand_score as ARI, normalized_mutual_info_score as NMI
from sklearn.feature_extraction.text import TfidfVectorizer
from sentence_transformers import SentenceTransformer
S=sys.argv[1]; a=json.load(open(S+'/colab/llm1/mirror_llm.partial.json')); cats=a['cats']; n=len(cats); iu=np.triu_indices(n,1)
maps={k:np.array(v) for k,v in a['maps'].items()}
for f in ['qwen','olmo','mistral','phi']: maps.update({k:np.array(v) for k,v in json.load(open(f'{S}/kg/maps_{f}.json'))['maps'].items()})
pc=json.load(open(S+'/h3data/pair_counts.json')); N=pc['N']; cnt=np.array([pc['cnt'][c] for c in cats],float); idx={c:i for i,c in enumerate(cats)}
C=np.zeros((n,n))
for p,r,v in pc['pair']:
    if p in idx and r in idx and p!=r: C[idx[p],idx[r]]=C[idx[r],idx[p]]=v
maps['citations']=np.log((C+.5)/(np.outer(cnt,cnt)/N+.5))
ab=json.load(open(S+'/arx/abstracts.json')); y=np.array(a['y']); X=TfidfVectorizer(ngram_range=(1,2),min_df=3,sublinear_tf=True,stop_words='english').fit_transform([ab[i] for i in a['sample_ids']])
Z=np.stack([np.asarray(X[y==c].mean(0)).ravel() for c in range(n)])-np.asarray(X.mean(0)).ravel(); Zn=Z/np.linalg.norm(Z,axis=1,keepdims=True); maps['TF-IDF']=Zn@Zn.T
desc=json.load(open(S+'/tax/desc.json')); txt=[desc.get(c,c) for c in cats]
E=SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2",device="cpu").encode(txt,normalize_embeddings=True); E=E-E.mean(0); E/=np.linalg.norm(E,axis=1,keepdims=True); maps['names-only']=E@E.T
arch=[c.split('.')[0] for c in cats]; A=np.unique(arch,return_inverse=True)[1]; k=len(set(arch))
def R(M): r=np.zeros((n,n)); r[iu]=rankdata(M[iu])/len(iu[0]); return r+r.T
def hclust(M): D=1-R(M); np.fill_diagonal(D,0); return fcluster(linkage(squareform(D,checks=False),'average'),k,'maxclust')
def louv(M,kk=10):
    Rm=R(M); G=nx.Graph()
    for i in range(n):
        for j in np.argsort(-Rm[i])[1:kk+1]: G.add_edge(i,int(j),weight=float(Rm[i,j]))
    com=nx.community.louvain_communities(G,seed=27); lab=np.zeros(n,int)
    for c_,s in enumerate(com):
        for i in s: lab[i]=c_
    return lab
g=np.random.default_rng(27)
shuf=[]
for _ in range(1000): p=g.permutation(n); shuf.append(ARI(A,hclust(maps['citations'][np.ix_(p,p)])))
Lc=louv(maps['citations'])
out={'k_archives':k,'n_desc_found':sum(c in desc for c in cats),'shuffle_ARI_p99':round(float(np.quantile(shuf,.99)),4),'maps':{}}
for kname,M in maps.items():
    h=hclust(M); L=louv(M)
    out['maps'][kname]={'ARI_archives':round(ARI(A,h),4),'NMI_archives':round(NMI(A,h),4),'louvain_n':int(L.max()+1),'NMI_louvain_vs_citations':round(NMI(Lc,L),4),'NMI_louvain_vs_archives':round(NMI(A,L),4)}
ls=[]
for _ in range(200): p=g.permutation(n); ls.append(NMI(Lc,louv(maps['citations'][np.ix_(p,p)])))
out['shuffle_NMI_louvain_vs_citations_p99']=round(float(np.quantile(ls,.99)),4)
print(json.dumps(out))
