# Black team, week of 30.11.2026: how this lab fails, and the prepared response

Each scenario says what was seen (FACT, with the record), why it could sink the project, the response that is
ready, and what is still open. Ordered by damage times likelihood, as judged here (a judgment, not a measurement).

## 1. The Gemini key leaks
- FACT: the key sits in an environment variable that every session and every command in the environment can read
  (get_environment, 30.11). The repository is public. Before today, secretscan did not recognise the key's `AQ.`
  format (check run in this session: the bare key and `{"key": ...}` were not caught).
- Why fatal: a leaked key is spent by others against the Google credit, with no cap of ours in the way.
- Ready: secretscan now has an `AQ.` rule and an exact-value rule for secret environment variables; hooks blocked a
  test commit with the real key in a file and in a message (0 commits). gemini_run already works with a key
  injected by the proxy.
- Closed 30.11 (afternoon): the key is a network secret (host generativelanguage.googleapis.com, header
  x-goog-api-key) and GEMINI_API_KEY is deleted (get_environment: no environment variables; this shell: not set).
  gemini_run works in proxy mode: run 20261130T161527Z-gemini-ping-proxy-30-11 (key_source proxy, HTTP 200).
  With no key in any process, the red-team finding "a candidate can read the key from /proc" is closed twice over.
- Still: if the key is ever found in git or a log, revoke it in Google AI Studio first, then clean up.

## 2. Spending runs past the cap without anyone noticing
- FACT: the monthly guard in gemini_run counts `costs/gemini_ledger.jsonl`. Prices for gemini-3.5-flash-lite are not
  verified (the price page could not be downloaded from this session), so the estimate uses the highest listed
  price: an upper bound, but the table itself is from memory.
- Why it fails: each session has its own copy of the ledger until it pushes. Two sessions (this lab and the
  topology shifts) can each see "month far below cap" while together they pass it. The cap also misses calls made
  outside gemini_run.
- Ready: ledger committed after each queue run; stop at 90% of the cap at a deliberately high 4.0 ILS/USD;
  per-call worst-case limit ($0.001 by default).
- Open: merge ledgers from all branches (as `labrun gather` does for runs) before checking the cap; a hard
  budget alert on the Google side, which only Ariel can set; verify prices.

## 3. Kaggle GPU quota runs out mid-week
- FACT: 30 GPU hours per week (stated by Ariel). This week so far: at most 0.415 h (weekly report, run
  20261130T030714Z). Four topology shifts a day will also use kaggle_run.
- Ready: the queue pairs GPU jobs two per T4x2 machine (run 20261130T025013Z: two jobs at the same time, one T4
  each); the weekly report shows hours used.
- Open: a per-day GPU budget in the queue that refuses a job when the week's projection passes 30 h.

## 4. Results that do not hold up
- FACT: the search pilot did not beat the simple greedy start (0.8807 → 0.8807, run 20261130T024929Z); the
  Gemini-vs-Claude test failed its criterion (40/50 vs 50/50, run 20261130T030142Z), and Claude's multiplication
  answers were seen before they were written (marked in the record).
- Why fatal: one reported "success" that later breaks costs the trust in every other number.
- Ready: criteria fixed before each run; failures recorded like successes; red team before every report.
- Open: a second, independent check of any positive search result (e.g. Lean or a separate checker).

## 5. Code written by a model runs on our machine
- FACT: evo.py runs Gemini's code with no network (unshare -n), an empty environment, CPU/memory/time limits.
- Why it fails: the code still runs as root in the container: it can read and write files, including the
  repository, and the processes' environments under /proc.
- Ready: no network, so nothing can be sent out directly; secretscan redacts known secrets in anything committed.
- Open (do next): run candidates as an unprivileged user in an empty directory.

## 6. Run records are believed more than they deserve
- FACT (README): the seals show records were not edited later; they cannot prove a run really happened.
- Ready: wording in every report says "recorded", not "proven".
- Open: signed commits or an external append-only log.

## 7. Memory loss between sessions
- FACT: the coordinating session lost its memory after /clear and worked from HANDOFF.md (its message, 30.11 04:43).
- Ready: README, JOURNAL.md and run records live in git; every result has a run id.
- Open: one short "state of the lab" file that each session updates at the end.

## 8. Public repository and licences
- FACT: OEIS b-files are copied into evo/data (CC BY-SA 4.0); Gemini output is committed in candidates.jsonl.
- Ready: the source and licence are named in the commit that added the files.
- Open: an attribution line next to the files; check Google's terms for publishing model output.
