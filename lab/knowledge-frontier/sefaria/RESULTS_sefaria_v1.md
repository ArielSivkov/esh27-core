# RESULTS_sefaria_v1: untyped links classified; do the 16 hollow book triangles hold? (2026-12-03)

Pre-registration: `PREREG_sefaria_v1.md` (pushed before the run). Code: `sefaria_v1.py` (reuses the v0 machinery). Outputs: `results/sefaria_v1_summary.json`, `results/run_v1.log`. Triangle names (the 16, any hollow list) are NOT in the repo. The three explained examples requested by HQ went to HQ in a message only.

## 1. Facts

**Classification of the 2,171,428 untyped links** (rule fixed in the pre-registration, using only `base_text_titles`, `dependence` and the official categories):

| class | links | meaning (Sefaria's own fields) |
|---|---|---|
| U-BASE | 135,521 | one book names the other in `base_text_titles`: structural commentary |
| U-SELF | 41,950 | both ends in the same book |
| U-SIB | 30,789 | two commentaries on the same base text |
| U-DEPX | 1,099,039 | a commentary/targum linked to something that is not its base text |
| U-PRIM | 864,109 | neither book has a commentary/targum flag: primary text to primary text |
| U-DROP | 20 | name not resolved |

Deviation to report: the counts I saw before writing the pre-registration (U-DEPX 1,103,211; U-PRIM 859,937) used a looser reading of `dependence` (any value). The fixed rule counts only Commentary/Targum, which gives the table above. The other classes were identical. Top L1 pairs: U-BASE is mostly Tanakh-Tanakh (54,968), Talmud-Talmud (37,259), Halakhah-Halakhah (26,294); U-PRIM is Reference-Tanakh (70,772), Tanakh-Midrash (68,087), Talmud-Responsa (49,960), Midrash-Tanakh (42,040), Tanakh-Kabbalah (34,727).

**Re-test of the 16** (all 16 re-run on the v0 graph first: 16 of 16 reproduce as robustly hollow, so the code path is the same):

| test | testable of 16 | result |
|---|---|---|
| T1: A-COM + U-BASE | 6 | all 6 have ratio < 0.5; 5 hold (robust-hollow), 1 weakens. 10 are not testable (pair < 100 or expected < 20 after the change). Median ratio of the testable 6: 0.33 |
| T3: A-COM + all untyped | 0 | all 16 not testable (hub passages jump from 167,678 to 488,333 and most exceed the 3..40 hub cap or lose the pair/expected thresholds) |
| R6: only Torah-verse passages | 14 | 0 have ratio < 0.5; ratios 0.61-0.70 (median 0.67) |
| R7: verse coverage vs independence | 16 | observed three-way overlap is 1.6-6.2 times the independent-coverage expectation; none below half; none with zero overlap |

Full T1 graph over all 67,677 eligible book triangles: median ratio 0.83, 5,907 raw hollow, 24 robustly hollow (v0: 16 of 65,889), 0 rich.

**Hypotheses**
- H5 (at least 12 of 16 below 0.5 under T1): **not testable** by the rule (only 6 testable). Among those 6, 6 of 6 are below 0.5.
- H6 (at least 12 of 16 below 0.5 in the Torah-only universe): **not supported** (0 of 14 testable).
- H7 (at least 12 of 16 below half of independent expectation): **not supported** (0 of 16).

**Exploratory U-PRIM (primary text to primary text)**
- L1: 364 eligible triangles, median ratio 1.16 (5%-95%: 0.94-1.74), 8 raw rich (> 2), 0 raw hollow, 0 robust.
- L2: 15,047 eligible triangles, median ratio 1.12 (0.79-2.42), 1,375 raw rich, 19 raw hollow, **28 robustly rich, 2 robustly hollow**.
- Examples (category level): Jewish Thought/Acharonim + Responsa/Acharonim + Tanakh/Writings: observed 160 vs expected 21 (ratio 7.4, robustly rich). Chasidut/R' Tzadok HaKohen + Halakhah/Acharonim + Second Temple/Philo: observed 17 vs expected 37 (ratio 0.47, robustly hollow).

## 2. Interpretation

- The v0 hollow book triangles are real as a statistical pattern in the commentary graph, but they are weak and depend on the universe. Restricting to Torah verses lifts their ratios from 0.16-0.42 to 0.61-0.70: a large part of the hollowness came from mixing passages anchored outside the Torah. Against independent coverage there is no hole at all: the three commentators meet on 1.6 to 6 times more verses than chance, because commentators cluster on the same verses.
- So "hollow" here means "fewer three-way meetings than the pair overlaps imply", a mild deficit, not "these commentators avoid each other".
- Adding structural untyped links (U-BASE) does not remove the pattern for the 6 triangles that stay testable, but I cannot say anything about the other 10 (they dropped out of eligibility). Adding all untyped links leaves nothing testable, because the hub cap (3..40) excludes the busiest verses. I did not separate which of the two causes (pair < 100, expected < 20, or the cap) removed each triangle.
- Primary-text links (U-PRIM) show the opposite sign of the commentary graph: a median ratio above 1 and many rich triangles, all among Acharonim thought/responsa/Chasidut together with parts of Tanakh. That fits later authors citing broadly across Tanakh, but this is a reading, not a test. Part of it may be the pairwise null underestimating triples when passages are heterogeneous (topo found the same direction for OpenAlex).

## 3. Limits
- Only 6 of 16 triangles are testable under T1 and none under T3, so "holds" is a statement about 6, not 16.
- The hub cap and the 100/20 thresholds were fixed in v0 and left unchanged; they decide testability. A different cap would change T1/T3.
- The classification is rule-based on the index fields. `dependence` is missing for 1,098 books, so some untyped links may be mis-classed as U-PRIM.
- The stratified null remains nearly saturated (see v0 limits); the "holds" label is therefore weak evidence of anything beyond the raw deficit.
- R7 counts verses with a commentary link at segment level; ranges are credited to their start verse, which can understate coverage of long-range commentators.
- U-PRIM findings are exploratory with no pre-registered hypothesis; the L2 robust labels use the same near-saturated stratified null.

## 4. Closing summary of the hollow-triangle study (v0 + v1)
- **What the data support.** The A-COM book-level hollow triangles (16 robust of 65,889) are a mild deficit of three-way meetings relative to what the pair overlaps imply. The deficit shrinks when the universe is restricted to Torah verses (ratios 0.16-0.42 become 0.61-0.70), and against independent verse coverage there is no deficit at all (the three commentators share 1.6-6.2 times more verses than chance). The sets of verses each commentator covers are different and selective (descriptions and per-book coverage in the index), so the pattern reads as **coverage: who comments on which verses, not avoidance between commentators.**
- **What I did not test.** I did not run a causal test of "coverage explains it" (R6 and R7 are a universe restriction and a descriptive count, not an intervention). A stronger statement would need a model that predicts each commentator's verse set from the base-text structure.
- **Status.** The hollow-triangle study is closed. No further hollow-triangle runs are planned. The triangle list stays in the local scratchpad only.
