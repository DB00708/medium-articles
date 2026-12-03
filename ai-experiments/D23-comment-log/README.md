# D23: Comparing LinkedIn comment styles? Twenty each is too few to tell

Run date: 2026-12-03. Everything here is SYNTHETIC: made-up comments from a stated model. No public data, no real person, no username, no comment text, nothing about any real account.

## Question
You log your comments (impressions, reactions, replies) and try two styles. How wide is the range around "reactions per 1,000 impressions"? How often do N comments per style show a real gap?

## Files
- `comment_log.py`: the tool. Standard library only, no internet. Reads `date,label,impressions,reactions,replies`. Prints the pooled rate with a 95% bootstrap range, per-comment spread, the rate per label and, for two labels, the gap with its range and a verdict.
- `make_demo_log.py`: writes `demo_log.csv` (40 made-up comments, seed 23: 20 labelled `question` with true rate 12 per 1,000, 20 labelled `fact` with true rate 20).
- `simulate.py`: the simulation (seeded, 400 runs per cell, 400 bootstrap resamples per run). Writes `results/simulation.json`. About 20 seconds.
- `try_it.py`: the 7-line script shown in the post. Output in `results/try_it_output.txt`.
- `results/`: `demo_output.txt` (tool run), `simulation.json`, `simulation_output.txt`, `try_it_output.txt`.

## Run (clean folder)
```
python3 -I make_demo_log.py
python3 -I comment_log.py demo_log.csv
python3 -I simulate.py
python3 -I try_it.py
```
Your own log: a CSV with the header `date,label,impressions,reactions,replies`. No names, no comment text.

## Definitions
- Pooled rate: 1,000 x total reactions / total impressions over the comments in the group (not the average of per-comment rates).
- 95% range: bootstrap. Resample the comments with replacement 2,000 times, recompute, keep the middle 95%.
- "Saw the gap" in the simulation: the 95% range of (style A rate minus style B rate) does not contain zero.

## The simulation model (made up; change it in `simulate.py`, MODEL)
- Impressions per comment: lognormal, median 250, sigma 1.0 (mean about 412).
- Each comment has its own luck: true rate = style rate x Gamma(shape 2, mean 1). Some comments land, most do not.
- Reactions ~ Poisson(rate x impressions / 1,000). Replies ~ Poisson(0.1 x reactions).
- Real gap: style rates 12 and 20 per 1,000. No gap: 16 and 16. Sizes: 10, 20, 40, 80, 160 comments per style.

## What this cannot tell you
- The numbers say how a noisy count behaves under this model. Your own impressions and luck may be wilder or calmer, and real comments cluster by post, day and topic.
- The tool does not know why a comment did well. A range that holds zero means "keep logging", not "no difference".
- The false-alarm rate in the simulation is 7% to 9%, a little above the 5% a 95% range promises.

## Where each number lives
| Number | File and key |
|---|---|
| 42% at 20 per style (29, 60, 86, 96 at 10, 40, 80, 160) | `results/simulation.json` -> `cells[]` (truth `gap`) `share_calling_a_clear_gap` |
| 7% to 9% false alarms | same, truth `no_gap` |
| about 8,200 impressions at 20 per style; about 33,000 at 80 | same, `impressions_per_style_expected` |
| 0 to 36, middle 13, 17% with 0 reactions | `results/simulation.json` -> `single_comment_rate_per_1000_true16` (`p10`, `p90`, `p50`, `share_zero`) |
| Demo: 40 comments, 19,681 impressions, 16.2 (12.1 to 20.3); fact 19.2, question 12.8; gap +6.4 (-1.9 to +13.5) | `results/demo_output.txt` |
| try_it: 16.2, 12.1 to 20.3 | `results/try_it_output.txt` |
