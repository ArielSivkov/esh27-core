# who are the bridge papers (citing works whose references cover all three categories of a target triangle)
Plist=list(SETS.keys()); res={}; priv={}
for k,t in T3.items():
    br=[x for x in Plist if all(c in SETS[x] for c in t)]
    own=collections.Counter(); yrs=collections.Counter(); nrefs=collections.Counter(EA.tolist()) if k=="A" else None
    for x in br:
        c=catlist[x]; own[allc[int(c[0])]]+=1; yrs[int(years[x])]+=1
    cross=sum(len(catlist[x])>1 for x in br)
    res[k]={"n":len(br),"own_primary_top10":own.most_common(10),"own_primary_in_triangle_share":round(sum(allc[int(catlist[x][0])] in {allc[i] for i in t} for x in br)/max(len(br),1),3),
            "cross_listed_share":round(cross/max(len(br),1),3),"year_hist":dict(sorted(yrs.items()))}
    priv[k]=[[W[int(ids[x])],[allc[int(i)] for i in catlist[x]]] for x in br]
emit({"task":"t06_bridge_papers","checks":res},priv)
