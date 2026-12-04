# D30-popularity-toolkit: which of the month's 16 checks do you run first?

A wrap-up built only from the 16 posts published 5 to 23 Dec 2026 (D05, D06, D09 to D13, B14 as 14 Dec, D16 to D23). No new fetch of public data is needed for the claims; the only new measurements are the run times of the five checks.

## Files
- `quotes.json`: every number the post quotes, as an exact snippet of its source post in `articles-v3/`.
- `verify_quotes.py`: checks each snippet appears word for word in its post (`results/quotes_verified.json`, `results/verify_output.txt`).
- `menu.json`: the 16 checks (question, platform, script, post date); `order` 1 to 5 marks the five picked.
- `time_checks.py`: runs the five scripts from their own experiment folders in a clean temp folder and times them (`results/timings.json`, `results/out_<key>.txt`, `results/time_checks_output.txt`). Needs network for `rank.py` and `check_topic.py`, Pillow for `thumb_test.py`.
- `first_check.py`: the 30-line script in the post. Standard library only. Outputs of four runs (including the under-14-days case the article only mentions) in `results/first_check_output.txt`.
- `verify_article_blocks.py`: extracts every code block from the article, runs it and compares the pasted output (`results/verify_blocks_output.txt`).
- `results/summary.json`: counts and timings the post uses (8.11 s in total on 3 Dec 2026; 7.04 s of that is `rank.py` downloading Dev.to posts).

## Run
```
python3 -I verify_quotes.py
python3 -I time_checks.py
python3 -I first_check.py --platform devto --age 20 --per-group 8
python3 -I verify_article_blocks.py
```
Images: `articles-v3/img/D30/make_thumb.py`, `make_charts.py` (read `menu.json`, `quotes.json`, `results/out_cover.txt`).

## Not measured
Whether the order of the five finds problems faster than another order (it is my judgement). Anything about causes. `rank.py` and `check_topic.py` read live public data and can drift. The thresholds in `first_check.py` (14 days, 8 posts a group) come from the posts, not new findings.
