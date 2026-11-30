# ratio by citing-work year (arXiv submission year), IPF recomputed inside each year slice
cy=years[np.array(list(SETS.keys()))]; Plist=list(SETS.values()); res={}
for k,t in T3.items():
    res[k]={}
    for y in range(2010,2027):
        sel=[s for s,yy in zip(Plist,cy) if yy==y]; n=len(sel)
        if n<1000: continue
        M=np.array([[c in s for c in t] for s in sel],bool); cx,cyy,cz=M.sum(0)
        nxy=(M[:,0]&M[:,1]).sum(); nxz=(M[:,0]&M[:,2]).sum(); nyz=(M[:,1]&M[:,2]).sum(); o=int(M.all(1).sum())
        e=ipf_c(n,cx,cyy,cz,nxy,nxz,nyz); res[k][str(y)]={"n":n,"obs":o,"exp":round(e,1),"ratio":round((o+.5)/(e+.5),3),"testable":bool(e>=5)}
emit({"task":"t05_year_slices","checks":res})
