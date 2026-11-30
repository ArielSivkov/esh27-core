# citation lag (citing year - cited year, arXiv ids) inside bridge papers vs papers covering only 2 of the 3 categories
lag=(years[EA].astype(int)-years[EB].astype(int)); ok=(years[EA]>0)&(years[EB]>0)&(lag>=0)
byciting=collections.defaultdict(list)
for i in np.where(ok)[0].tolist(): byciting[int(EA[i])].append(int(lag[i]))
from scipy.stats import mannwhitneyu
res={}
for k,t in T3.items():
    H=[];C=[]
    for x,s in SETS.items():
        m=sum(c in s for c in t)
        if x not in byciting: continue
        if m==3: H+=byciting[x]
        elif m==2: C+=byciting[x]
    H=np.array(H);C=np.array(C)
    res[k]={"n_edges_bridge":len(H),"n_edges_two_of_three":len(C),"median_lag_bridge":float(np.median(H)) if len(H) else None,"median_lag_two":float(np.median(C)) if len(C) else None,
        "mean_lag_bridge":round(float(H.mean()),2) if len(H) else None,"mean_lag_two":round(float(C.mean()),2) if len(C) else None,
        "mwu_p":float(mannwhitneyu(H,C).pvalue) if len(H)>20 and len(C)>20 else None}
emit({"task":"t10_citation_lag","checks":res})
