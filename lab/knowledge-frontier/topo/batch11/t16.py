# H-R: robustness of A to analysis thresholds (vary one at a time around minpair=300, minexp=20, maxset=40).
cfg=[(300,20,40),(150,20,40),(600,20,40),(300,10,40),(300,50,40),(300,20,20),(300,20,80)]; out={}
for mp,me,ms in cfg:
    r,N,_,_=analyse(P0,minpair=mp,minexp=me,maxset=ms); a=T3["A"]
    if a in r:
        rank=1+sum(v[2]<r[a][2] for v in r.values()); out[f"{mp}/{me}/{ms}"]={"n_tri":len(r),"A_ratio":round(r[a][2],4),"A_rank":rank,"A_pct_low":pct_rank(r,a)}
    else: out[f"{mp}/{me}/{ms}"]={"n_tri":len(r),"A":"not testable"}
    print(mp,me,ms,out[f"{mp}/{me}/{ms}"],flush=True)
emit({"task":"t16_threshold_robustness","configs":out,"A_bottom5_all":all(isinstance(v.get("A_pct_low"),float) and v["A_pct_low"]<0.05 for v in out.values())})
