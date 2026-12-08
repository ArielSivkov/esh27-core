# H-T2: rolling cutoffs. For Y in 2010..2020 discover on citing<=Y, test same triangles on citing>Y.
res={}
for Y in range(2010,2021):
    E_=[tuple(sorted(SETS[x])) for x in SETS if 0<years[x]<=Y]; L_=[tuple(sorted(SETS[x])) for x in SETS if years[x]>Y]
    rE,_,_,_=analyse(E_); rL,_,_,_=analyse(L_,tris=list(rE)); com=[t for t in rE if t in rL]
    if not com: res[Y]=None; continue
    thr=float(np.quantile([v[2] for v in rE.values()],.05)); low=[t for t in com if rE[t][2]<=thr and rE[t][2]<0.5]
    sl=float(np.mean([rL[t][2]<1 for t in low])) if low else None; sa=float(np.mean([rL[t][2]<1 for t in com]))
    res[Y]={"n_early":len(E_),"n_late":len(L_),"common":len(com),"n_low":len(low),"share_low_lt1":None if sl is None else round(sl,3),"share_all_lt1":round(sa,3),
            "rho":round(spearman(np.array([rE[t][2] for t in com]),np.array([rL[t][2] for t in com])),3)}
    print(Y,res[Y],flush=True)
ok=[v for v in res.values() if v and v["share_low_lt1"] is not None]
emit({"task":"t18_rolling_cutoffs","by_year":res,"share_cutoffs_low_beats_all_by_0.2":round(float(np.mean([v["share_low_lt1"]-v["share_all_lt1"]>=0.2 for v in ok])),3) if ok else None})
