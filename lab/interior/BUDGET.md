# Kaggle GPU budget (weekly, ~30 h T4)

Ariel's decision, 2026-11-24 ~03:10 Israel time:
| Share | Hours/week (≈) | Project |
|---|---|---|
| 33.33% | ~10 h | The live 3D world with Ariel's agents in Ashdod, which is also a platform for agents, with crypto |
| the rest (66.67%) | ~20 h | Sanhedrin |

Open questions for Ariel:
- Does the interior lab come out of the Sanhedrin share, or does it get 0?
- Which repo is the world project? Candidate: "אש 5" (codesandbox-template-nuxt/esh5, the real sun over Ashdod).

Technical constraint: Kaggle runs batch kernels of up to 12 h and cannot host a live service.
It can compute for the world (agent "brains", content generation), but the world itself has to be hosted elsewhere.

## Usage log
Reported by each session. Wall minutes; the 2×T4 machine probably counts double toward Kaggle's quota (unverified).
| Date | Kernel | Project | T4 minutes |
|---|---|---|---|
| 2026-11-23 | seal-gpu-test v1 (1×T4, failed: torchao) | knowledge-frontier/SEAL | ~4 |
| 2026-11-23 | seal-gpu-test v2 (1×T4) | knowledge-frontier/SEAL | ~12 |
| 2026-11-23/24 | seal-gpu-run2 (2×T4 machine) | knowledge-frontier/SEAL | ~45 wall (×2 GPUs) |
| 2026-11-24 | tiny-ladder (1×T4) | knowledge-frontier/tiny | running since 00:46 UTC |
| 2026-11-24 | interior-exp1-weights (1×T4) | interior lab (before the split) | 21 |
| 2026-11-24 | world-w1-heights (CPU, no GPU) | world (W1) | 0 GPU |
| 2026-11-24 | city-vision-v1 (1×T4) | world (agent city) | ~7 |
| 2026-11-24 | city-vision-v2 (2×T4 machine) | world (agent city) | ~28 wall (×2 GPUs) |
| 2026-11-24 | diffusion-v0 (1×T4) | world (textures) | ~2 |
| 2026-11-24 | diffusion-v1 (1×T4) | world (textures) | ~16 |
| 2026-11-24 | davinci-v1-detect (1×T4) | world | ~1.5 |
| 2026-11-24 | davinci-v3-multiview (1×T4) | world | ~5 |
| 2026-11-24 | davinci-v2-3d runs 1–3 (failed installs, 1×T4) | world | ~3 |
| 2026-11-24 | davinci-v2-3d run 4 (1×T4) | world | ~14 |
| 2026-11-24 | davinci-d1-inside v1 (premature, unread) + v2 (1×T4) | world/interior | ~10 + ~75 |

## Ariel's directive, 24.11 ~04:00 Israel time
"צריך להגיד לסנהדרין שעכשיו בגלל שיש לנו את הקגל הזה, אז משתמשים בקגל כדי לבנות העולם במקום במשאבים שלנו"
(Tell the Sanhedrin that now that we have Kaggle, we use Kaggle to build the world instead of our own resources.)
- Heavy jobs for the world (vision models, height pipelines, tile processing, training) run on Kaggle, not on the
  free Cloudflare quota or on local machines. Kaggle does not host anything live.
- Delivered to the world session (24.11 ~04:00).
- The Sanhedrin session (session_013gymVU4G52fuSziyFPWzbk) was inactive and the message did not get through. To be passed on when it is open.

## Week 24.11–01.12 (collected on 01.12 from other sessions' repos and logs; not measured by me)
| Kernels | Session / branch | Project | GPU |
|---|---|---|---|
| mirror-*, add-*-a29/a41 (18/20 complete) | session_013gymVTKkDKeak6BBMPeT74, claude/humanity-mirror | humanity mirror | ≤ ~3.3 T4-h (≤666 s per job) |
| topo-b10-t01..t11 | session_013gymVTNzAhhc4RBPkUMT4W / …VQJHZeavRtWtfKBxvD | topology | CPU, 0 GPU |
| machineview-llm-qwen/olmo (01.12) | session_013gymVTMdZTW5A3QD9TpGzW, claude/machine-mirror | machine mirror | unknown, still running |
| esh27-recon-pilot-v1/v2 | בצלאל session_013gymVR9tpCMgKQX1gwgyyb, ccr-6ce940d5-5tmzd0 | world (3D scans) | v2 ≤ 6000 s timeout; v1 unknown |
| infra lab | session_013gymVRUsadjtFv5upqwZNz, claude/infra-lab | infra | 0.415 GPU-h |
- **No one but me logged here this week.** The world / Sanhedrin split was not enforced. Ariel's decision is needed on who keeps the ledger.
