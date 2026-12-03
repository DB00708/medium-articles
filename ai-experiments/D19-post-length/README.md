# D19-post-length: how long are Dev.to posts that get reactions?

Question: how many words and how long a paragraph do Dev.to posts with many reactions have, against a typical new post?
Data: Dev.to's public API (no key, no login), read on 3 Dec 2026. Python 3.8+, standard library only (plus curl).

## Result in one line
748 posts, five groups of about 150 (random, seed 19). Median words: new posts 713; 3 to 9 reactions 934; 10 to 24 1,085; 25 to 99 1,004; 100 or more 1,110.
Median paragraph: 34.5 words for new posts, 24 to 26.5 for the four groups with reactions. Gap 100+ minus new, 95% range: +242 to +636 words; 100+ minus 3 to 9: -4 to +426.
These are associations, not causes. Numbers: `results/summary.json`.

## Run
```
python3 -I fetch.py raw                       # about 20 min: 31 + 5 feed pages (3 s apart), then 750 post bodies (1 s apart)
python3 -I analyze.py raw results             # writes results/summary.json (aggregates only)
python3 -I count_my_post.py demo_post.md      # the 5-line counter from the post
python3 -I try_it.py demo_post.md             # your file against every row of the table
```
A re-fetch draws a different random sample of posts and a different "new" slice, so numbers will move a little.

## Files
- `fetch.py`: saves feeds and post bodies to `raw/` (git-ignored; holds titles, usernames and post text).
- `measure.py`: the counting rules shared by `analyze.py` and `try_it.py`.
- `analyze.py`: reads `raw/bodies.json`, prints and saves aggregates only. No title, username or URL is read or written.
- `try_it.py`, `count_my_post.py`: reader tools. `demo_post.md` is synthetic filler text, not a real post.
- `results/summary.json`: every number in the post. `results/analyze_output.txt`: its console output. `results/try_it_output.txt`, `results/count_my_post_output.txt`: tool runs on the demo file. `results/fetch_log.txt`: rows fetched.

## Method
1. Feeds: `/api/articles?top=365` pages 1-31 (31,000 posts, Dev.to's own ranking) and `/api/articles/latest` pages 1-5 (5,000 newest posts, 2 Dec 22:37 to 3 Dec 14:16 UTC).
2. Keep English posts. Reaction groups use feed posts published 1 Jan to 31 Oct 2026 (at least 33 days old). Draw 150 at random per group (3-9, 10-24, 25-99, 100+; the 100+ pool is 267). The "new" group is 150 drawn from the 4,459 English posts in the newest 5,000.
3. Fetch each body (`/api/articles/{id}`). Words = all prose after removing fenced code, embed tags, html, image links and URLs (link text is kept). Paragraph = blank-line block that is not a heading, list, quote or table.
4. Median per group; 95% ranges by bootstrap (2,000 resamples, seed 19). Posts under 20 words are dropped (2 of 750).
