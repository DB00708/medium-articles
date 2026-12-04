# D29: How much do mirrors inflate a Python package's download count?

Run date: 2026-12-03. Everything below is MEASURED from the public pypistats API. No login, no key.

## Question
pypistats shows a package's downloads with and without PyPI mirrors. How big is the mirror share, does it depend on how popular the package is, and what else in the daily series should make you doubt a total?

## Data
- Source: `https://pypistats.org/api/packages/<name>/overall` (daily downloads, both categories `with_mirrors` and `without_mirrors`) and `.../system` (downloads by operating system). pypistats keeps 180 days; the series fetched is 2026-06-05 to 2026-12-02 (181 days).
- Package list: public top-15,000 list by last-30-day downloads (`hugovk.github.io/top-pypi-packages`, updated 2026-12-01).
- Sample: 50 packages drawn at random (seed 29) from each of four rank tiers: 1-100, 101-1,000, 1,001-5,000, 5,001-15,000. 200 drawn, 196 kept (4 had fewer than 170 days of daily rows: 142, 168, 162 and 43; not tested why). So the sample covers the top 15,000 only, not the long tail below it.
- Raw answers stay in `data/` (local, git-ignored, contain package names). `results/` holds aggregates only: no package names.

## Run (clean folder, about 15 minutes, because the API allows 60 calls a minute)
```
python3 -I fetch.py      # needs curl; writes data/raw_*.json
python3 -I analyze.py    # writes results/summary.json
python3 -I try_it.py requests rich tqdm   # the reader tool; output in results/try_it_output.txt
```
`make_thumb.py` and `make_charts.py` (in the article image folder) need pillow and read `results/summary.json` only.

## Definitions
- Mirror share = (downloads with mirrors - downloads without mirrors) / downloads with mirrors, summed over all days. pypistats says its normal numbers already ignore known mirrors such as bandersnatch.
- Biggest day vs normal day = largest single day (without mirrors) divided by the median day.
- Spike package: biggest day more than 5 times the median day.
- Day extra = (biggest day - median day) / 181-day total, without mirrors: what the biggest day adds above a normal day. Median 0.488%, against a median mirror share of 0.547%; 38 packages above 1% (mirrors: 46); the day extra beat the mirror share in 78 of 196.
- Linux share = Linux downloads / downloads whose system pypistats recorded (without mirrors).
- `mirror_median_ci95` is a 95% bootstrap confidence interval for the median (2,000 resamples of packages, seed 29). It is NOT the range where 95% of packages fall; for that read p25 and p75 (middle half) and max.
- Values in `summary.json` are stored to 5 decimals (median mirror share 0.00547 = 0.547%, shown as 0.55%). An earlier 4-decimal file (0.0055) caused a double rounding to 0.6%.

## What this cannot tell you
- It cannot tell people from machines. Linux share is 97% at the median, which fits servers and CI, but a Linux laptop looks the same.
- It cannot tell why a day was large (launch, retry loop, bot, a big company's install). It only flags the day.
- Top-15,000 packages only. Packages below rank 15,000 may behave differently (not tested).
- Descriptive: n is about 50 per tier.

## Where each number lives
| What | File / key |
|---|---|
| 196 packages, window | `results/summary.json` -> `n_packages`, `window` |
| Median, quartiles, max mirror share | `tiers.all.mirror_share`; per tier `tiers[<tier>].mirror_share` |
| Pooled mirror share | `tiers[*].pooled_mirror_share` |
| Packages above 1%, 5%, 10% mirror share | `tiers[*].mirror_over_1pct`, `_5pct`, `_10pct` |
| Day extra and comparison with mirrors | `tiers.all.day_extra`, `day_extra_over_1pct`, `_5pct`, `day_extra_beats_mirror` |
| Spike counts and ratios | `tiers[*].spike_over_5x`, `spike_over_10x`, `spike_ratio`, `top_day_share` |
| Linux share | `tiers[*].linux_share`, `linux_over_90pct` |
| Reader tool output | `results/try_it_output.txt` |

## Live data drifts
The API is live and rolls forward one day at a time. The article uses the raw files saved on 2026-12-03. `try_it.py` re-run later shows the window moved.
