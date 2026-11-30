# full ranking of all arXiv-level triangles with exp>=20 plus exact Poisson upper bounds
from scipy.stats import chi2
rows,N,cnt,pair=analyse(P0); tl=sorted(rows,key=lambda t:rows[t][2])
def up(o,e): return float(chi2.ppf(.975,2*(o+1))/2/(e+.5))
conf=[t for t in tl if up(rows[t][0],rows[t][1])<1.0]
a=T3["A"]
d={"task":"t07_full_ranking","n_triangles":len(tl),"n_ratio_lt_0.5":sum(rows[t][2]<.5 for t in tl),"n_upper95_lt_1":len(conf),
 "checks":rep(rows),"hollow20_involving_math_only":sum(all(allc[i].startswith("math.") for i in t) for t in tl[:20]),
 "hollow20_ratio_range":[round(rows[tl[0]][2],4),round(rows[tl[19]][2],4)]}
if a in rows: d["rank_A"]=tl.index(a)+1
emit(d,{"hollow20":[[ [allc[i] for i in t],rows[t][0],round(rows[t][1],1),round(rows[t][2],4),round(up(rows[t][0],rows[t][1]),4)] for t in tl[:20]],"all":[[ [allc[i] for i in t],rows[t][0],round(rows[t][1],1),round(rows[t][2],4)] for t in tl]})
