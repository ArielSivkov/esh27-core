# H-B: bootstrap of citing works (fixed triangle set). Rank of A and stability of the 20 most hollow. Time-capped at 10.5h.
real,N,_,_=analyse(P0); tris=list(real); top=set(sorted(tris,key=lambda t:real[t][2])[:20]); a=T3["A"]
rng=np.random.default_rng(20); ranks=[]; jac=[]; T=time.time(); b=0
while b<300 and time.time()-T<10.5*3600:
    P=[P0[i] for i in rng.integers(0,len(P0),len(P0))]; r,_,_,_=analyse(P,tris=tris)
    if a in r: ranks.append(1+sum(v[2]<r[a][2] for v in r.values()))
    tb=set(sorted(r,key=lambda t:r[t][2])[:20]); jac.append(len(top&tb)/len(top|tb)); b+=1
    if b%10==0: print("boot",b,round(time.time()-T),flush=True)
ranks=np.array(ranks)
emit({"task":"t20_bootstrap_rank","n_boot":b,"A_rank_median":float(np.median(ranks)),"A_rank_p95":float(np.quantile(ranks,.95)),"share_A_rank_le10":round(float((ranks<=10).mean()),3),
 "top20_jaccard_median":round(float(np.median(jac)),3),"top20_jaccard_p05":round(float(np.quantile(jac,.05)),3)})
