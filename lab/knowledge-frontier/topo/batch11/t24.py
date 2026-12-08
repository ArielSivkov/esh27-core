# H-K: does hollowness survive in citing works with long resolved reference lists? Pre-registered in PREREG_batch11.md (addendum 5).
# Answers the external-review objection: short lists (about 3.3 resolved references) plus dual-listed cited works inflate pairs, not triples.
a=T3["A"]; np.seterr(all="ignore")
byc=collections.defaultdict(set)
for x,j in zip(EA.tolist(),EB.tolist()): byc[x].add(j)
k={x:len(js) for x,js in byc.items()}
real,N,cnt,pair=analyse(P0); tris=list(real)
mtris=[t for t in tris if all(allc[c].startswith("math.") for c in t)]
kv=np.array(list(k.values()))
hist={str(q):int((kv==q).sum()) for q in range(1,10)}; hist[">=10"]=int((kv>=10).sum()); hist[">=20"]=int((kv>=20).sum())
strata=[("k=1",1,1),("k=2",2,2),("k=3-4",3,4),("k=5-9",5,9),("k=10-19",10,19),("k>=20",20,10**9),("k>=2",2,10**9),("k>=5",5,10**9),("k>=10",10,10**9)]
res={}
for name,lo,hi in strata:
    P=[tuple(sorted(SETS[x])) for x in SETS if lo<=k[x]<=hi]
    r,n,c,pr=analyse(P,minexp=5,tris=tris,maxset=200)
    vals=np.array([v[2] for v in r.values()]); mv=np.array([r[t][2] for t in mtris if t in r])
    o={"n_citing":n,"n_testable":len(r),"median_ratio":round(float(np.median(vals)),3) if len(vals) else None,
       "share_lt_0.5":round(float((vals<0.5).mean()),3) if len(vals) else None,
       "math_testable":int(len(mv)),"math_median_ratio":round(float(np.median(mv)),3) if len(mv) else None,
       "A_pairs":[pr[(a[0],a[1])],pr[(a[0],a[2])],pr[(a[1],a[2])]]}
    if a in r:
        o.update({"A_obs":r[a][0],"A_exp":round(r[a][1],1),"A_ratio":round(r[a][2],4),"A_rank":1+sum(v[2]<r[a][2] for v in r.values()),
                  "A_pct_low":pct_rank(r,a),"A_rank_math":1+int((mv<r[a][2]).sum())})
    else:
        e=ipf_c(n,c[a[0]],c[a[1]],c[a[2]],pr[(a[0],a[1])],pr[(a[0],a[2])],pr[(a[1],a[2])])
        o["A"]="not testable (expected<5)"; o["A_exp"]=None if e!=e else round(e,2)
    common=[t for t in tris if t in r]
    if len(common)>20: o["spearman_vs_full"]=round(spearman(np.array([real[t][2] for t in common]),np.array([r[t][2] for t in common])),3)
    res[name]=o; print(name,o,flush=True)
emit({"task":"t24_refcount_strata","k_hist":hist,"mean_k":round(float(kv.mean()),2),"median_k":float(np.median(kv)),
      "n_tri_full":len(tris),"n_math_full":len(mtris),"strata":res})
