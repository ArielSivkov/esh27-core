# RESULTS_sefaria_v0: triangles in Sefaria's link graph (2026-12-02)

Pre-registration: `PREREG_sefaria_v0.md` (pushed before any triangle was computed). Code: `fetch_dates.py`, `sefaria_tri.py`, `posthoc.py`. Aggregate outputs: `results/sefaria_summary.json`, `results/sefaria_posthoc.json`, `results/run.log`. The full triangle lists (including all hollow ones) are NOT in the repo.

## 1. Facts (all numbers come from the scripts above)

**Data.** 5,191,950 links (Sefaria bulk export, 18 files). Book names resolve to the official index for all but 1 name. Split by the type label Sefaria gives: A-COM (commentary/super-commentary/targum) 2,332,807; A-CIT (quotation, quotation_auto, quotation_auto_tanakh, allusion) 53,110; everything else 2,806,033, of which 2,171,428 have a blank type and were excluded by design. 97.4% of A-COM links have a side whose book is officially flagged `dependence` = Commentary/Targum, so the type label and the official flag agree. Dates exist for 5,080 of 6,171 analysed books.

**Universe.** Only passages that link to 3 to 40 different categories (or books) can sit in a triangle. That universe is small:

| graph / level | passages in universe | triangles with 3 strong pairs (all eligible) | median ratio (obs/exp) | 5%-95% range |
|---|---|---|---|---|
| A-COM / L1 | 2,725 | 10 | 1.000 | 0.98-1.00 |
| A-COM / L2 | 33,931 | 138 | 1.001 | 0.90-1.22 |
| A-COM / book | 167,678 | 65,889 | 0.827 | 0.45-1.00 |
| A-CIT / L1 | 1,463 | 5 | 0.959 | 0.85-0.98 |
| A-CIT / L2 | 2,818 | 21 | 0.803 | 0.69-0.89 |
| A-CIT / book | 4,959 | 90 | 0.746 | 0.62-0.89 |

**Pre-registered hypotheses** (evaluated mechanically in `sefaria_tri.py`):
- H1 (A-COM L2 median ratio > 1.25): **not supported**. Median 1.001 over 138 triangles.
- H2 (Second Temple with Halakhah/Responsa hollow in A-CIT L1): **not testable**. No eligible triangle contains Second Temple with those categories.
- H3 (Kabbalah+Chasidut+Tanakh rich in A-CIT L1): **not testable**. The triangle is not among the 5 eligible ones.
- H4 (at least 20% of A-CIT L1 triangles outside [0.5, 2]): **not supported**. 0 of 5.

**Extremes.** No triangle at any level has a ratio above 2.0. The highest ratio anywhere is 1.575 (A-COM, book level). Raw hollow (ratio < 0.5): 0 in A-CIT at any level; 5 of 138 in A-COM L2; 6,190 of 65,889 in A-COM book level.

**Robustness verdicts (pre-registered rule).** A-COM / L2: 5 structure-explained hollow, 0 robust. A-COM / book: 6,174 structure-explained hollow, **16 robustly hollow**, 0 rich. A-CIT: all neutral.

**Red-team numbers.**
- Stratifying the null by the anchor passage's L2 category pulls the median ratio to 1.0 at L1/L2 and 0.99 at book level. 97.8% of A-COM L2 triangles land within [0.99, 1.01] under this null, including triangles with raw ratio 0.001.
- Stratifying by period: median ratio 0.87 for A-COM books (L1/L2 about 1.0).
- Book size: Spearman(log ratio, log expected) is +0.32 at A-COM book level (small expected counts are the most hollow); exp-quartile medians are 0.68, 0.81, 0.84, 0.92.
- Segment vs section granularity: Spearman 0.59 (A-COM L2, 93 triangles), 0.71 (A-CIT L2), 0.80 (A-CIT L1, 5), -0.04 (A-COM L1, 7).
- A-CIT after dropping anchors from official commentary books: ratios change by at most about 0.002 in the L1 triangles shown.
- Post-hoc (not pre-registered), official `base_text_titles`: 58.9% of A-COM book triangles have a base text common to all three books. Raw-hollow rate: 7.5% when a base text is common, 11.9% when none is. Among the 16 robust hollow triangles, 37.5% share a base text.

**Examples** (3 of the many; all A-COM):
- L2: Midrash/Aggadah + Midrash/Halakhah + Tanakh/Torah: obs 0, expected 336, ratio 0.001; the L2-stratified ratio is 1.0 (verdict: structure-explained).
- L2: Midrash/Aggadah + Midrash/Halakhah + Tanakh/Rishonim on Tanakh: obs 472, expected 265, ratio 1.78, bootstrap CI 1.0-4.2; stratified ratio 1.0 (neutral).
- Book: Alshekh on Torah + Em LaMikra + Targum Jerusalem: obs 17, expected 73, ratio 0.24, CI 0.17-0.37, stratified 0.66, period-stratified 0.35, no common official base text (robustly hollow, borderline on the stratified test).

## 2. Interpretation

- **There is no strong "meeting" signal at the corpus level.** With Sefaria's official categories, triangles of top-level or second-level categories behave almost exactly as the pairwise null predicts (A-COM), or slightly below it (A-CIT, median 0.80-0.96). No triangle is "much more than expected".
- **The few hollow cases are explained by where passages anchor.** Under the stratified null the raw hollowness of A-COM L2 triangles disappears. Plain reading: commentary layers that never share base passages cannot form a triple, so a pairwise null overpredicts them. This is the commentary-structure confound, and it accounts for the L2 hollows.
- **Book level, commentary:** the pairwise null overpredicts triples (median 0.83, never rich). This is the opposite direction from the OpenAlex finding in `topo` (median 1.73), so it is not a general property of the method. Hollow triples are concentrated among small expected counts, and 16 of 65,889 survive all red-team tests, all of them groups of selective Torah commentaries. These are weak hollows (ratios 0.16-0.42, stratified ratios 0.61-0.70, just under the 0.7 cut) and read as "different commentators cover different verses", not as a statement about the corpora.
- **Citation graph:** Sefaria has only 53k citation links, so the hub universe is a few thousand passages. The hypotheses about Second Temple and Kabbalah could not be tested.

## 3. Limits

- **Power.** The 3-to-40-category hub requirement (fixed in the pre-registration) leaves 1,463 passages for A-CIT at L1. Most of the question is untestable on this data, not refuted.
- **The stratified null is nearly saturated.** Fitting pair margins inside each anchor stratum reproduces almost every triple, including cases of obs 0 vs expected 336. It cannot tell "explained by structure" from "everything is structure". Treat the "structure-explained" label as "not distinguishable from anchor structure", not as proof of an explanation. I did not run a planted-signal check to measure its power.
- **Blank-type links (2.17M, 42% of all) were excluded.** Their semantics are undefined in Sefaria. Excluding them may hide most of the real cross-corpus connectivity (the other 2.8M links include `reference`, `mesorat hashas`, `ein mishpat`).
- **Undirected links.** Who cites whom is not separated. Own-category neighbours are allowed, so same-category links count.
- **Passage granularity.** Ranges are credited to their start segment. Section-level agrees only moderately (Spearman 0.59-0.80, and -0.04 on 7 triangles).
- **Period** uses compDate midpoints for books where it exists (82%); the rest are an "unknown" stratum.
- **Not done:** a second independent null (degree-preserving permutation), the A-OTH graph, the Hebrew/English duplicates, Sefaria's automatic vs editor-made links, and a cluster bootstrap on the sensitivity runs. The base-text check is post-hoc.
- Triangle lists stay private (local scratchpad only); the run is deterministic and can be regenerated with the scripts.
