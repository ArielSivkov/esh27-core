# H-D1c (pre-registered, entry 27): is author concentration specific to the hollow bridge? control = non-hollow math-only triples (ratio>=0.9, exp>=100), 66 random bridge papers each, 200 reps
rows,N,cnt,pair=analyse(P0)
ok=[t for t,v in rows.items() if v[2]>=0.9 and v[1]>=100 and v[0]>=66 and all(allc[i].startswith("math.") for i in t)]
rng=np.random.default_rng(27); rng.shuffle(ok); ok=ok[:40]
bridges={}
for x in SETS:
    s=SETS[x]
    for t in ok:
        if all(c in s for c in t): bridges.setdefault(t,[]).append(x)
need={W[int(ids[x])] for t in ok for x in bridges.get(t,[])}
auth={}
for f in sorted(hfs.ls("datasets/librarian-bots/arxiv-metadata-snapshot/data",detail=False)):
    if f.endswith(".parquet"):
        with hfs.open(f,"rb",block_size=8*2**20) as h: tb=pq.read_table(h,columns=["id","authors_parsed"])
        for i,ap in zip(tb["id"].to_pylist(),tb["authors_parsed"].to_pylist()):
            if i.lower() in need: auth[i.lower()]=[(p[0].lower()+"|"+(p[1][:1].lower() if len(p)>1 and p[1] else "")) for p in ap if p and p[0]]
def top5(xs):
    c=collections.Counter()
    for x in xs:
        for k in set(auth.get(W[int(ids[x])],[])): c[k]+=1
    return sum(v for _,v in c.most_common(5))/max(len(xs),1)
med=[]
for t in ok:
    b=bridges.get(t,[])
    if len(b)>=66: med.append(float(np.median([top5([b[j] for j in rng.choice(len(b),66,replace=False)]) for _ in range(200)])))
med=np.array(med); obs=0.318
emit({"task":"t14_author_conc_control","n_triples":len(med),"top5_share_median_of_medians":round(float(np.median(med)),3) if len(med) else None,
 "p95_across_triples":round(float(np.quantile(med,.95)),3) if len(med) else None,"share_above_obs":round(float((med>=obs).mean()),3) if len(med) else None,"bridge_obs":obs})
