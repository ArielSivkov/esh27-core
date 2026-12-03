# PREREG_sefaria_v2: do the "rich" primary-text triangles survive a coverage control, and who builds the bridge? (2026-12-03, written BEFORE any v2 number was computed)

Status at writing: v1 produced, as an exploratory result, 28 robustly rich L2-category triangles in the U-PRIM graph (primary text to primary text, untyped links, 864,109 links). I saw the aggregates of that run and the names of 4 of the 28 (the one lowest and the three highest ratios). I have not computed any control, bridge or period number for them.

## Objects (fixed)
- Graph: U-PRIM, defined in `PREREG_sefaria_v1.md` section 1. Level: L2 official category (`categories[:2]`). Passage, hub universe (3 to 40 categories), IPF null, ratio, eligibility (pair >= 100, expected >= 20), cluster bootstrap (B = 200, seed 27): all exactly as in v1.
- The 28 = the L2 triangles with verdict `robust-rich` in the v1 private list (`sefaria_v1_PRIVATE.json`, key `UPRIM_L2`), by the v1 verdict rule.

## Controls for coverage (fixed)
For each of the 28, with weights on hub units so the null is refitted every time:
- **C0 (reproduction)**: the base run restricted to the 28; verdict `robust-rich` must reproduce.
- **C1 (dominant anchor class)**: find the L1 category of the anchor (hub) passage that contributes the most observed bridge passages to that triangle; restrict the universe to hub passages anchored in that L1 category, refit the null, recompute the ratio. Same idea as v1 R6 (Torah-only), with the class chosen by the data per triangle, by this fixed rule. Eligibility thresholds as in v1; if not eligible: not testable.
- **C2 (leave-one-book-out)**: for each of the 3 anchor books that contribute most bridge passages to that triangle, drop that book from the universe, refit, recompute; keep the minimum ratio.
- **C3 (independent coverage)**: observed count divided by N * (nA/N) * (nB/N) * (nC/N), where nA, nB, nC are the numbers of hub passages linked to each category (descriptive sanity check, like v1 R7).
- **C4**: the v1 verdict rule (bootstrap lower bound > 1.25; stratified L2 and period ratios > 1.4) is recomputed and reported as in v1 (with the same near-saturation caveat).

## Hypotheses (fixed)
Thresholds: a triangle "survives" a control if its ratio is above 1.5 under that control.
- **H8**: at least 20 of the 28 survive C2 (not driven by one anchor book).
- **H9**: at least 20 of the 28 survive C1 (the richness is not just one anchor class). If fewer than 20 are testable under C1, H9 is "not testable".
- **H10**: at least 20 of the 28 have observed > 2 times the independent-coverage expectation under C3.
- A triangle is called **robustly rich after controls** if it is robust-rich in C0, survives C1 (or is not testable) and survives C2.

## Bridge analysis for the strongest 5 (descriptive, fixed rule)
"Strongest 5" = the 5 triangles with the highest base ratio among the 28. For each:
- **Which texts make the bridge**: take the hub passages linked to all three categories (the bridge passages). Report (a) the anchor books of those passages: number of distinct books, share of the top 1 and top 3; (b) for each of the three categories, the books that receive the links from the bridge passages (top 3 and their share).
- **From which period**: bucket by `compDate` midpoint (<200 CE, 200-600, 600-1000, 1000-1500, 1500-1800, >1800, unknown), as in v0. Report the distribution weighted by bridge links for the anchor books and, separately, for the linked books of each category.
- Repo gets pooled aggregates only (shares by period, concentration numbers, medians). Book names, triangle names and the 28 list go to HQ by message, never to the repo.

## Publication rules
Triangle lists, book names of bridges, and the discovery-paths examples stay out of the repo. `RESULTS_sefaria_v2.md` carries aggregates. Every number comes from `sefaria_v2.py`. No Workflow, no subagents, no spending.
