# PREREG_sefaria_v0: where do Jewish sacred texts "meet" in Sefaria's link graph (2026-12-02, written BEFORE any triangle was computed)

Status at writing: I downloaded the data and looked only at descriptive marginals (row counts, link-type counts, name-resolution coverage, schema). No co-occurrence triple, no ratio, no triangle list has been computed.

## Data (fixed)
- Source: Sefaria's official bulk export, `storage.googleapis.com/sefaria-export/links/links0..17.csv` (5,191,950 link rows; columns: Citation 1, Citation 2, Conection Type, Text 1, Text 2, Category 1, Category 2). Index and official categories: `www.sefaria.org/api/index` (6,677 books, each with an official `categories` path and `dependence` flag). Dates: `/api/v2/raw/index/<title>` (`compDate`, `era`), fetched only for books that appear in the analysed links.
- Book = longest title in the index that equals the link's `Text` name or is a prefix of it before a ", " (this resolves "Tur, Orach Chayim" -> "Tur", dictionary entries -> the dictionary). Measured name coverage before pre-registration: 99.9998% of mentions. Unresolved names are dropped and counted.
- Official classification, never invented: L1 = `categories[0]` (14 values), L2 = `categories[:2]` joined, book = resolved title.

## What is a "link" (three separate analyses, never pooled)
Sefaria's `Conection Type` is the label that Sefaria itself gives.
- **A-COM (commentary graph)**: types `commentary`, `super_commentary`, `super commentary`, `targum`. A commentary link is structural: a book exists *as* commentary on a base text. Co-occurrence here measures which commentary layers sit on the same base passage. Cross-check: share of A-COM links whose commentary-side book has `dependence` in {Commentary, Targum}.
- **A-CIT (citation graph)**: types `quotation`, `quotation_auto`, `quotation_auto_tanakh`, `allusion`. A text quotes or alludes to another.
- **A-OTH (not analysed for hypotheses)**: blank type (2.17M rows), `reference`, `related`, `related passage`, `mesorat hashas`, `ein mishpat*`, `sifrei mitzvot`, `midrash`, `essay`, `mishnah in talmud`, and all other labels. Blank type has no Sefaria semantics, so it is excluded. Only descriptive counts are reported.
- Links are treated as undirected (the export does not reliably say who cites whom): both endpoints are passages.

## Passage, incidence, triangles
- Passage = (text name, start of the locator at segment level). A range "1:1-6:8" is attributed to its start segment. Robustness: section level (last ":n" dropped).
- For passage x, S(x) = set of categories (or books) of the passages that x is linked to inside the analysed graph. Own-category neighbours are allowed.
- Triangle (A,B,C): obs = number of passages with A,B,C all in S(x), using passages with 3 <= |S(x)| <= 40. Pair counts n(A,B) likewise.
- Null (primary): 2x2x2 IPF fitted to the three pairwise margins and the passage total N (the "no three-way interaction" model, as in `topo/kaggle_arxiv_tri.py`). exp = IPF cell [1,1,1]. ratio = (obs+0.5)/(exp+0.5).
- Eligibility: all three pair counts >= 100 and exp >= 20. Otherwise the triangle is "not testable" (neither support nor refutation).
- Levels: L1 and L2 (confirmatory + exploratory), book (exploratory only, no confirmatory hypothesis).

## Hypotheses (fixed now)
Thresholds: hollow = ratio < 0.5; rich = ratio > 2.0.
- **H1 (A-COM, L2)**: the median ratio over eligible L2 triangles is > 1.25. Reason: popular base passages attract several commentary layers, which a pairwise null underestimates (topo showed a median of 1.73 at fine OpenAlex level). A median > 1.25 would mean "commentary meets more than expected" is mostly passage popularity, not a finding about specific corpora.
- **H2 (A-CIT, L1)**: every eligible L1 triangle that contains Second Temple together with Halakhah or Responsa is hollow (ratio < 0.5). Reason: a period/genre gap.
- **H3 (A-CIT, L1)**: the L1 triangle Kabbalah+Chasidut+Tanakh is rich (ratio > 2.0), if eligible.
- **H4 (A-CIT, L1)**: at least 20% of eligible L1 triangles lie outside [0.5, 2.0].
- Everything else (book level, other L1/L2 triangles) is exploratory: reported as "most hollow / most rich 5%" in aggregate.

## Red team (applies to every claimed hollow/rich triangle, L1 and L2)
1. **Commentary structure**: (a) A-CIT recomputed after removing passages whose anchor book has `dependence` Commentary/Targum; (b) stratified null: IPF fitted separately inside each stratum of the anchor passage's L2 category, expected summed over strata.
2. **Book size / passage popularity**: Spearman correlation of log(ratio) with log(exp) over eligible triangles; and ratio within exp quartiles.
3. **Period**: stratified null by anchor book period bucket from `compDate` midpoint (<200 CE, 200-600, 600-1000, 1000-1500, 1500-1800, >1800, unknown). If `compDate` exists for < 80% of anchor passages the check is reported as "not run".
4. **Granularity**: section-level passages instead of segment-level.
5. **Sampling uncertainty**: cluster bootstrap over anchor books (B = 200, seed 27), 95% percentile interval of the ratio.

## Verdict rule (fixed)
A triangle is called **robustly hollow** only if: ratio < 0.5, bootstrap upper bound < 0.8, stratified-by-L2 ratio < 0.7, and the period-stratified ratio < 0.7 (if run). **Robustly rich** mirrors it: ratio > 2.0, bootstrap lower bound > 1.25, stratified ratios > 1.4. A triangle that passes the raw threshold but fails a red-team test is labelled "structure-explained" and is not a finding.

## Publication rules
- Full triangle lists (including hollow ones) are written only to the local scratchpad, never into the repo. `RESULTS_sefaria_v0.md` carries aggregates and 3-5 examples.
- Every number in the results file comes from `sefaria_tri.py` in this folder, run after this file is pushed. Facts, interpretation and limits are kept in separate sections.
- Not tested: direction of citation, text-level (not link-level) overlap, Hebrew/English duplicates, links inserted by Sefaria's automatic linkers vs. by editors (partly visible in the type label only).
