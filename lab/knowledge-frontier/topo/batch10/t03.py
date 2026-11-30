# alternative null: shuffle cited endpoints among edges whose cited work has the same PRIMARY category (preserves each citing work's per-primary-category out-degree and every cited work's in-degree)
base,N,cnt,pair=analyse(P0); tl=sorted(base); prim=np.array([c[0] for c in catlist],np.int16)[EB]
rng=np.random.default_rng(27); res=[]
for s in range(5):
    eb=EB.copy()
    for pc_ in np.unique(prim):
        m=np.where(prim==pc_)[0]; eb[m]=EB[rng.permutation(m)]
    Ps=[tuple(sorted(x)) for x in build_P(EA,eb).values()]
    nl,_,_,_=analyse(Ps,tris=tl,minexp=0)
    res.append({t:nl[t][0] for t in tl if t in nl})
nullmean={t:float(np.mean([r.get(t,0) for r in res])) for t in tl}
ratio={t:(base[t][0]+.5)/(nullmean[t]+.5) for t in tl}
vals=np.array([ratio[t] for t in tl]); ipfr=np.array([base[t][2] for t in tl])
d={"task":"t03_stratified_swap_null","n_triangles":len(tl),"spearman_vs_ipf":round(spearman(vals,ipfr),4),
 "share_obs_over_null_lt_0.5":round(float((vals<0.5).mean()),4),"median_obs_over_null":round(float(np.median(vals)),3)}
rk=sorted(tl,key=lambda t:ratio[t])
for k,t in T3.items():
    if t in ratio: d.setdefault("checks",{})[k]={"obs":base[t][0],"null_mean":round(nullmean[t],1),"obs_over_null":round(ratio[t],4),"rank_from_hollow":rk.index(t)+1,"of":len(rk),"pct_low":round(float((vals<ratio[t]).mean()),4)}
emit(d,{"top_hollow_null":[[ [allc[i] for i in t],base[t][0],round(nullmean[t],1),round(ratio[t],4)] for t in rk[:40]]})
