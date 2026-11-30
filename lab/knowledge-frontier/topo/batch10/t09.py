base,N,cnt,pair=analyse(P0); tl=sorted(base); bv=np.array([base[t][2] for t in tl]); Plist=list(P0); rng=np.random.default_rng(27); res=[]
cut=set(tl[i] for i in np.argsort(bv)[:max(1,int(.05*len(tl)))])
for frac in (.5,.25):
    for seed in range(5):
        sel=[Plist[i] for i in np.sort(rng.choice(len(Plist),int(frac*len(Plist)),replace=False))]
        rows,_,_,_=analyse(sel,tris=tl,minexp=frac*10,minpair=0)
        com=[t for t in tl if t in rows]; sv=np.array([rows[t][2] for t in com]); bb=np.array([base[t][2] for t in com])
        low=set(com[i] for i in np.argsort(sv)[:max(1,int(.05*len(com)))])
        r={"frac":frac,"seed":seed,"common":len(com),"spearman":round(spearman(sv,bb),4),"bottom5_overlap":round(len(low&cut)/max(len(low),1),3)}
        for k,t in T3.items(): r[k]=(round(rows[t][2],3) if t in rows else None)
        res.append(r)
emit({"task":"t09_stability","runs":res,"base":rep(base)})
