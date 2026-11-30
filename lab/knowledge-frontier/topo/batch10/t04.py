# bootstrap over citing works for the three named triangles
Plist=list(SETS.values()); n=len(Plist); rng=np.random.default_rng(27); B=300
res={}
for k,t in T3.items():
    M=np.array([[c in s for c in t] for s in Plist],bool)  # n x 3
    obs=M.all(1)
    r=[]
    for _ in range(B):
        w=np.bincount(rng.integers(0,n,n),minlength=n).astype(float)
        N=w.sum(); cx,cy,cz=[(w*M[:,i]).sum() for i in range(3)]
        nxy=(w*(M[:,0]&M[:,1])).sum(); nxz=(w*(M[:,0]&M[:,2])).sum(); nyz=(w*(M[:,1]&M[:,2])).sum()
        o=(w*obs).sum(); e=ipf_c(N,cx,cy,cz,nxy,nxz,nyz); r.append(((o+.5)/(e+.5),o,e))
    r=np.array(r); res[k]={"obs_full":int(obs.sum()),"ratio_median":round(float(np.median(r[:,0])),4),"ci95":[round(float(np.quantile(r[:,0],.025)),4),round(float(np.quantile(r[:,0],.975)),4)],"share_ratio_lt_0.5":round(float((r[:,0]<.5).mean()),4),"share_ratio_lt_1":round(float((r[:,0]<1).mean()),4)}
emit({"task":"t04_bootstrap","B":B,"checks":res})
