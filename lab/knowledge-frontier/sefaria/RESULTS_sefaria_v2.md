# RESULTS_sefaria_v2: do the 28 rich primary-text triangles survive coverage controls, and who builds the bridge? (2026-12-03)

Pre-registration: `PREREG_sefaria_v2.md` (pushed before the run). Code: `sefaria_v2.py`, `posthoc_v2.py` (post-hoc, labelled). Outputs: `results/sefaria_v2_summary.json`, `results/sefaria_v2_posthoc.json`, `results/run_v2.log`. The list of the 28 triangles, all book names of the bridges and the discovery-path examples are NOT in the repo; they went to HQ in messages.

## 1. Facts
Graph: U-PRIM (864,109 untyped primary-to-primary links), L2 categories, hub universe 93,327 passages (3 to 40 categories).

| check | result |
|---|---|
| C0 reproduction | 28 of 28 eligible and robust-rich (ratio median 3.48, 5%-95%: 2.17-5.98) |
| C1 dominant anchor class (universe restricted to hub passages anchored in the L1 class that contributes most) | 26 of 28 testable; 24 of 26 keep ratio > 1.5 (median 1.70, 5%-95%: 1.50-2.10). Dominant class: Talmud for 22 of 28 (Reference 4, Tanakh 2) |
| C2 leave-one-book-out (top 3 anchor books per triangle) | 19 of 28 testable; all 19 stay above 1.5 (minimum ratio median 3.54, 5%: 2.07). The other 9 fall below the eligibility thresholds when a top anchor book is removed |
| C3 independent coverage, hub universe | observed / independence median 0.48; only 2 of 28 above 2 |
| After all controls (robust-rich in C0, survives C1 or not testable, survives C2) | 17 of 28 |


**Hypotheses**
- H8 (at least 20 of 28 survive leave-one-book-out): **not supported** by the rule (19 survive). All 19 testable do survive; 9 are not testable.
- H9 (at least 20 of 28 survive the dominant-anchor-class control): **supported** (24 of 26 testable).
- H10 (at least 20 of 28 above 2 times independent coverage in the hub universe): **not supported** (2 of 28).

**Post-hoc (not pre-registered) check of C3 over all linked passages** (414,879 passages, no 3..40 cap): observed / independence median 1.93, 12 of 28 above 2, 24 of 28 above 1.

**Bridge analysis, strongest 5 (aggregates)**
- Each has 116 to 252 bridge passages (passages linked to all three categories), spread over 42 to 78 anchor books. The top book holds a median 8.7% of them and the top 3 books a median 21.9%. No single book builds a bridge.
- Anchor period (by link-weighted `compDate` midpoint): 73% of bridge-passage links come from books dated 200-600 CE, 19% before 200 CE, 6% 1000-1500 CE, under 2% elsewhere. Median anchor midpoint 400-500 CE for all 5.
- The books that receive the links from those passages, pooled over the 3 categories of the 5 triangles: before 200 CE 28%, 1500-1800 CE 21%, after 1800 CE 22%, 1000-1500 CE 4%, no date in the index 25%. Median midpoint of the linked books: 1270 to 1621 CE.
- Inside each triangle the three categories play different roles: one is Tanakh (dated before 200 CE for all its books), the others are later authors (1500 CE and after, or undated).

## 2. Interpretation
- The rich triangles are not an artefact of one book or of one anchor class: they reproduce under every control that was testable (all 19 for C2, 24 of 26 for C1). The honest count is 17 of 28 that pass everything, with 9 whose leave-one-book-out check cannot be run, not 9 that fail.
- Who meets whom: bridge passages are mostly classical passages (late-antique, 200-600 CE, plus some biblical) that several later corpora link to together with Tanakh verses. This is the "popular passage" structure: later authors from different corpora converge on the same classical passages. It fits the direction of the null's bias (the pairwise null underestimates triples when passages differ in how much they are linked), which also showed up in v1's primary-graph median ratio above 1.
- Against independent coverage the richness is weaker: in the hub universe the check is uninformative (hub selection makes categories look negatively related, so observed is below independence); over all linked passages half of the 28 exceed 2. So "rich" means "more than the pairwise null predicts", and roughly half are also well above chance coverage.

## 3. Limits
- Links are undirected: the bridge passage is the shared meeting point, not necessarily the one that cites. "Bridge texts" here means the books of the passages that connect, not an author's intent.
- Period comes from `compDate` midpoints; 25% of the linked books (many responsa and modern works) have no date in the index, so the later-period shares are lower bounds.
- C2 is testable for only 19 of 28, and C1 for 26; the thresholds (pair >= 100, expected >= 20) from v0 decide that.
- The stratified null remains nearly saturated; the robust-rich label rests mostly on the bootstrap and the new controls.
- The 28 came from an exploratory run (v1), so v2 is a confirmation on the same data, not on new data. I saw the names of 4 of the 28 before the pre-registration.
- C3 in the hub universe is badly specified for this purpose (see interpretation); the post-hoc variant is the more meaningful one but was not pre-registered.
