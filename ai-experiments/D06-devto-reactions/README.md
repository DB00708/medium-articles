# D06-devto-reactions: which Dev.to posts get a reaction?

Question: of Dev.to posts that are at least 3 days old, how many get one reaction or more, and do reading time and tags go with it?
Data: Dev.to's public API (`/api/articles/latest`), no key, no login. Read on 3 Dec 2026. Python 3.8+, standard library only.

## Result in one line
9,994 posts published 28-30 Nov 2026: 10.4% got 1+ reaction. After setting aside bulk posters (10+ posts in the 43-hour window) and untagged posts (6,463 posts, 13.6%):
13+ minute posts 21.2% vs 0-2 minute posts 10.0%; all five AI tags in the top 8 of 23 tags (agents 23.8%, seo 6.5%); long AI posts 24.0% vs short posts with other tags 7.8%.
These are associations in one 43-hour slice, not causes. Numbers: `results/summary.txt` and the CSVs.

## Run
```
python3 -I tag_baseline.py python 6 3     # your tag, then (optional) your post's minutes and reactions. About 20 s.
python3 -I fetch.py raw 1 31              # re-fetch the feed (pages 1..31, 1,000 posts each, 3 s apart). Dev.to stops serving the feed after about 31,000 posts.
python3 -I analyze.py raw results         # rebuild every CSV and summary.txt
```
Run from any folder that holds the script. If Python's HTTPS fails on your Mac, both fetchers fall back to curl.
A re-fetch gives a different 43-hour slice, so your numbers will differ a little. That is a fair replication, not a bug.

## Files
- `fetch.py`: saves pages to `raw/` (not published: 67 MB, holds usernames and titles).
- `analyze.py`: reads `raw/`, writes aggregates only (no username, title or post URL ever printed or saved).
- `tag_baseline.py`: the reader tool in the post. Bulk posters there = authors with 10+ posts in that tag's pulled slice.
- `results/summary.txt`: every number in the post. `age_check.csv`, `by_author_volume.csv`, `by_reading_time_all.csv`, `by_reading_time_clean.csv`, `by_tag_clean.csv` (23 tags with 150+ posts, with 95% Wilson ranges), `joint_tag_length.csv`.
- `results/fetch_log.txt`: HTTP 200 for pages 1-31, HTTP 401 for page 32 (the cap).
- `results/tag_baseline_demo_python.txt`: output of `tag_baseline.py python 6 3` run from an empty folder with `python3 -I`.
- Charts: `articles-v3/img/make_charts_v7_D06.py`; cover: `articles-v3/img/make_thumb_v7_D06.py`.

## Method
1. Keep posts at least 72 hours older than the newest post fetched (reactions per post stop climbing after day 1: `age_check.csv`).
2. Outcome: `public_reactions_count >= 1`. Also reported: 5+.
3. Bulk poster: an author with 10+ posts in the kept 43-hour window (`tag_baseline.py` uses 10+ in the slice it pulls instead). Clean set: not a bulk poster and at least one tag.
4. Groups: Dev.to's `reading_time_minutes`; each tag in `tag_list` (a post counts once per tag); "AI tag" = ai, llm, agents, mcp, machinelearning.
5. Ranges: Wilson 95% interval on the share.

## Not measured
Causes; reactions after day 3; other weeks; post quality, titles, author fame; other platforms. 90.6% of kept posts are English.
