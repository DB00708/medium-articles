# D13-wikipedia-most-read: how long do pages stay in Wikipedia's monthly top 1,000?

Question: of the pages that reach English Wikipedia's monthly top 1,000 in 2025, how many are there for one month only, and how many stay all year?
Answer (measured): 3,041 of 5,105 pages (59.6%) were listed in one month only. 157 (3.1%) were listed in all 12.

All data is public and needs no key or login (Wikimedia pageviews REST API). Python 3 standard library plus `curl`.

## Run (from this folder, about 4 minutes)
```
python3 -I fetch_top.py        # 12 calls: raw/top-2025-MM.json   (skips files that exist)
python3 -I analyse.py          # results/summary.json, months_present.csv, example_superman.json
python3 -I fetch_sample.py     # 60 calls: raw/sample/*.json (30 one-month pages, 30 all-year pages, random.seed(13))
python3 -I check_sample.py     # results/sample_check.json
python3 -I edge_check.py       # results/edge_check.json (Jan/Dec edge: 642 once-listed pages; 2,399 of 5,105 = 47% without them)
python3 -I check_topic.py "Superman_(2025_film)"    # the reader tool shown in the post
```
`python3 -I analyse.py` and `check_sample.py` work offline from the saved `raw/` files. The Wikimedia API answers HTTP 429 if you call too fast; the scripts wait and retry.

## Files
- `common.py`: page filter (drops Main_Page, Special:, Wikipedia:, File:, Portal:, Help:, Category:, Template:, Talk:, User:, Draft:) and the curl fetch helper.
- `raw/top-2025-MM.json`: the 12 monthly lists as the API returned them (1,000 rows each). `raw/sample/`: monthly human views of 60 sampled pages.
- `results/summary.json`: the counts used in the post. `results/sample_check.json`: the 30 + 30 sample check. `results/check_topic_demo.txt`: output of the reader tool.
- Charts and cover: `articles-v3/img/D13/` (`make_charts_v7.py`, `make_thumb_v10.py`).

## What was NOT measured
- The Jan/Dec edge: Dec 2024 and Jan 2026 were not downloaded. 642 of the 3,041 once-listed pages were listed only in Jan or Dec; without them 2,399 of 5,105 (47%): the true share is between 47% and 59.6%.
- Pages ranked 1,001 or lower. A page listed once could have been at rank 1,001 in other months. The 30-page sample check covers this partly.
- Disguised automated traffic: the lists already count only views flagged as people (390 of 390 sampled page-months equal the `agent=user` numbers), but nobody can rule out bots that look like browsers.
- Anything outside English Wikipedia, or any year but 2025. Readers of an encyclopedia are not readers of Medium.
- Causes. The data shows a pattern, not why a page spiked.
- 177 of 12,000 list rows were dropped as non-articles (front page, search, project pages).
