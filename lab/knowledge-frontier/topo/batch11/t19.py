# H-N: empirical null by label permutation. Category sets of cited works are permuted among cited works with the same primary category
# AMENDED 8.12 before launch (red team): permute within the same arXiv year of the cited work, NOT within primary category
# (a within-primary null keeps the primary-category co-citation structure that defines A, so it could not test A).
real,N,_,_=analyse(P0); tris=list(real); prim=years; groups=collections.defaultdict(list)
for j,p in enumerate(prim): groups[p].append(j)
rng=np.random.default_rng(19); below=collections.Counter(); sums=collections.defaultdict(float); sq=collections.defaultdict(float); n=0; T=time.time()
while n<400 and time.time()-T<10.5*3600:
    perm=np.arange(len(catlist))
    for g in groups.values(): g=np.array(g); perm[g]=g[rng.permutation(len(g))]
    sets=collections.defaultdict(set)
    for x,j in zip(EA.tolist(),perm[EB].tolist()): sets[x].update(catlist[j].tolist())
    r,_,_,_=analyse([tuple(sorted(s)) for s in sets.values()],tris=tris,minexp=0)
    for t in tris:
        v=r[t][2] if t in r else 1.0; sums[t]+=np.log(v); sq[t]+=np.log(v)**2
        if v<=real[t][2]: below[t]+=1
    n+=1
    if n%10==0: print("perm",n,round(time.time()-T),flush=True)
zs={t:(np.log(real[t][2])-sums[t]/n)/max(np.sqrt(sq[t]/n-(sums[t]/n)**2),1e-9) for t in tris}
pv={t:(below[t]+1)/(n+1) for t in tris}; a=T3["A"]; order=sorted(tris,key=lambda t:zs[t])
emit({"task":"t19_perm_null","n_perm":n,"n_tri":len(tris),"n_p_lt_0.01":int(sum(v<0.01 for v in pv.values())),"expected_by_chance":round(0.01*len(tris),1),
 "A_p":round(pv[a],4),"A_z":round(float(zs[a]),2),"A_rank_by_z":order.index(a)+1,"B_p":round(pv.get(T3["B"],float("nan")),4),"C_p":round(pv.get(T3["C"],float("nan")),4)})
