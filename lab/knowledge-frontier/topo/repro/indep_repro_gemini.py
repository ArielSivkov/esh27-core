import sys
import subprocess
import json
from collections import Counter
from itertools import combinations

def install_packages():
    packages = ["numpy", "pyarrow", "huggingface_hub"]
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q"] + packages)

install_packages()

import numpy as np
import pyarrow.parquet as pq
from huggingface_hub import list_repo_files, hf_hub_download

def main():
    repo_id = "librarian-bots/arxiv-metadata-snapshot"
    files = list_repo_files(repo_id=repo_id, repo_type="dataset")
    parquet_files = sorted([f for f in files if f.startswith("data/") and f.endswith(".parquet")])

    label_to_id = {}
    c_counts = Counter()
    pair_counts = Counter()
    papers_3_to_40 = []
    papers_gt_40 = []
    N = 0

    for pf in parquet_files:
        local_path = hf_hub_download(repo_id=repo_id, filename=pf, repo_type="dataset")
        table = pq.read_table(local_path, columns=["categories"])
        col = table.column("categories")
        for chunk in col.chunks:
            for val in chunk.to_pylist():
                if not val:
                    continue
                s = val.strip()
                if not s:
                    continue
                labels = set(s.split())
                if not labels:
                    continue
                
                N += 1
                ids = []
                for lbl in labels:
                    lid = label_to_id.get(lbl)
                    if lid is None:
                        lid = len(label_to_id)
                        label_to_id[lbl] = lid
                    ids.append(lid)
                
                k = len(ids)
                if k == 1:
                    c_counts[ids[0]] += 1
                elif k == 2:
                    u, v = (ids[0], ids[1]) if ids[0] < ids[1] else (ids[1], ids[0])
                    c_counts[u] += 1
                    c_counts[v] += 1
                    pair_counts[(u, v)] += 1
                else:
                    ids.sort()
                    for u in ids:
                        c_counts[u] += 1
                    if k <= 40:
                        papers_3_to_40.append(tuple(ids))
                    else:
                        papers_gt_40.append(tuple(ids))

    # Accumulate pair counts from papers with >= 3 labels
    for ids in papers_3_to_40:
        for pair in combinations(ids, 2):
            pair_counts[pair] += 1
    for ids in papers_gt_40:
        for pair in combinations(ids, 2):
            pair_counts[pair] += 1

    # Identify strong pairs (n >= 300)
    strong_pairs = {pair: count for pair, count in pair_counts.items() if count >= 300}
    
    adj = {}
    strong_nodes = set()
    for (u, v) in strong_pairs:
        strong_nodes.add(u)
        strong_nodes.add(v)
        if u not in adj:
            adj[u] = set()
        adj[u].add(v)

    # Enumerate all triangles formed by strong pairs
    triangles = []
    for u in sorted(adj.keys()):
        nu = adj[u]
        for v in sorted(nu):
            nv = adj.get(v)
            if nv:
                common = nu.intersection(nv)
                for w in sorted(common):
                    triangles.append((u, v, w))

    num_triangles = len(triangles)
    tri_set = set(triangles)
    tri_counts = Counter()

    # Efficiently count t[x,y,z] on papers with 3 <= len <= 40, filtering to strong nodes
    if num_triangles > 0:
        for ids in papers_3_to_40:
            filtered = [u for u in ids if u in strong_nodes]
            if len(filtered) >= 3:
                for tri in combinations(filtered, 3):
                    if tri in tri_set:
                        tri_counts[tri] += 1

    if num_triangles > 0:
        xs = np.array([t[0] for t in triangles], dtype=np.int64)
        ys = np.array([t[1] for t in triangles], dtype=np.int64)
        zs = np.array([t[2] for t in triangles], dtype=np.int64)

        cx = np.array([c_counts[x] for x in xs], dtype=np.float64)
        cy = np.array([c_counts[y] for y in ys], dtype=np.float64)
        cz = np.array([c_counts[z] for z in zs], dtype=np.float64)

        nxy = np.array([strong_pairs[(x, y)] for x, y in zip(xs, ys)], dtype=np.float64)
        nxz = np.array([strong_pairs[(x, z)] for x, z in zip(xs, zs)], dtype=np.float64)
        nyz = np.array([strong_pairs[(y, z)] for y, z in zip(ys, zs)], dtype=np.float64)

        t_arr = np.array([tri_counts[t] for t in triangles], dtype=np.float64)

        # Target 2-way margins for (X, Y), (X, Z), (Y, Z)
        # Order of cells: 00, 01, 10, 11
        M_xy_11 = nxy
        M_xy_10 = cx - nxy
        M_xy_01 = cy - nxy
        M_xy_00 = N - cx - cy + nxy

        M_xz_11 = nxz
        M_xz_10 = cx - nxz
        M_xz_01 = cz - nxz
        M_xz_00 = N - cx - cz + nxz

        M_yz_11 = nyz
        M_yz_10 = cy - nyz
        M_yz_01 = cz - nyz
        M_yz_00 = N - cy - cz + nyz

        # Vectorized IPF on 2x2x2 table from uniform start
        m = np.full((num_triangles, 2, 2, 2), N / 8.0, dtype=np.float64)

        for _ in range(350):
            # Fit XY margin (sum over Z, axis=3)
            s_xy = m[:, :, :, 0] + m[:, :, :, 1]
            f_xy = np.zeros_like(s_xy)
            f_xy[:, 0, 0] = np.where(s_xy[:, 0, 0] > 0, M_xy_00 / s_xy[:, 0, 0], 0.0)
            f_xy[:, 0, 1] = np.where(s_xy[:, 0, 1] > 0, M_xy_01 / s_xy[:, 0, 1], 0.0)
            f_xy[:, 1, 0] = np.where(s_xy[:, 1, 0] > 0, M_xy_10 / s_xy[:, 1, 0], 0.0)
            f_xy[:, 1, 1] = np.where(s_xy[:, 1, 1] > 0, M_xy_11 / s_xy[:, 1, 1], 0.0)
            m *= f_xy[:, :, :, None]

            # Fit XZ margin (sum over Y, axis=2)
            s_xz = m[:, :, 0, :] + m[:, :, 1, :]
            f_xz = np.zeros_like(s_xz)
            f_xz[:, 0, 0] = np.where(s_xz[:, 0, 0] > 0, M_xz_00 / s_xz[:, 0, 0], 0.0)
            f_xz[:, 0, 1] = np.where(s_xz[:, 0, 1] > 0, M_xz_01 / s_xz[:, 0, 1], 0.0)
            f_xz[:, 1, 0] = np.where(s_xz[:, 1, 0] > 0, M_xz_10 / s_xz[:, 1, 0], 0.0)
            f_xz[:, 1, 1] = np.where(s_xz[:, 1, 1] > 0, M_xz_11 / s_xz[:, 1, 1], 0.0)
            m *= f_xz[:, :, None, :]

            # Fit YZ margin (sum over X, axis=1)
            s_yz = m[:, 0, :, :] + m[:, 1, :, :]
            f_yz = np.zeros_like(s_yz)
            f_yz[:, 0, 0] = np.where(s_yz[:, 0, 0] > 0, M_yz_00 / s_yz[:, 0, 0], 0.0)
            f_yz[:, 0, 1] = np.where(s_yz[:, 0, 1] > 0, M_yz_01 / s_yz[:, 0, 1], 0.0)
            f_yz[:, 1, 0] = np.where(s_yz[:, 1, 0] > 0, M_yz_10 / s_yz[:, 1, 0], 0.0)
            f_yz[:, 1, 1] = np.where(s_yz[:, 1, 1] > 0, M_yz_11 / s_yz[:, 1, 1], 0.0)
            m *= f_yz[:, None, :, :]

        E_arr = m[:, 1, 1, 1]
        kept_mask = E_arr >= 20.0
        kept_E = E_arr[kept_mask]
        kept_t = t_arr[kept_mask]
        
        num_kept = int(np.sum(kept_mask))
        if num_kept > 0:
            ratios = (kept_t + 0.5) / (kept_E + 0.5)
            share_lt_05 = float(np.mean(ratios < 0.5))
            median_ratio = float(np.median(ratios))
        else:
            share_lt_05 = 0.0
            median_ratio = 0.0
    else:
        num_kept = 0
        share_lt_05 = 0.0
        median_ratio = 0.0
        E_arr = np.array([])
        t_arr = np.array([])

    # Lookup specific triple: (math.CO, math.NT, math.RT)
    target_labels = ["math.CO", "math.NT", "math.RT"]
    target_info = None
    if all(lbl in label_to_id for lbl in target_labels):
        t_ids = tuple(sorted(label_to_id[lbl] for lbl in target_labels))
        tri_to_idx = {tri: idx for idx, tri in enumerate(triangles)}
        if t_ids in tri_to_idx:
            idx = tri_to_idx[t_ids]
            t_val = int(t_arr[idx])
            E_val = float(E_arr[idx])
            r_val = float((t_val + 0.5) / (E_val + 0.5))
            target_info = {"t": t_val, "E": E_val, "ratio": r_val}
        else:
            # Fallback direct computation if not among strong triangles
            x, y, z = t_ids
            t_val = 0
            for ids in papers_3_to_40:
                if x in ids and y in ids and z in ids:
                    t_val += 1
            cx_s, cy_s, cz_s = float(c_counts[x]), float(c_counts[y]), float(c_counts[z])
            nxy_s = float(pair_counts.get((x, y), 0))
            nxz_s = float(pair_counts.get((x, z), 0))
            nyz_s = float(pair_counts.get((y, z), 0))
            
            m_s = np.full((2, 2, 2), N / 8.0, dtype=np.float64)
            M_xy_s = np.array([[N - cx_s - cy_s + nxy_s, cy_s - nxy_s], [cx_s - nxy_s, nxy_s]])
            M_xz_s = np.array([[N - cx_s - cz_s + nxz_s, cz_s - nxz_s], [cx_s - nxz_s, nxz_s]])
            M_yz_s = np.array([[N - cy_s - cz_s + nyz_s, cz_s - nyz_s], [cy_s - nyz_s, nyz_s]])
            for _ in range(350):
                s_xy = m_s.sum(axis=2)
                m_s *= np.where(s_xy > 0, M_xy_s / s_xy, 0.0)[:, :, None]
                s_xz = m_s.sum(axis=1)
                m_s *= np.where(s_xz > 0, M_xz_s / s_xz, 0.0)[:, None, :]
                s_yz = m_s.sum(axis=0)
                m_s *= np.where(s_yz > 0, M_yz_s / s_yz, 0.0)[None, :, :]
            E_val = float(m_s[1, 1, 1])
            r_val = float((t_val + 0.5) / (E_val + 0.5))
            target_info = {"t": t_val, "E": E_val, "ratio": r_val}

    result = {
        "number_of_papers": N,
        "number_of_kept_triangles": num_kept,
        "share_of_kept_triangles_with_ratio_lt_0.5": share_lt_05,
        "median_ratio": median_ratio,
        "math.CO_math.NT_math.RT": target_info
    }

    print("RESULT_JSON: " + json.dumps(result))

if __name__ == "__main__":
    main()
