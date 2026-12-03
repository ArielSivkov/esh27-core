# RESULTS_sefaria_time_v0: "time machine of ideas", 20 verses across periods and worlds (2026-12-03)

Pre-registration: `PREREG_sefaria_time_v0.md` (pushed before the run). Code: `sefaria_time.py`. Outputs: `results/sefaria_time_summary.json`, `results/run_time.log`. Aggregates only; the per-verse table went to HQ by message.

## 1. Facts
- Linking books: 1,213 distinct books link to the 20 verses (V-ALL: 4,267 verse-book pairs with a period; V-COM, typed commentary only: 184 books, 642 pairs). Period source: 943 books by official `era`, 89 by `compDate` fallback, 181 undated (15%, left out of period tests).
- **H13 (corpus-composition anchor): supported.** The Acharonim period has the largest number of linking books in 19 of 20 verses (V-COM) and 20 of 20 (V-ALL), 17 of 20 after dropping the 5 biggest books per world.
- **H11 (Chasidut enters no earlier than Kabbalah) and H12 (Halakhah enters no later than Kabbalah): not testable.** With the pre-registered controlled entry (at least 2 books and at least 2 times the pooled baseline share), no verse has both worlds entering (0 of the 10 required), in V-COM, V-ALL, official-era-only, drop-top-5 and both thresholds. Controlled entries are rare: V-ALL has 4 verse-entries for Halakhah, 2 for Kabbalah, 2 for Chasidut; V-COM has 3 for Chasidut (all in Acharonim) and none for the other two worlds; at threshold 3.0 V-COM has none.
- **Raw (uncontrolled) entries do show the expected order** in V-ALL: among 16 verses with both Chasidut and Kabbalah, Chasidut is not earlier in 16 of 16 (Chasidut enters in Acharonim in all 19 verses where it appears; Kabbalah in Rishonim in 13 and Acharonim in 3 of the 16 where it appears); among 15 verses with both Halakhah and Kabbalah, Halakhah is not later in 15 of 15 (Halakhah enters in Rishonim in 15 of the 18 verses where it appears). Strict sequence Halakhah, Kabbalah, Chasidut: 2 of 20 verses raw, 0 controlled.
- Controlled jumps in V-ALL (counts of verse-world entries by period): Halakhah in Geonim 2 and Modern 2; Kabbalah in Rishonim 1 and Modern 1; Chasidut in Modern 2; Midrash in Tannaim 3 and Amoraim 2; Talmud across Tannaim, Geonim, Rishonim, Acharonim; Jewish Thought in Rishonim 2, Acharonim 1, Modern 1; Responsa in Acharonim 2 and Modern 2.

## 2. Interpretation
- The order Halakhah and Kabbalah (Rishonim), then Chasidut (Acharonim) that appears in raw entries is the order of the corpus itself: the same pattern holds for almost every verse, and almost no verse departs from the pooled baseline by a factor of 2. So at the level of these 20 verses, "idea jumps between worlds" is mostly a statement about when each world produced commentary, not about verses that behave differently.
- The few verse-specific entries (about 8 across 20 verses in V-ALL) are candidates for jumps, but the pre-registered robustness requirement (same finding in four variants) is not met for any hypothesis, so none is called a finding.

## 3. Limits
- Sefaria links are not complete coverage of the literature on a verse; typed commentary (V-COM) is thin for Kabbalah and Halakhah, which mostly appear as untyped links (V-ALL).
- 20 verses are a small sample; the baseline is pooled over the other 19, so it is itself verse-specific to this set.
- The 2 books and 2 times thresholds were fixed before the run; they make controlled entry strict. Only 3.0 and 1.5 were checked.
- Period labels combine official eras with a date-based fallback; undated books (15%) are excluded, and a book is counted once per verse regardless of how many links it has.
- Worlds are official top-level categories; a work like the Zohar or a Chasidic classic sits in one category only.
