# bridge papers of A, B, C: ids, titles, categories, years -> printed to the private kernel log only (PRIV_JSON), NOT in SUMMARY_JSON
res={}; need={}
for k,t in T3.items():
    br=[x for x in SETS if all(c in SETS[x] for c in t)]
    res[k]=[(W[int(ids[x])],[allc[int(i)] for i in catlist[x]],int(years[x])) for x in br]
    for a,_,_ in res[k]: need[a]=None
titles={}
for f in sorted(hfs.ls("datasets/librarian-bots/arxiv-metadata-snapshot/data",detail=False)):
    if f.endswith(".parquet"):
        with hfs.open(f,"rb",block_size=8*2**20) as h: t=pq.read_table(h,columns=["id","title"])
        for a,ti in zip(t["id"].to_pylist(),t["title"].to_pylist()):
            if a.lower() in need: titles[a.lower()]=" ".join(ti.split())
out={k:[[a,titles.get(a,""),c,y] for a,c,y in v] for k,v in res.items()}
print("PRIV_JSON: "+json.dumps(out))
emit({"task":"t11_bridge_titles","n":{k:len(v) for k,v in out.items()},"titles_found":sum(1 for v in out.values() for r in v if r[1])})
