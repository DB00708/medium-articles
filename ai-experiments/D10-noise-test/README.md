# D10-noise-test: did your post win, or just get lucky?

`noise_test.py` takes two lists of numbers (views, claps, points: one per post) and says whether luck alone could make a gap that big.
It shuffles which post is in which group 20,000 times and counts how often the gap is as big as yours. Standard library only, offline, about 0.1 s.

## Run (one file, any folder)
```
python3 -I noise_test.py                                   # demo with MADE-UP numbers
python3 -I noise_test.py "41 12 30 55 9 27 33 18" "60 22 15 70 11 48 29 95"
python3 -I noise_test.py --mean "..." "..."                # averages instead of medians (default is the median)
```
Exact outputs: `results/demo_output.txt`, `results/clean_dir_test.txt` (run from an empty temp folder with only this file, `python3 -I`).

## The experiment behind the post (public data, no key, no login)
1. `fetch_public.py` asks the public HN Algolia search API for Show HN posts that were 14 to 75 days old on 3 Dec 2026 (19 Sep to 19 Nov), in 6-day slices (the API returns at most 1,000 hits per call). It keeps two numbers per post: time and points. No titles, names or links. 8,507 posts. If Python HTTPS fails on macOS (`CERTIFICATE_VERIFY_FAILED`) it falls back to `curl`.
2. `aa_experiment.py points.json results/aa_results.json` draws two groups at random from that one pool (so nothing differs between them), 400 times per group size (8, 16, 32, 64, 128), and records:
   - **eye**: share of draws where one group's average (or median) is 50%+ higher than the other's;
   - **false_alarm**: share where the noise test says "unlikely noise" (p < 0.05) for the same identical groups;
   - **caught_x1.5 / caught_x3**: share where the noise test catches a lift of +50% / x3 that was added to every post of group B.
   300 shuffles per test in the experiment (the tool itself uses 20,000).
3. The raw points are in `points.json` (time and points only, no titles, names or links), so you can re-run step 2 and get the same `results/aa_results.json` (seed 2026). Re-running step 1 later gives different numbers: the API window moves and points keep changing. `results/aa_results.json` holds the aggregates; `results/aa_run.log` is the console output.

## Numbers used in the post (all in `results/aa_results.json`, key `results.<group size>.<mean|median>.<field>`)
| claim | key | value |
|---|---|---|
| pool size | `pool_posts` | 8,507 |
| typical Show HN post / average / share with 10+ points | `pool_median`, `pool_mean`, `share_10_plus` | 2 / 7.7 / 7% |
| identical groups of 8, average 50%+ apart | `results.8.mean.eye` | 0.68 |
| same, groups of 128 | `results.128.mean.eye` | 0.5325 |
| same with medians, groups of 8 / 128 | `results.8.median.eye`, `results.128.median.eye` | 0.55 / 0.0425 |
| noise test false alarms (medians) | `results.*.median.false_alarm` | 0.75% to 1.75% |
| x3 lift caught (medians), 8 / 16 / 32 | `results.<n>.median.caught_x3` | 44% / 81% / 98% |
| +50% lift caught (medians), 8 to 128 | `results.<n>.median.caught_x1.5` | 10%, 21%, 17%, 14%, 29% |
| +50% lift missed (100 minus caught) | same key | 71% to 90% |

## Not measured
- Your own posts. Show HN points are not Medium views or claps; I did not test whether those are as top-heavy.
- Real changes to a post. The "lift" is every number in group B multiplied by 1.5 or 3, which is not what a better intro does.
- Why a gap exists. The test only asks if luck could make it.
- Each share comes from 400 draws, so it can be off by about 5 points either way. Show HN points are whole numbers (a typical post has 1 to 2), so the +50% line is bumpy.
