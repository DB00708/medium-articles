# D26: What do the most-voted Kaggle datasets have in common?

Run date: 2026-12-03. Everything below is MEASURED from Kaggle's public dataset list (the same list the website uses). No login, no key.

## Question
Which public facts about a Kaggle dataset go with being in the 1,000 most-voted: license, file size, usability score, subtitle, tags, or the number of notebooks built on it?

## Data
- Source: `https://www.kaggle.com/api/v1/datasets/list?sortBy=votes&pageSize=20&page=N` (the list stops at page 500, so 10,000 rows are reachable) and the same call with `sortBy=published` (newest 10,000).
- Fetched 2026-12-03. The votes list has 9,967 unique datasets (the list repeats a few rows while it is paged; repeats are dropped). The newest list has 9,994 unique datasets, last updated 22 Nov to 3 Dec 2026.
- Raw rows stay in `data/` (local, not published, git-ignored). `results/` holds aggregates only: no titles, ids, owners or URLs.

## Run (clean folder, about 10 minutes because of 1,000 polite calls)
```
python3 -I fetch.py votes published   # needs curl; writes data/votes.jsonl and data/published.jsonl
python3 -I analyze.py                 # writes results/summary.json
python3 -I try_it.py                  # reader check, 10 calls, about 10 seconds
```
`make_charts.py` and `make_thumb.py` (in `articles-v3/img/D26/`) need pillow and read `results/summary.json` only.

## Definitions
- Top group: ranks 1 to 1,000 by votes (at least 243 votes). Low group: the last 1,000 of the 9,967 unique datasets the list can reach (43 to 46 votes). The low group is not "typical": it is still above most datasets.
- Notebooks: `kernelCount`, the number of public notebooks Kaggle lists on the dataset page. It includes notebooks the owner wrote.
- Usability: `usabilityRating` (Kaggle's own 0 to 1 score). Subtitle and tags: present or not. CC0: `licenseName` is "CC0: Public Domain". Under 1 MB: `totalBytes`.
- Age bands: the dataset id grows with time, so ids under 1M, 1M to 3M and 3M or more are used as an age proxy. Last updated is the year of `lastUpdated`.
- 95% range for the gap in median notebooks: 2,000 bootstrap resamples of datasets (seed 7).

## What this cannot tell you
- Descriptive only. Votes and notebooks both measure interest and probably feed each other. The data cannot say which came first.
- Only datasets in the two lists. Private datasets, and datasets below rank 10,000 by votes, are not in the data.
- One list, one day. I did not read what the datasets are about.

## Where each number lives
| What | File / key |
|---|---|
| Counts, votes cut-offs, top-1,000 share of votes | `results/summary.json` -> `n_listed_unique`, `votes_rank_1000`, `top_share_of_listed_votes` |
| Medians (notebooks, downloads, bytes) | `summary.json` -> `median` |
| Shares for six features | `summary.json` -> `share` |
| Same-age check | `summary.json` -> `bands` |
| Age of the top 1,000 | `summary.json` -> `last_updated_2021_or_earlier`, `last_updated_by_year_top` |
| 95% range | `summary.json` -> `ci95_median_notebooks_gap` |
| Newest 9,994 datasets | `summary.json` -> `newest` |
| Reader script output | `results/try_it_output.txt` |
