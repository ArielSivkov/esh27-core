rows,N,cnt,pair=analyse(P0)
d={"task":"t01_HB_HC","n_triangles":len(rows),"checks":rep(rows)}
for k,t in T3.items():
    d.setdefault("pair_counts",{})[k]=[int(pair[e]) for e in itertools.combinations(t,2)]
    if t in rows: d.setdefault("verdict",{})[k]=bool(rows[t][2]<0.5 and pct_rank(rows,t)<=0.05)
emit(d)
# added 30.11 on Ariel's explicit approval (for the sibling mirror session): aggregate category counts only, no triangle lists
pc_={"N":N,"cnt":{allc[k]:int(v) for k,v in cnt.items()},"pair":[[allc[a],allc[b],int(v)] for (a,b),v in pair.items()]}
json.dump(pc_,open(OUT+"/pair_counts.json","w")); print("PAIRS_JSON: "+json.dumps(pc_))
