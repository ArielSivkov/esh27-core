# Pre-registration: math-only control for H-A (2.12.2026, before looking at the data)

Question: is math.CO+math.NT+math.RT hollow only because mathematicians cite this way in general?
Data: arxiv_tri_all.json from the private Kaggle kernel arielsivkov/topo-arxiv-cite-tri (entry 16). No rerun.
Set: triangles whose 3 categories all start with "math." and with expected >= 20.
Statistic: percentile of the H-A ratio (0.175) within that set; also the median ratio of the set.
Rule, fixed now:
- SPECIFIC if H-A is in the bottom 5% of math-only triangles.
- PARTLY STYLE if it is between 5% and 25%.
- STYLE ONLY if it is above 25%.
- If the set has fewer than 20 triangles: undecided.
Report only aggregates (count, median, percentile). The triangle list stays out of the repo.
