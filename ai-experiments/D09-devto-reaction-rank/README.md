# D09-devto-reaction-rank: where does my Dev.to post rank?

`rank.py` (the script in the post) takes a Dev.to tag and your reaction count. It downloads the newest posts with that tag from the public Dev.to API (no key, no login), keeps those at least 14 days old, and prints the median, the 90th and 99th place, the share with zero reactions, and how many posts got at least as many reactions as you. Standard library only, Python 3 (macOS tested).

## Run (any empty folder)
```
python3 -I rank.py python 20        # tag, your reactions
```
Measured from a clean folder on 3 Dec 2026: #rust 7 s, #python 20 s, #webdev 54 s (results/clean_dir_test*.txt, results/rank_python_5.txt). #ai 74 s (20 pages of 1,000 rows; results/clean_dir_test_ai.txt). Tested on macOS with Python 3 only; Windows and older Pythons are untested. If Dev.to answers HTTP 429 ("Retry later") the script waits and tries again. On macOS python.org Python, urllib fails with CERTIFICATE_VERIFY_FAILED; the script then uses curl.

## Files
- `rank.py`: the tool in the post (one tag).
- `reaction_rank.py`: the same logic for several tags at once, with a page cache (`--cache cache`), a repeatable date (`--as-of 2026-12-03`) and a CSV (`--csv`). This produced the study.
- `crosscheck.py`: picks 15 posts with 1+ reactions from `cache/` (seed 9) and compares their saved count with Dev.to's single-post endpoint (`results/extra_checks.txt`; needs network).
- `aggregates.py`: reads `cache/` offline and prints the numbers in the post (`results/aggregates.txt`, `results/aggregates.json`, `results/pooled_bins.csv`). Run `python3 -I aggregates.py cache` in this folder.
- `cache/`: 70,000 rows kept as numbers only (post id, publish time, reaction count, comment count, reading time). No titles, no names, no links. The full pages with usernames and URLs stay private in `data-private/D09-raw-full/` and are not published.
- `results/study_run_20.txt`, `results/tag_summary_20.csv`: per-tag output for 20 reactions, as of 2026-12-03.
- `results/extra_checks.txt`: unique-post count and the 15-post cross-check against the single-article endpoint (15 of 15 counts equal).

## Study
Tags: python, javascript, webdev, ai, beginners, rust, career, opensource. Per tag, the newest 2,170 to 2,700 posts that were at least 14 days old on 3 Dec 2026 (16,749 distinct posts; a post with two of these tags is counted once in pooled numbers and once per tag in tag numbers).

## Not measured
Audience size, author age, spam or bot posts (not filtered), why a post got its reactions, other platforms (a Dev.to reaction is not a Medium clap), posts deleted before 3 Dec, other tags. #rust covers 4 months of posts and #webdev 5 days, because the API is newest-first and tags differ in volume.
