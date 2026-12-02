# Results: math-only control for H-A (2.12.2026)

Preregistration: PREREG_math_control.md (commit a96d976, pushed before the data was opened).
Data: arxiv_tri_all.json from the private Kaggle kernel (entry 16), 2,416 triangles with expected >= 20. No rerun.

## Fact
- Math-only triangles: 283. Median ratio 0.71 (all fields: 0.956). 5th percentile 0.368, 25th percentile 0.573. 14.5% have a ratio below 0.5.
- H-A (math.CO+math.NT+math.RT): ratio 0.175 (66 vs 379.3). Rank 2 of 283, the bottom 0.7%.

## Verdict by the preregistered rule
SPECIFIC: H-A is in the bottom 5% of math-only triangles.

## Interpretation (kept separate)
- Mathematicians do cite in a more hollow way than other fields (median 0.71 vs 0.956), so part of the signal is style.
- Even against that baseline, H-A stays near the extreme. Style does not explain it.

## Limits
One snapshot (OpenAlex to 30.3.2026), arXiv-to-arXiv citations only, one null model (IPF). The triangle list stays private.
