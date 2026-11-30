rows,N,cnt,pair=analyse(P0)
mo={t:v for t,v in rows.items() if all(allc[i].startswith("math.") for i in t)}
r=np.array(sorted(v[2] for v in mo.values())); a=T3["A"]
d={"task":"t02_math_only_control","math_only_triangles":len(mo),"all_triangles":len(rows),
 "quantiles":{str(q):round(float(np.quantile(r,q)),3) for q in (.01,.05,.25,.5,.75,.95)} if len(r) else {},
 "share_ratio_lt_0.5":round(float((r<0.5).mean()),4) if len(r) else None,
 "H_A_within_math_only":({"ratio":round(rows[a][2],4),"rank_from_hollow":int(sum(x<rows[a][2] for x in r))+1,"of":len(r),"pct_low":round(float((r<rows[a][2]).mean()),4)} if a in rows else "n/a"),
 "non_math_share_ratio_lt_0.5":round(float(np.mean([v[2]<0.5 for t,v in rows.items() if t not in mo])),4)}
emit(d)
