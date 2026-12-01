# H-D1/H-D2: are the 66 bridge papers of A concentrated in few author groups / reference-heavy, versus citing works covering only 2 of 3 categories?
a=T3["A"]; br=[x for x in SETS if all(c in SETS[x] for c in a)]; ctl=[x for x in SETS if sum(c in SETS[x] for c in a)==2]
nref=np.bincount(EA,minlength=len(ids)); need={W[int(ids[x])] for x in br+ctl}
auth={}
for f in sorted(hfs.ls("datasets/librarian-bots/arxiv-metadata-snapshot/data",detail=False)):
    if f.endswith(".parquet"):
        with hfs.open(f,"rb",block_size=8*2**20) as h: t=pq.read_table(h,columns=["id","authors_parsed"])
        for i,ap in zip(t["id"].to_pylist(),t["authors_parsed"].to_pylist()):
            if i.lower() in need: auth[i.lower()]=[(p[0].lower()+"|"+(p[1][:1].lower() if len(p)>1 and p[1] else "")) for p in ap if p and p[0]]
def top5(xs):
    c=collections.Counter(); 
    for x in xs:
        for k in set(auth.get(W[int(ids[x])],[])): c[k]+=1
    return sum(v for _,v in c.most_common(5))/max(len(xs),1), c.most_common(1)[0][1] if c else 0
obs,mx=top5(br); rng=np.random.default_rng(27); ctrl=[top5([ctl[j] for j in rng.choice(len(ctl),len(br),replace=False)])[0] for _ in range(1000)]
p=float((np.array(ctrl)>=obs).mean())
mb=float(np.median(nref[br])); mc=float(np.median(nref[ctl]))
emit({"task":"t12_authors_refs","n_bridge":len(br),"n_control_pool":len(ctl),"with_authors_bridge":sum(W[int(ids[x])] in auth for x in br),
 "top5_author_coverage_bridge":round(obs,3),"max_papers_one_author_bridge":mx,"control_top5_median":round(float(np.median(ctrl)),3),"control_top5_p95":round(float(np.quantile(ctrl,.95)),3),"perm_p":p,
 "median_refs_bridge":mb,"median_refs_control":mc,"ratio_refs":round(mb/max(mc,1),2)})
