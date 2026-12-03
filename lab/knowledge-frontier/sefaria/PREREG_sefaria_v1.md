# PREREG_sefaria_v1: classify the untyped Sefaria links, then re-test the 16 hollow book triangles (2026-12-03, written BEFORE any v1 triangle was computed)

Status at writing: v0 is done (see `RESULTS_sefaria_v0.md`). For v1 I looked only at descriptive marginals of the untyped (blank `Conection Type`) links: counts per class under the rule below, and top category pairs per class. Seen before writing: class counts U-BASE 135,521; U-SELF 41,950; U-SIB 30,789; U-DEPX 1,103,211; U-PRIM 859,937; unresolved 20. No co-occurrence triple on the extended graphs has been computed.

## 1. Classification of the 2,171,428 untyped links (rule fixed now, only Sefaria's own fields, no invented mapping)
Books are resolved as in v0. For a link between books x and y, take the first rule that fires:
1. a name does not resolve -> **U-DROP**
2. x == y -> **U-SELF** (link inside one book)
3. y is in `base_text_titles` of x, or x is in `base_text_titles` of y -> **U-BASE** (structural commentary: Sefaria's own index says one is built on the other)
4. x or y has `dependence` in {Commentary, Targum} (case-insensitive): if `base_text_titles` of x and y intersect -> **U-SIB** (two commentaries on the same base text); otherwise **U-DEPX** (a commentary linked to something that is not its base text)
5. otherwise **U-PRIM** (two books with no dependence flag, i.e. primary text to primary text)
Reported: counts per class and per L1 pair. Descriptive only, no hypothesis.

## 2. Does the v0 "16 robustly hollow" set hold?
The 16 are the A-COM book-level triangles with verdict `robust-hollow` in the v0 private list (the same code and thresholds: `sefaria_tri.py` rules, THR_PAIR=100, THR_EXP=20, hub size 3..40, cluster bootstrap B=200, seed 27).
Tests on these 16 (names stay in the private list; the repo gets counts only):
- **T1**: graph = A-COM + U-BASE links. Full run over all eligible triangles (to count robust-hollow overall) and the 16 individually.
- **T3**: graph = A-COM + all untyped links except U-DROP. Run only on the 16 (eligibility recomputed).
- **R6 (universe check)**: A-COM graph, universe restricted to passages that sit in a `Tanakh/Torah` book (Genesis..Deuteronomy verses). Run on the 16. This removes the possibility that hollowness comes from mixing Torah and non-Torah anchors.
- **R7 (coverage check, descriptive)**: for each of the 16, per book: number of distinct Torah verses it comments on; per pair: verses in common; triple: verses in common. Compared with the number expected if the three books covered verses independently (N_verses * p_a * p_b * p_c). Pure counting.
Outcome per triangle in T1/T3: **holds** = verdict rule gives robust-hollow (ratio < 0.5, bootstrap upper < 0.8, stratified L2 < 0.7, stratified period < 0.7). **weakens** = still ratio < 0.8 but fails the rule. **vanishes** = ratio >= 0.8. **not testable** = pair < 100 or expected < 20.

## 3. Hypotheses (fixed now)
- **H5**: under T1, at least 12 of the 16 triangles have ratio < 0.5 (raw hold). Reason: U-BASE adds only 135k structural links to 2.33M, so it should not change the picture much.
- **H6**: under R6 (Torah-only universe), at least 12 of the 16 have ratio < 0.5. If hollowness were an artefact of mixing anchors, it would vanish here.
- **H7**: in R7, for at least 12 of the 16 the observed three-way verse overlap is below 50% of the independent-coverage expectation.
A hypothesis is "supported" at the stated threshold, "not supported" otherwise, "not testable" if fewer than 12 triangles are testable.

## 4. Exploratory (no hypothesis)
- Graph **U-PRIM** (primary text to primary text, 860k links) at L1 and L2, same machinery and thresholds, aggregates only (quantiles of ratio, counts of raw hollow/rich, verdicts). If any triangle there is robustly hollow or rich it is reported as a count plus up to 3 examples.

## 5. Publication rules
Triangle names (all of the 16, any hollow list) stay in the local scratchpad. The repo gets `PREREG_sefaria_v1.md`, code, aggregate JSON and `RESULTS_sefaria_v1.md` with aggregates only. Three explained examples go to HQ in a message, not to the repo. No Workflow, no subagents, no spending. Every number comes from code that ran.
