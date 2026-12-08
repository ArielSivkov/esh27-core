# H-T: temporal holdout. Discover on citing works <=2017, test the same triangles on citing works >=2018.
E_=[tuple(sorted(SETS[x])) for x in SETS if 0<years[x]<=2017]; L_=[tuple(sorted(SETS[x])) for x in SETS if years[x]>=2018]
rE,NE,_,_=analyse(E_); rL,NL,_,_=analyse(L_,tris=list(rE))
com=[t for t in rE if t in rL]; thr=float(np.quantile([v[2] for v in rE.values()],.05))
low=[t for t in com if rE[t][2]<=thr and rE[t][2]<0.5]
sl=float(np.mean([rL[t][2]<1 for t in low])) if low else None; sa=float(np.mean([rL[t][2]<1 for t in com]))
rho=spearman(np.array([rE[t][2] for t in com]),np.array([rL[t][2] for t in com]))
a=T3["A"]
emit({"task":"t15_temporal_holdout","N_early":NE,"N_late":NL,"tri_early":len(rE),"tri_common":len(com),"early_p5_thr":round(thr,4),
 "n_low_early_testable_late":len(low),"share_low_still_lt1_late":None if sl is None else round(sl,3),"share_all_lt1_late":round(sa,3),
 "n_low_filled_ge1":int(sum(rL[t][2]>=1 for t in low)),"spearman_early_late":round(rho,3),
 "A_early":[rE[a][0],round(rE[a][1],1),round(rE[a][2],4)] if a in rE else None,"A_late":[rL[a][0],round(rL[a][1],1),round(rL[a][2],4)] if a in rL else None,
 "A_pct_low_late":pct_rank(rL,a)})
