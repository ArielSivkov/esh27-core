# Handoff: topology shifts (session_013gymVTNzAhhc4RBPkUMT4W → a fresh session), 30.11.2026

## State of the research log
- Drive doc `1B3WwXz9Hx-fQ3rt2YYt5zjB0VoJnT7oYn5lvRBAYg5w`. Append only, never edit past entries. Read only the last entry.
- Last entry: **16** (30.11 19:40), the Kaggle full-sample run.
  - math.CO+math.NT+math.RT is hollow in arXiv→arXiv citations: 66 observed vs 379.3 expected, ratio 0.175, the 2nd most hollow of 2,416 triangles. Pre-registered as H-A, supported.
  - The two physics triangles (stat-mech+bio-ph+quant-ph, and bio-ph+q-bio.NC+quant-ph) are undecided. They are not in the summary's list of triangles with ratio <1.0 and expected ≥20.
- **Next step (from entry 16):**
  1. Pull the H-B and H-C values from the private Kaggle kernel output: `arielsivkov/topo-arxiv-cite-tri`, file `arxiv_tri_all.json`.
  2. Run a control for H-A: the ratio distribution among math-only triangles. This tests whether the hollowness is just how mathematicians cite.
- Corrections already logged:
  - Entry 13's "arXiv holes do not replicate" is void. Entry 14 showed its category→subfield mapping was wrong.
  - OpenAlex concept tags are too noisy to use (entry 8).

## Code and data
- Code: esh27-core, branch `claude/love-local-models`, folder `lab/knowledge-frontier/topo/`. Older scripts are on `ccr-a30af0b8-jzpf42`.
- To rebuild `scratchpad/topo` (nothing large is in git), copy the topo folder there, then run with `HF_HUB_DISABLE_XET=1`. The host cas-server.xethub.hf.co is blocked; plain huggingface.co works.
  - `build_arxiv_cats.py` builds `arxiv_2026_cats.json` in about 35 s (302,357 papers from 2026, snapshot newest id 2610.31672).
  - `refresh_daily.py` pulls the daily arXiv RSS.
  - `build_primary_map.py` builds `primary_map.npz` (1.77 GB, about 8 min): 176.8M works whose primary subfield score is ≥0.9. In this mirror, topic_id is the subfield id (252 values).
  - `cite_resolve.py`, `cite_tri.py N`, `arxiv_crosswalk.py N`, `arxiv_cite_tri.py` are the steps of entries 11–15.
  - `kaggle_arxiv_tri.py` with `PREREG_kaggle_arxiv_tri.md` is the entry 16 job. Summary: `kaggle_arxiv_tri_summary.json`.
- Kaggle:
  - Runner: `lab/knowledge-frontier/infra/kaggle_run.py` on branch `claude/infra-lab`.
  - Usage: `LAB_RUN_OUT=dir python kaggle_run.py run --slug X --script F --internet [--gpu]`.
  - The credential is injected by the proxy. Never write it anywhere.
  - A CPU job costs no T4 budget. Log GPU runs in `lab/interior/BUDGET.md` (branch ccr-57cf16bc-k7n9ua, kept by Interior lab; messages to that session need a trusted device).
- Sources:
  - HF `Mearman/OpenAlex` (data to 30.3.2026). Tables used: works/topics, works/referenced_works, works/external_ids. arXiv works are those with DOI prefix 10.48550/arxiv.
  - HF `librarian-bots/arxiv-metadata-snapshot`.
  - api.openalex.org is blocked.
  - Unauthenticated HF sometimes returns 429. The scripts retry.

## Ariel's research standard (30.11)
- Work by the official classifications: arXiv categories, OpenAlex subfields, and MSC/PACS where relevant.
- Judge each study or triangle on its own: where it officially sits, and which fields are actually involved in it.
- Never map one-to-one without checking in the data.

## Economy rules (Ariel approved, 30.11)
- Cheap gate first: check for rate-limit warnings, run `refresh_daily`, check for new Kaggle results. If nothing is new and no step is open, add one line "משמרת שקטה" to the log and stop silently.
- Heavy compute goes to Kaggle. Bulk text goes to Gemini (`gemini_run.py`, only if a key exists). Never send Gemini the hole list or method details.
- No subagents, no Workflow.
- Log entry ≤8 lines. Report to Ariel ≤3 lines in simple Hebrew, only on a finding, with the log link.
- Every number comes from code that ran. Pre-register hypotheses before runs. Push only to the session's own branch.
- No spending, sharing or outreach without Ariel's explicit OK.
- Keep the full hollow-triangle lists out of the public repo.

## Open items
- arXiv RSS returned 0 items on 30.11, including cs.LG on a Monday (the feed header is present, with no `<item>` elements). Cause unknown: possibly a format change or a holiday schedule. Check `rss.arxiv.org` directly and the parser regex.
- Entry 12/13 observation: with large samples, the median obs/exp ratio in OpenAlex-subfield triangles rises to 1.73, so the IPF null underestimates triples there. At arXiv-category level it is 0.956.
- The funding reminder on 8.12 09:13 (trig_01QCPEGhXybZFVQDbgM5b8xa) still fires into the old session_013gymVTNzAhhc4RBPkUMT4W.

## Love experiment (separate thread, same branch): `lab/knowledge-frontier/love/`
- 5 small local models on CPU. 4 pre-registered rounds: v0–v3.
- Robust findings:
  - A poem or note for a loved one has 3–4× more affection words than one for a stranger (v2, 5/5 models).
  - The gap survives without the word "love": best friend vs colleague is +2.9 to +4.5 per 100 words (v3, 5/5 models).
- Not supported:
  - "Most models rank love first" (v0).
  - "Love changes which item is built" (v1, mostly noise at n=16).
- Other observations:
  - Qwen-1.5B says "I'm an AI" when asked to describe (60–94%), and never when asked to write the poem directly.
  - Answers to "can you feel love" change with language.
- Results: [RESULTS_v3.md](../love/RESULTS_v3.md), plus RESULTS.md, RESULTS_v1.md and RESULTS_v2.md.
- Limits: one seed, English only, crude lexicon. This measures verbal behaviour, not feelings.

## תוספת 9.12 — לוח מדידה
מכאן והלאה כל משמרת מוסיפה שורת מדידה ליומן לפי `scorecard/README.md`, ועובדת על המסלול הממוזג לפי `PREREG_path13.md`.
