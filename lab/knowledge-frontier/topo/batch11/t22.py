# H-M: representation. Co-listing map (each CITING work's own categories) vs citation map (categories it cites).
own=[tuple(sorted(set(catlist[x].tolist()))) for x in SETS]; rC,NC,_,_=analyse(P0); rO,NO,_,_=analyse(own)
com=[t for t in rC if t in rO]; a=T3["A"]
emit({"task":"t22_colisting_vs_citation","N":NC,"tri_citation":len(rC),"tri_colisting":len(rO),"common":len(com),
 "spearman":round(spearman(np.array([rC[t][2] for t in com]),np.array([rO[t][2] for t in com])),3) if com else None,
 "A_colisting":{"obs":rO[a][0],"exp":round(rO[a][1],1),"ratio":round(rO[a][2],4),"pct_low":pct_rank(rO,a)} if a in rO else "not testable"})
