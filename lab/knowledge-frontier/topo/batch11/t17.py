# H-X: cross-listing artifact? Use only the PRIMARY (first-listed) arXiv category of each cited work.
sets=collections.defaultdict(set)
for x,j in zip(EA.tolist(),EB.tolist()): sets[x].add(int(catlist[j][0]))
P1=[tuple(sorted(s)) for s in sets.values()]; r,N,_,_=analyse(P1)
o={}
for k,t in T3.items():
    o[k]={"obs":r[t][0],"exp":round(r[t][1],1),"ratio":round(r[t][2],4),"rank":1+sum(v[2]<r[t][2] for v in r.values()),"pct_low":pct_rank(r,t)} if t in r else "not testable"
emit({"task":"t17_primary_only","N":N,"n_tri":len(r),"triples":o})
