# H-X2: is triangle A (and hollowness in general) a product of cross-listing? Follow-up to t17. Pre-registered in PREREG_batch11.md (addendum 3).
a=T3["A"]
byc=collections.defaultdict(list)
for x,j in zip(EA.tolist(),EB.tolist()): byc[x].append(j)
csets=[frozenset(c.tolist()) for c in catlist]
def cover(x,cs):
    return any(all(c in csets[j] for c in cs) for j in byc[x])
dec={}
for p in itertools.combinations(a,2):
    xs=[x for x in SETS if p[0] in SETS[x] and p[1] in SETS[x]]
    dec[allc[p[0]]+"+"+allc[p[1]]]={"citing":len(xs),"single_work_share":round(sum(cover(x,p) for x in xs)/max(len(xs),1),3),
        "works_listed_in_both":int(sum(1 for s in csets if p[0] in s and p[1] in s))}
br=[x for x in SETS if all(c in SETS[x] for c in a)]
tri={"bridges":len(br),"bridges_via_single_triple_listed_work":int(sum(cover(x,a) for x in br)),"works_listed_in_all_three":int(sum(1 for s in csets if all(c in s for c in a))),
     "median_cited_works_bridge":float(np.median([len(set(byc[x])) for x in br])) if br else None}
# all triangles: share of each pair's co-occurrences that a single cross-listed cited work already carries
real,N,cnt,pair=analyse(P0); single=collections.Counter()
for x,js in byc.items():
    S=set()
    for j in set(js): S.update(itertools.combinations(sorted(csets[j]),2))
    single.update(S)
def sh(p): return single[p]/pair[p] if pair[p] else 0.0
tl=list(real); ms=np.array([np.mean([sh(p) for p in itertools.combinations(t,2)]) for t in tl]); rt=np.array([real[t][2] for t in tl])
ia=tl.index(a)
allp=sorted({p for t in tl for p in itertools.combinations(t,2)})
# primary-category-only representation with relaxed thresholds
sets=collections.defaultdict(set)
for x,j in zip(EA.tolist(),EB.tolist()): sets[x].add(int(catlist[j][0]))
P1=[tuple(sorted(s)) for s in sets.values()]; prim={}
for mp,me in [(300,20),(100,5),(50,5),(30,3)]:
    r,_,_,pr=analyse(P1,minpair=mp,minexp=me)
    o={"n_tri":len(r),"A_pairs":[pr[(a[0],a[1])],pr[(a[0],a[2])],pr[(a[1],a[2])]]}
    if a in r: o.update({"obs":r[a][0],"exp":round(r[a][1],1),"ratio":round(r[a][2],4),"rank":1+sum(v[2]<r[a][2] for v in r.values()),"pct_low":pct_rank(r,a)})
    else: o["A"]="not testable"
    prim[f"{mp}/{me}"]=o; print(mp,me,o,flush=True)
emit({"task":"t23_crosslisting","A_pairs":dec,"A_triple":tri,"n_tri":len(tl),
 "spearman_ratio_vs_mean_single_share":round(spearman(rt,ms),3),"median_single_share_over_strong_pairs":round(float(np.median([sh(p) for p in allp])),3),
 "A_mean_single_share":round(float(ms[ia]),3),"A_single_share_pct_high":round(float((ms<ms[ia]).mean()),3),"primary_only":prim})
