# PREREG_strengthen_v1 weakness 3: same papers, same IPF statistic, two kinds of sets: (a) categories each paper cites, (b) categories of its 20 bge neighbours.
import json,sys,itertools,collections,numpy as np
S=sys.argv[1]; a=json.load(open(S+'/colab/llm1/mirror_llm.partial.json')); cats=a['cats']
cs=json.load(open(S+'/kg/sample_cited_sets.json')); sid=[x.lower() for x in a['sample_ids']]; pos={x:i for i,x in enumerate(sid)}
rows=[pos[k] for k in cs if k in pos]
E=np.load(S+'/viz/bge_seed27.npy').astype(np.float32); y=np.array(a['y'])
sim=E[rows]@E.T; sim[np.arange(len(rows)),rows]=-2; nn=np.argsort(-sim,1)[:,:20]
Pa=[tuple(sorted(set(cs[sid[i]]))) for i in rows]; Pb=[tuple(sorted({cats[j] for j in y[r]})) for r in nn]
def ipf(N,cx,cy,cz,nxy,nxz,nyz):
    A=np.array([[N-cx-cy+nxy,cy-nxy],[cx-nxy,nxy]],float); B=np.array([[N-cx-cz+nxz,cz-nxz],[cx-nxz,nxz]],float); C=np.array([[N-cy-cz+nyz,cz-nyz],[cy-nyz,nyz]],float)
    X=np.ones((2,2,2))*N/8
    for _ in range(300): X*=(A/X.sum(2))[:,:,None]; X*=(B/X.sum(1))[:,None,:]; X*=(C/X.sum(0))[None,:,:]
    return float(X[1,1,1])
T=('math.CO','math.NT','math.RT')
def check(P):
    N=len(P); cnt=collections.Counter(); pair=collections.Counter(); tc=0
    for p in P:
        cnt.update(p); pair.update(itertools.combinations(p,2)); tc+=set(T)<=set(p)
    x,y_,z=T; e=ipf(N,cnt[x],cnt[y_],cnt[z],pair[(x,y_)],pair[(x,z)],pair[(y_,z)])
    return {'N':N,'cnt':[cnt[t] for t in T],'pairs':[pair[(x,y_)],pair[(x,z)],pair[(y_,z)]],'obs':tc,'exp':round(e,2),'ratio':round((tc+.5)/(e+.5),3),'testable':e>=10}
print(json.dumps({'papers_with_citations':len(rows),'of':len(sid),'math_trio_papers_in_subset':int(sum(cats[y[i]] in T for i in rows)),'a_cited':check(Pa),'b_neighbours':check(Pb)}))
