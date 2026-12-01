import os,sys,json; os.environ["HF_HUB_DISABLE_XET"]="1"
from huggingface_hub import hf_hub_download, HfApi; import pyarrow.parquet as pq
S=sys.argv[1]; R="librarian-bots/arxiv-metadata-snapshot"; REV="c428226b689a0e17db2cd55265133b9eca15d97f"
d=json.load(open(S+'/colab/llm1/mirror_llm.partial.json')); want=dict(zip(d['sample_ids'],d['y']))
files=sorted(f for f in HfApi().list_repo_files(R,repo_type="dataset",revision=REV) if f.startswith("data/") and f.endswith(".parquet"))
out={}
for f in files:
    p=hf_hub_download(R,f,repo_type="dataset",revision=REV,cache_dir=S+'/arx')
    t=pq.read_table(p,columns=["id","abstract"])
    for a,b in zip(t["id"].to_pylist(),t["abstract"].to_pylist()):
        if a in want and b: out[a]=" ".join(b.split())
    os.remove(os.path.realpath(p)); print(f,len(out),flush=True)
json.dump(out,open(S+'/arx/abstracts.json','w'))
