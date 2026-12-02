# Market mirror, round M1: behavioural signatures in global market data (preregistered before the run)

Status: written before any market data was loaded. Ariel approved a global markets direction (2.12, direct message).
Goal: describe what ~30 years of price data from many markets show about collective behaviour (fear, herding, overreaction),
as a description of price series, not proof of psychology. Aggregate numbers only.

## Data (Kaggle notebook with internet; public APIs)
Yahoo chart API, daily, range max: equity indices (US x3, UK, DE, FR, JP, HK, CN, IN, BR, IL, KR, AU), FX (EURUSD, USDJPY, GBPUSD),
commodities (gold, WTI, copper, nat gas), crypto (BTC, ETH), VIX, US 10y yield. Fear and Greed index (alternative.me, full history).
Returns: daily log returns, dropped if |r| > 0.5 (data error guard).

## Per-asset measures
K excess kurtosis; S skew; AC1 lag-1 autocorrelation of r; ACV lag-1 autocorrelation of |r|; LEV corr(r_t, |r_{t+1}|);
REB mean next-day return after r < -2 sigma minus mean after r > +2 sigma (sigma = full-sample std); MON mean Monday return / std.
Robustness: same measures in first half and second half of each series.

## Hypotheses and pass rules (assets counted among those with >= 1000 days)
- HM1 volatility clustering: ACV > 0.10 in >= 90% of assets, and in both halves in >= 85%.
- HM2 fat tails: K > 3 in >= 90% of assets, both halves >= 85%.
- HM3 fear asymmetry (leverage effect): LEV < 0 in >= 80% of equity indices, both halves >= 70%.
- HM4 herding in stress: mean pairwise correlation of equity indices (aligned dates, >= 6 indices) is higher in the top-decile VIX days
  than in the bottom-half VIX days by >= 0.15; same sign in both halves of the sample.
- HM5 overreaction: REB > 0 in >= 60% of equity indices; both halves >= 55%.
- HM6 contrarian sentiment: SPY forward 30-day return after Fear and Greed <= 25 is higher than after >= 75 (difference reported with bootstrap CI;
  pass if CI excludes 0 and same sign in both halves). Crypto fear-greed index, so this is a test on a crypto-sentiment index against SPY: report as such.
- Crypto vs equity: report all measures side by side, no threshold.

## Red team (in conversation, after the numbers)
Overlapping-window dependence (HM6: effective n, block bootstrap by 30 days), survivorship (indices only, no stocks), data errors,
different trading calendars (HM4 aligned dates only), regime dependence (halves), multiple comparisons (6 hypotheses).

## Limits
Public daily data, indices not individual traders, correlation not mechanism. Descriptive of price series, not of human minds.

## Amendment 2.12 (before any substantive result)
First run returned no usable data: Yahoo downgraded `range=max` requests to monthly bars (about 170 points per index), so no asset passed the 1000-day filter and every count was 0 of 0.
This is a data-fetch bug, not a result. Fix: request with explicit `period1=0&period2=now`. Hypotheses, thresholds and measures are unchanged. The empty log is kept as m1_log_run1_empty.txt.
