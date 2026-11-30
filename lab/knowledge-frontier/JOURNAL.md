# יומן ריצות – נוצר אוטומטית

הקובץ נבנה מחדש מ-`runs/*/manifest.json` בכל ריצה (`infra/labrun.py index`). לא לערוך ידנית.
כל ריצה נרשמת, גם כישלון. ההשערה והקריטריון נשמרים בקומיט נפרד לפני שהריצה מתחילה;
העמודה 'רישום מראש' אומרת אם הקומיט הזה גם נדחף לגיטהאב לפני ההרצה.

| התחלה (UTC) | ריצה | מצב | משך | עמידה בקריטריון | רישום מראש | השערה | תוצאה |
|---|---|---|---|---|---|---|---|
| 2026-11-24T00:05:53Z | `20261124T000553Z-cost-per-experiment-9050` | ok | 0.0s | pass | קומיט מקומי | Speed and cost per SEAL experiment can be derived from seal/arms_resu… | T4 3.3 min/round vs CPU 25.5-60.0 (x7.7-x18.0); <= 180 runs/week on t… |
| 2026-11-24T00:05:53Z | `20261124T000553Z-host-probe-752f` | ok | 0.5s | fail | קומיט מקומי | The GPU and data hosts used by earlier sessions (api.kaggle.com, hugg… | 3 reachable, 9 blocked: api.kaggle.com, www.kaggle.com, huggingface.c… |
| 2026-11-24T00:05:54Z | `20261124T000554Z-offline-verification-3053` | ok | 0.7s | pass | קומיט מקומי | The committed lab reproduces every number in infra/expected.json offl… | 14 pass, 0 fail, 0 skipped (Python 3.13.18) |
| 2026-11-24T00:05:56Z | `20261124T000555Z-infra-test-suites-56b2` | failed | 11.2s | fail | קומיט מקומי | Scanner and labrun behave as specified: 13 credential kinds caught, n… |  |
| 2026-11-24T00:06:27Z | `20261124T000626Z-infra-test-suites-2d8e` | ok | 11.2s | pass | קומיט מקומי | Same as run 20261124T000555Z-infra-test-suites-56b2, after fixing the… |  |
| 2026-11-24T01:09:01Z | `20261124T010901Z-cost-per-experiment-v2-c58c` | ok | 0.0s | pass | קומיט מקומי | Re-derivation after the red team: the same-config T4/CPU ratio and th… | T4 vs CPU, same config: x7.7 per round (x7.0-x8.5), x5.1 whole run; ~… |
| 2026-11-24T01:09:02Z | `20261124T010902Z-host-probe-6aab` | ok | 0.6s | fail | קומיט מקומי | Kaggle and Hugging Face are reachable from this session (they were bl… | 3 reachable, 9 blocked: api.kaggle.com, www.kaggle.com, huggingface.c… |
| 2026-11-24T01:09:03Z | `20261124T010903Z-offline-verification-v2-ba52` | ok | 0.9s | pass | קומיט מקומי | After the red-team fixes the committed lab still reproduces every exp… | 16 pass, 0 fail, 0 skipped (Python 3.13.18) |
| 2026-11-24T01:09:05Z | `20261124T010904Z-infra-test-suites-v2-d616` | ok | 59.8s | pass | קומיט מקומי | Scanner, labrun (one test per red-team finding) and empty-machine boo… |  |
| 2026-11-24T01:32:47Z | `20261124T013247Z-offline-verification-v3-5406` | ok | 1.0s | pass | קומיט מקומי | After red-team rounds 1-3 the committed lab reproduces every expected… | 16 pass, 0 fail, 0 skipped (Python 3.13.18) |
| 2026-11-24T01:32:49Z | `20261124T013249Z-infra-test-suites-v3-88ce` | failed | 69.4s | fail | קומיט מקומי | All four suites pass on the final code: scanner, 30 labrun scenarios,… |  |
| 2026-11-24T01:35:09Z | `20261124T013509Z-infra-test-suites-v4-050c` | ok | 77.4s | pass | קומיט מקומי | Same as run 20261124T013249Z-infra-test-suites-v3-88ce after fixing t… |  |
| 2026-11-24T01:52:17Z | `20261124T015215Z-free-sources-probe-5962` | ok | 9.2s | pass | נדחף | OEIS data, the Erdős problems database and their Lean statements are … | OEIS 401864 sequences via GitHub; Erdős 1221 problems, 563 open, 240 … |
| 2026-11-30T01:38:32Z | `20261130T013829Z-host-probe-30-11-9e3c` | ok | 0.5s | fail | נדחף | After Ariel's yes on 30.11, api.kaggle.com and huggingface.co are rea… | 3 reachable, 9 blocked: api.kaggle.com, www.kaggle.com, huggingface.c… |
| 2026-11-30T01:58:54Z | `20261130T015852Z-kaggle-api-ping-30-11-4454` | ok | 0.2s | pass | נדחף | The Kaggle API answers a read-only ListKernels call from this session… |  |
| 2026-11-30T01:59:14Z | `20261130T015912Z-kaggle-lean-check-c240` | ok | 92.9s | fail | נדחף | Lean 4 (elan, core library) installs on a Kaggle CPU machine with int… |  |
| 2026-11-30T02:01:02Z | `20261130T020100Z-kaggle-lean-check-v2-0d02` | ok | 92.8s | pass | נדחף | Lean 4 (elan, core library) installs on a Kaggle CPU machine with int… |  |
| 2026-11-30T02:03:04Z | `20261130T020302Z-seal-2xt4-parallel-throughput-aa6e` | ok | 1370.1s | pass | נדחף | Two independent SEAL runs (Qwen2.5-1.5B, 3 rounds) on two T4s at once… |  |
| 2026-11-30T02:33:41Z | `20261130T023339Z-gemini-ping-30-11-4b7e` | failed | 0.3s | fail | נדחף | GEMINI_API_KEY works: models list and a short text call succeed | models HTTP 200 (65 listed); generate gemini-2.5-flash-lite HTTP 404,… |
| 2026-11-30T02:33:58Z | `20261130T023356Z-gemini-ping-v2-30-11-62fb` | ok | 0.8s | pass | נדחף | GEMINI_API_KEY works: models list and a short text call on gemini-3.5… | models HTTP 200 (65 listed); generate gemini-3.5-flash-lite HTTP 200,… |
| 2026-11-30T02:38:30Z | `20261130T023828Z-gemini-ping-30-11-b-a975` | ok | 0.7s | pass | נדחף | GEMINI_API_KEY still works from a fresh session: models list and a sh… | models HTTP 200 (65 listed); generate gemini-3.5-flash-lite HTTP 200,… |
| 2026-11-30T02:38:40Z | `20261130T023838Z-kaggle-api-ping-30-11-b-e901` | ok | 0.2s | pass | נדחף | The Kaggle API still answers a read-only ListKernels call from a fres… |  |
| 2026-11-30T02:49:32Z | `20261130T024929Z-q-evo-r4-pilot-a4f9` | ok | 38.8s | fail | נדחף | gemini-3.5-flash-lite, mutating the best programs, writes valid 4-AP-… | 7/20 valid; best score 0.8807 (seed 0.8807), matches 1/7; est $0.1518… |
| 2026-11-30T02:50:14Z | `20261130T025013Z-q-gpu-probe-a-gpu-probe-b-98db` | ok | 123.1s | pass | נדחף | [gpu-probe-a] a job in a queue pair sees exactly one T4 (its own card… |  |
| 2026-11-30T03:01:44Z | `20261130T030142Z-q-tagcmp-50-0e2b` | ok | 21.6s | fail | נדחף | On 50 items with a computational key (SEAL frozen test: 13 mul, 13 be… | Gemini 40/50, Claude 50/50 (no-mul: Gemini 0.73, Claude 1.0); est $0.… |
| 2026-11-30T03:05:59Z | `20261130T030557Z-q-tagcmp-50-max64-35bb` | ok | 22.3s | fail | נדחף | Gemini's 3 empty/short answers in tagcmp-50 came from the 16-token ou… | Gemini 42/50, Claude 50/50 (no-mul: Gemini 0.784, Claude 1.0); est $0… |
| 2026-11-30T03:07:16Z | `20261130T030714Z-q-weekly-costs-2026-11-30-d7dd` | ok | 0.1s | pass | נדחף | The weekly report can be built from records alone: every run this wee… | week 2026-11-30: 13 runs; Kaggle GPU <= 0.415 h of 30; Gemini 120 cal… |
| 2026-11-30T03:14:02Z | `20261130T031400Z-q-tagcmp-50-v3-5443` | ok | 22.5s | fail | נדחף | After the red-team fixes (last-k parser ignoring the b0/b1 labels, ra… | Gemini 40/50, Claude 50/50 (no-mul: Gemini 0.73, Claude 1.0); est $0.… |
| 2026-11-30T03:14:28Z | `20261130T031427Z-q-evo-r4-v2-38bf` | ok | 100.1s | pass | נדחף | Telling the model why recent candidates were rejected (feedback) and … | 25/27 valid (11 distinct, not seed); best score 0.953 (seed 0.8807), … |
| 2026-11-30T16:15:28Z | `20261130T161527Z-gemini-ping-proxy-30-11-da19` | ok | 0.8s | pass | נדחף | After the key moved to a network secret (GEMINI_API_KEY deleted), gem… | models HTTP 200 (65 listed); generate gemini-3.5-flash-lite HTTP 200,… |
| 2026-11-30T16:17:35Z | `20261130T161733Z-q-weekly-costs-2026-11-30-v2-fee0` | ok | 0.1s | pass | נדחף | Re-priced from tokens with the verified gemini-3.5-flash-lite price (… | week 2026-11-30: 17 runs; Kaggle GPU <= 0.415 h of 30; Gemini 198 cal… |
| 2026-11-30T16:35:42Z | `20261130T163539Z-q-seal-v1-seal-v2-ef87` | failed | 3628.1s | error: KeyError: 'items' | נדחף | [seal-v1] SEAL (loop_sci_gpu2.py, Qwen2.5-1.5B, K=4, seed 27, 3 round… |  |
| 2026-11-30T17:36:14Z | `20261130T173612Z-q-seal-v1v2-compare-eb65` | ok | 0.0s | fail | נדחף | The 39 impossible Euler items did not change SEAL's conclusions: with… | promotions same=False (None vs None); euler v1 None vs v2 None |
