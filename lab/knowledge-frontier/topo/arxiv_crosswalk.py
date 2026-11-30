# Data-driven crosswalk arXiv category -> OpenAlex subfield, via works with DOI 10.48550/arXiv.<id> and strong primary subfield (>=0.9).
import os, sys, json, random, collections, numpy as np, pyarrow.parquet as pq, pyarrow.compute as pc, time
from huggingface_hub import HfApi, hf_hub_download, HfFileSystem
K=int(sys.argv[1]); R="Mearman/OpenAlex"; t0=time.time()
fs=sorted(f for f in HfApi().list_repo_files(R,repo_type="dataset") if f.startswith("data/works/external_ids/"))
random.seed(27); pick=random.sample(fs,K); rows=[]
for f in pick:
    p=hf_hub_download(R,f,repo_type="dataset",local_dir="oa_ext"); t=pq.read_table(p,columns=["work_id","source","value"]); os.remove(p)
    m=pc.and_(pc.equal(t["source"],"doi"),pc.match_substring(pc.utf8_lower(t["value"]),"10.48550/arxiv."))
    t=t.filter(m); rows+=list(zip(t["work_id"].to_pylist(),[v.lower().split("arxiv.")[-1] for v in t["value"].to_pylist()]))
print("arxiv-doi works",len(rows),round(time.time()-t0),"s",flush=True)
mp=np.load("primary_map.npz"); W=mp["work_id"]; Sf=mp["subfield"]
ids=np.array([r[0] for r in rows],np.int64); i=np.searchsorted(W,ids); i[i>=len(W)]=0; ok=W[i]==ids
# arXiv categories for these ids, from the snapshot (2 columns only)
need={r[1] for r,o in zip(rows,ok) if o}; cats={}
hfs=HfFileSystem()
for f in sorted(hfs.ls("datasets/librarian-bots/arxiv-metadata-snapshot/data",detail=False)):
    if not f.endswith(".parquet"): continue
    with hfs.open(f,"rb",block_size=8*2**20) as h: t=pq.read_table(h,columns=["id","categories"])
    for a,c in zip(t["id"].to_pylist(),t["categories"].to_pylist()):
        if a.lower() in need: cats[a.lower()]=c.split()
names={d["subfield_id"]:d["display_name"] for d in json.load(open("oa_subfields.json"))}
cw=collections.defaultdict(collections.Counter); n=0
for (w,a),o,ii in zip(rows,ok,i):
    if o and a in cats:
        n+=1
        for c in cats[a]: cw[c][names[int(Sf[ii])]]+=1
focus=["quant-ph","physics.bio-ph","cond-mat.stat-mech","q-bio.NC","math.CO","math.NT","math.RT"]
out={"files":K,"arxiv_doi_works":len(rows),"with_strong_subfield":int(ok.sum()),"matched_to_arxiv_cats":n,
     "top3":{c:[(s,k,round(k/sum(cw[c].values()),3)) for s,k in cw[c].most_common(3)] for c in focus if c in cw},
     "n_per_focus":{c:sum(cw[c].values()) for c in focus},"seconds":round(time.time()-t0)}
print(json.dumps(out,indent=1,ensure_ascii=False)); json.dump(out,open(f"crosswalk_{K}.json","w"),indent=1,ensure_ascii=False)
json.dump({c:dict(v) for c,v in cw.items()},open(f"crosswalk_full_{K}.json","w"))
