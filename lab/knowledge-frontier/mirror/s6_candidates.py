# PREREG_S6_v0: residual = rank(text proximity) - rank(citation lift); candidates with count, stability and vocabulary checks.
import json,sys,numpy as np
from scipy.stats import rankdata
from sklearn.feature_extraction.text import TfidfVectorizer
S=sys.argv[1]; a=json.load(open(S+'/colab/llm1/mirror_llm.partial.json')); cats=a['cats']; n=len(cats); iu=np.triu_indices(n,1)
maps={k:np.array(v) for k,v in a['maps'].items()}
for f in ['qwen','olmo','mistral','phi']: maps.update({k:np.array(v) for k,v in json.load(open(f'{S}/kg/maps_{f}.json'))['maps'].items()})
pc=json.load(open(S+'/h3data/pair_counts.json')); N=pc['N']; cnt=np.array([pc['cnt'][c] for c in cats],float); idx={c:i for i,c in enumerate(cats)}
C=np.zeros((n,n))
for p,r,v in pc['pair']:
    if p in idx and r in idx and p!=r: C[idx[p],idx[r]]=C[idx[r],idx[p]]=v
E=np.outer(cnt,cnt)/N; L=np.log((C+.5)/(E+.5))
ab=json.load(open(S+'/arx/abstracts.json')); y=np.array(a['y']); X=TfidfVectorizer(ngram_range=(1,2),min_df=3,sublinear_tf=True,stop_words='english').fit_transform([ab[i] for i in a['sample_ids']])
Z=np.stack([np.asarray(X[y==c].mean(0)).ravel() for c in range(n)])-np.asarray(X.mean(0)).ravel(); Zn=Z/np.linalg.norm(Z,axis=1,keepdims=True); W=Zn@Zn.T
b28=np.array(json.load(open(S+'/kg/s4s5_out.json'))['S4']['BAAI/bge-small-en-v1.5'])
rk=lambda M: rankdata(M[iu])/len(iu[0])
rc=rk(L); LLM=['Qwen/Qwen2.5-7B@0.5','allenai/OLMo-2-1124-7B@0.5','mistralai/Mistral-7B-v0.3@0.5','microsoft/Phi-4-mini-instruct@0.5']
PRIM=['sentence-transformers/all-MiniLM-L6-v2','BAAI/bge-small-en-v1.5']+LLM
Rm=np.mean([rk(maps[k]) for k in PRIM],0)-rc; Rw=rk(W)-rc; Rl=np.mean([rk(maps[k]) for k in LLM],0)-rc; Rb=Rl-Rw; R28=rk(b28)-rc
I,J=iu; okc=(cnt[I]>=2000)&(cnt[J]>=2000)&(E[I,J]>=20)
ALIAS={('math-ph','math.MP')}
def alias(i,j):
    a_,b_=cats[i],cats[j]; return (a_,b_) in ALIAS or (b_,a_) in ALIAS or ('.' not in a_ and '.' not in b_ and a_.split('-')[0]==b_.split('-')[0])
hist=lambda c: '.' not in c and c not in ('hep-th','hep-ph','hep-ex','hep-lat','gr-qc','quant-ph','nucl-th','nucl-ex','math-ph','astro-ph','cond-mat','nlin','physics','stat','econ','eess')
cand=[]
for k in range(len(I)):
    if Rm[k]>=0.5 and okc[k] and R28[k]>=0.4:
        i,j=I[k],J[k]
        cand.append({'pair':[cats[i],cats[j]],'R_model':round(float(Rm[k]),3),'R_words':round(float(Rw[k]),3),'R_bge28':round(float(R28[k]),3),
          'R_beyond':round(float(Rb[k]),3),'obs':int(C[i,j]),'exp':round(float(E[i,j]),1),'flag_words':bool(Rw[k]>=Rm[k]-0.05),'flag_alias_or_hist':bool(alias(i,j) or hist(cats[i]) or hist(cats[j]))})
cand.sort(key=lambda d:-d['R_model'])
o=np.argsort(-np.where(okc,Rb,-9))[:20]
beyond=[{'pair':[cats[I[k]],cats[J[k]]],'R_beyond':round(float(Rb[k]),3),'R_LLM':round(float(Rl[k]),3),'R_words':round(float(Rw[k]),3),'obs':int(C[I[k],J[k]]),'exp':round(float(E[I[k],J[k]]),1)} for k in o]
json.dump({'candidates':cand,'beyond_words':beyond},open(S+'/private/s6_candidates.json','w'),indent=1)
summ={'pairs':int(len(I)),'pass_count_filter':int(okc.sum()),'R_model>=0.5':int((Rm>=0.5).sum()),'candidates':len(cand),
 'candidates_flag_words':sum(d['flag_words'] for d in cand),'candidates_flag_alias_hist':sum(d['flag_alias_or_hist'] for d in cand),
 'clean_candidates':sum((not d['flag_words']) and (not d['flag_alias_or_hist']) for d in cand),
 'corr_Rmodel_Rwords':round(float(np.corrcoef(Rm,Rw)[0,1]),3),'corr_Rmodel_R28':round(float(np.corrcoef(Rm,R28)[0,1]),3),
 'beyond_top20_Rbeyond_range':[beyond[-1]['R_beyond'],beyond[0]['R_beyond']]}
print(json.dumps(summ))
