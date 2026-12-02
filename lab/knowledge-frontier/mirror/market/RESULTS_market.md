# Market mirror M1: results (2.12)

Preregistration: PREREG_market.md (pushed before the run, plus an amendment for a data-fetch bug that produced an empty first run, no result involved).
Code: m1.py, run on a Kaggle CPU notebook with internet. Raw per-asset lines: m1_log.txt. Aggregate numbers only.

## Fact (what ran)
24 series with at least 1000 daily returns: 14 equity indices (US x3, UK, DE, FR, JP, HK, CN, IN, BR, IL, KR, AU), 3 FX pairs, 4 commodities, BTC, ETH, US 10y yield (TNX).
Equity index histories start between 1984 and 1997, FX/commodities 1996-2003, BTC 2014, ETH 2017; all end 2026-12-01. Fear and Greed index: 2018-02 to 2026-10 (3223 days). Source: Yahoo chart API and alternative.me.
Not reached: FRED (timeout), GDELT (429), Reddit (403). Kaggle notebooks reached 14 of 17 probed hosts, including Binance, Kraken, Bybit, OKX, CoinGecko, ECB, World Bank, Hacker News, Wikipedia; the container itself reaches only HuggingFace and Kaggle.

## Calculation (preregistered tests, counts from code)
| Hypothesis | Result | Rule | Verdict |
|---|---|---|---|
| HM1 volatility clustering (ACV > 0.10) | 23/24 all; 22/24 first half; 22/24 second half | >=90% all, >=85% halves | pass |
| HM2 fat tails (excess kurtosis > 3) | 24/24 all; 22/24; 23/24 | >=90%, >=85% | pass |
| HM3 leverage effect (LEV < 0) in equity indices | 14/14; 14/14; 14/14 | >=80%, >=70% | pass |
| HM4 herding in stress (mean pairwise corr, top-decile VIX minus bottom-half VIX) | 0.410 vs 0.277, diff 0.133 (n=4688 aligned days); halves 0.125 and 0.194 | diff >= 0.15, same sign in halves | fail (below 0.15 on the full sample; same sign in both halves) |
| HM5 overreaction (next-day return after -2 sigma minus after +2 sigma > 0) in equity indices | 9/14; 7/14 first half; 13/14 second half | >=60%, halves >=55% | fail (first half 50%) |
| HM6 contrarian sentiment: SPY 21-day forward return after F&G <= 25 minus after >= 75 | diff -0.2 percentage points, block-bootstrap 95% CI [-2.0, +1.5] (n 505 / 229 days); halves -0.9 and +0.8 points, both CIs include 0 | CI excludes 0, same sign | fail (null) |

Context numbers (medians over series): equity LEV -0.107, other LEV -0.036; lag-1 return autocorrelation median -0.001 (equity) and -0.025 (other); excess kurtosis median 8.9 (equity), 11.4 (other).
Series that missed HM1: TA125 (ACV 0.04). Notable: EURUSD and USDJPY have positive LEV (+0.17, +0.07), opposite to equities (the dollar acts as the safe side). Natural gas, copper, BTC and ETH show the largest next-day rebounds after -2 sigma days (REB 1.9, 0.9, 1.1, 1.7 points), but with few extreme days per series.

## Interpretation (kept separate from the facts)
- Three of six hypotheses passed (HM1-HM3). They are the textbook stylized facts of price series (volatility clusters, fat tails, volatility rises after falls). This is replication across 24 markets and two halves, not a new discovery.
- The fear asymmetry (HM3) is the cleanest signature: all 14 equity indices, both halves, while FX and commodities do not show it. It is consistent with falls being followed by more turbulence than rises, in equities specifically. This describes price series, not minds.
- Herding (HM4) rises in stress in the right direction in both halves, and the second half is above the threshold (0.194), but the full-sample difference missed the registered 0.15. Reported as a fail.
- Overreaction (HM5) is unstable: 50% of equity indices in the first half, 93% in the second half. No stable claim.
- The crypto sentiment index (HM6) did not predict SPY returns in either direction. The registered contrarian story is not supported on these data.

## Red team (in conversation, after the numbers)
1. HM4 uses VIX to select the stress days. Correlations measured on high-volatility days are known to rise partly because volatility itself is higher (conditioning on volatility inflates correlation). So even the below-threshold difference may overstate herding. Not tested here: needs a rerun with volatility-standardised returns. Open.
2. HM5 rests on few extreme days per series (see ndn/nup in m1_log.txt) and the sign flips between halves in several indices (SPX, NDX, N225, SSE, BSE, BVSP, KOSPI). Treated as noise-prone, no claim.
3. HM6 overlapping 21-day windows: handled with a 30-day block bootstrap, effective sample is smaller than the raw n. The null is robust to that; the test cannot show a small effect.
4. Multiple comparisons: six hypotheses, three passes. The passes are well-known effects with large margins, so multiplicity does not threaten them; it does weaken any single marginal result.
5. Data quality: Yahoo only, one source. A 0.5 log-return guard removes data errors. TNX is a yield level in percent, so its log-return statistics (K=59) are odd and should not be read as price behaviour. One series missed HM1 (TA125), none was dropped.
6. Index data, not individual traders or HFT: nothing here measures agent behaviour.

## Limitations
Daily data only; indices not single stocks; Yahoo as the single source; no news text in this round; crypto sentiment index covers only 2018-2026; descriptive of price series, not of human psychology; one pass, no independent re-run.

## What next
M2: news-sentiment against returns (HuggingFace financial-news sets, GDELT when not rate-limited), HM4 rerun with volatility-standardised returns, intraday data for the high-frequency question (Binance/Kraken/Bybit/OKX are reachable from Kaggle notebooks), and the base-vs-instruct LLM mirror on the same market prompts.
