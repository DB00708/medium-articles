# D12: What goes with upvotes on Hugging Face daily papers?

Run date: 2026-12-03. Everything below is MEASURED from the public Hugging Face daily-papers API. No login, no key.

## Question
Papers on the daily papers page get upvotes. Which public facts about a paper go with more of them: team size, a code link, a project page, a lab or company page, a short title?

## Data
- Source: `https://huggingface.co/api/daily_papers?date=YYYY-MM-DD&limit=100&p=N` (one call per weekday; `p` pages past the 100-row cap; weekends return nothing).
- Papers listed 2026-09-01 to 2026-11-19 (58 weekdays). Fetched 2026-12-03, so every paper had at least 14 days to collect upvotes.
- 2,743 papers, no duplicates. Raw answers stay in `data/` (local, not published, git-ignored). `results/` holds aggregates only: no titles, ids, URLs or names.

## Run (clean folder, about 1 minute)
```
python3 -I fetch.py 2026-09-01 2026-11-19     # needs curl; writes data/raw_*.json
python3 -I analyze.py                          # writes results/summary.json
```
`make_charts.py` and `make_thumb.py` (in the article image folder) need pillow and read `results/summary.json` only.

## Definitions
- Upvotes: `paper.upvotes` at fetch time.
- Authors: length of `paper.authors`.
- Code link: `paper.githubRepo` present. Project page: `paper.projectPage` present. Lab or company page: `organization` present on the row.
- Short title: 75 characters or fewer (75 is the median).
- Median gap: median of group A minus median of group B. The 95% range comes from 2,000 bootstrap resamples of papers (seed 7).
- Day rank: share of the same day's papers with fewer upvotes (ties count half), so busy and quiet days compare fairly.

## What this cannot tell you
- Only papers that already reached the daily papers page. Papers that were never listed are not in the data.
- Descriptive only. Authors may upvote their own paper, so big teams may start with more votes. The data cannot separate that from real reader interest.
- One platform, one autumn, no text of the papers was read.

## Where each number lives
| What | File / key |
|---|---|
| Counts, median, mean, top-10% share | `results/summary.json` -> `overall`, `n_papers`, `n_days` |
| Team-size groups | `summary.json` -> `authors["1-3" ... "15+"]` |
| Code, project, lab page, title, weekday | `summary.json` -> `code_link`, `no_code_link`, `project_page`, `org_page`, `title_short`, `title_colon`, `by_weekday` |
| 95% ranges | `summary.json` -> `ci95_median_diff` |
| Code link inside each team size | `summary.json` -> `code_within_team_size` |
| Team size with and without a lab page | `summary.json` -> `team_within_org` |

## Try it
`python3 -I try_it.py` prints median upvotes for three team-size rows on weekdays you choose (default 23 to 26 Nov 2026, which are after the main sample and still young: 7 to 10 days old). Output saved in `results/try_it_output.txt`.

## Live data drifts a little
The API is live. A re-fetch minutes later changed one paper's project-page flag (1,576 vs 1,577 papers with a project page); no number in the article moved. The article uses the raw files saved on 2026-12-03.
