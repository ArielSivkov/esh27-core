# PREREG_sefaria_time_v0: "time machine of ideas": how commentary on 20 well-known verses moves across periods and worlds (2026-12-03, written BEFORE any verse-level number was computed)

Status at writing: I have not looked at any link list for these verses. I know only the global facts from earlier runs (link-type counts, 6,171 books with `compDate` for 82%).

## Verses (fixed, 20)
Genesis 1:1, 1:27, 2:24, 12:1, 22:2; Exodus 3:14, 19:6, 20:2, 20:12; Leviticus 19:18; Numbers 6:24; Deuteronomy 6:4, 6:5, 30:14; Isaiah 2:4, 6:3; Micah 6:8; Habakkuk 2:4; Psalms 23:1, 121:1.

## Data and definitions (fixed)
- Links: Sefaria bulk export (as in v0). A link "touches" verse v if one endpoint is in the book of v and its locator is v, or is a within-book range that contains v (ranges are compared as (chapter, verse) tuples).
- The other endpoint's book (resolved as in v0) is the "linking book". A link whose other endpoint is a Reference-category book (dictionaries, encyclopedias) is dropped.
- Two link sets: **V-COM** = types commentary, super_commentary, super commentary, targum (primary, "commentary"); **V-ALL** = every type including untyped (robustness: "who treats this verse at all").
- **Period** of a linking book: the official `era` code from `/api/v2/raw/index/<title>` when present: T = Tannaim, A = Amoraim, GN = Geonim, RI/RM/RA = Rishonim, AH/AM/AA = Acharonim, CO = Modern. If `era` is missing, use `compDate` midpoint: < 220 Tannaim, < 600 Amoraim, < 1040 Geonim, < 1500 Rishonim, < 1900 Acharonim, otherwise Modern. No date at all: "undated" (kept out of period tests, reported). Period order: Tannaim, Amoraim, Geonim, Rishonim, Acharonim, Modern. The share of books dated by official era vs by fallback is reported.
- **World** of a linking book: its official L1 category (`categories[0]`: Tanakh, Talmud, Midrash, Halakhah, Kabbalah, Chasidut, Jewish Thought, Musar, Responsa, Mishnah, Liturgy, ...). A world is "present" for a verse in a period if at least 2 distinct books of that world and period link to it.
- **Enrichment control (the main confound: later periods simply have more digitised books)**: baseline b(w,p) = the share of world w among the distinct (verse, book) incidences of period p, pooled over the other 19 verses (leave-one-verse-out). For verse v: s(v,w,p) = share of world w among v's books of period p. enrichment = s / b. **Entry period** E(v,w) = the first period with at least 2 books of w and enrichment >= 2. A **jump** is an entry of world w in period p where w had no entry in any earlier period.
- Raw (uncontrolled) entry: first period with at least 2 books of w (reported for contrast).

## Hypotheses (fixed; primary = V-COM, controlled entry)
- **H11**: among verses with both a Kabbalah entry and a Chasidut entry, at least 70% have E(Chasidut) not earlier than E(Kabbalah). Needs at least 10 such verses; otherwise "not testable".
- **H12**: among verses with both a Halakhah entry and a Kabbalah entry, at least 70% have E(Halakhah) not later than E(Kabbalah). Needs at least 10 such verses; otherwise "not testable".
- **H13** (corpus-composition anchor): in at least 15 of 20 verses the Acharonim period has the largest number of distinct linking books. If true, raw entry periods mostly reflect corpus size, which is why the enrichment control exists.
- Exploratory (no hypothesis): the count of verses whose worlds enter in the order Halakhah then Kabbalah then Chasidut (strictly increasing entry periods) under raw and controlled entry; the distribution of jump periods per world.

## Red team
1. Same tests on V-ALL.
2. Drop the 5 books with the most verse-incidences in each world, recompute (book-size / giant-book check).
3. Only books with an official `era` (no fallback dating).
4. Sensitivity of the enrichment threshold: 1.5 and 3.0 instead of 2.
A finding is called "robust" only if it holds (same direction and threshold) in V-COM controlled, in V-ALL controlled, and with official-era books only.

## Publication
Aggregates only in the repo (counts, medians, shares by world and period, no per-verse tables). Per-verse details can go to HQ by message. Code: `sefaria_time.py`. Every number from code that ran. No Workflow, no subagents, no spending.
