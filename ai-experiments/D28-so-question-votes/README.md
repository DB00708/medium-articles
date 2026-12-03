# D28: What goes with votes on Stack Overflow questions?

Run date: 2026-12-03. Everything below is MEASURED from the public Stack Exchange API. No login, no key.

## Question
Which facts about a question you can see on the page go with more votes: an image, a code block, title length, body length, a question mark in the title, number of tags?

## Data
- Source: `https://api.stackexchange.com/2.3/questions?site=stackoverflow&filter=withbody&sort=creation&order=asc&fromdate=..&todate=..&page=N` (100 per page, keyless; the script obeys the API's `backoff`).
- Questions created on 2024-06-03, 06-10, 06-17 and 06-24 (UTC): the first 800 of each day, 3,200 in all. Fetched 2026-12-03, so every question had over two years to collect votes.
- Raw answers stay in `data/` (local, git-ignored). `results/` holds aggregates only: no titles, ids, links or user names.

## Run (clean folder, about 5 minutes because of the API wait)
```
python3 -I fetch.py        # writes data/questions.json
python3 -I analyze.py      # writes results/summary.json
python3 -I try_it.py       # one-day check, prints two lines
```
`make_charts.py` and `make_thumb.py` (in the article image folder) read `results/summary.json` only.

## Definitions
- Score: `score` at fetch time (up-votes minus down-votes).
- Image: body HTML contains `<img`. Code block: body contains `<pre`. Body words: words left after code blocks and tags are removed.
- Title words: whitespace-split title. Question mark: title ends in `?`. Tags: number of tags.
- 3+ share: share of questions with score 3 or more. Gap = share of group A minus group B, in points. The 95% range comes from 2,000 bootstrap resamples (seed 7).

## What this cannot tell you
- Descriptive only. Image questions may be a different kind of question (screens, charts, error dialogs).
- A code block made no difference to reaching 3 votes (4.9 vs 4.3 in 100). For any vote above zero it was 38.2 vs 34.3 in 100, so the claim holds for 3+ votes only.
- Six comparisons were run; one cleared zero. Early-day questions only. Deleted questions are not in the data. One site, 4 days.

## Where each number lives
| What | File / key |
|---|---|
| Counts, median, mean, share >=1 / >=3 | `results/summary.json` -> `n`, `overall` |
| Score buckets | `score_buckets_pct` |
| Image, code, title, body, tags groups | `image`, `code`, `title_words`, `body_words`, `question_mark`, `tags` |
| Gaps and 95% ranges | `gap_3plus_pts` |
| Image inside code groups | `image_within_code` |
| Image by day | `image_by_day_pct_3plus` (no image, image) |
| One-day check | `results/try_it_output.txt` |
