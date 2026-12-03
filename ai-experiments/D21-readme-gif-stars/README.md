# D21: Does a README GIF or a short name go with more GitHub stars?

Run date: 2026-12-03. MEASURED from the public GitHub API (read only, via the authenticated `gh` CLI; the search API needs a login to be fast enough, the data is public).

## Question
Among public AI repos, do the ones with a GIF in the README, or a short name, have more stars?

## Data
- Search: `topic:llm`, created Jun 2025 to Mar 2026 (10 months), 20+ stars, not a fork, not archived, name not starting with `awesome`.
- Per month: the 100 most recently updated repos from the search, then 20 drawn at random (seed 21). 200 repos, all 200 had a README.
- Stars as of 2026-12-03. Raw answers (names, README text) stay in `data/` (local, git-ignored). `results/` holds aggregates only: no repo names, no URLs.

## Run
```
python3 -I fetch.py      # needs the gh CLI logged in (gh auth login); about 3 minutes
python3 -I analyze.py    # writes results/summary.json
python3 -I try_it.py     # the reader's 100-repo check; needs only Python and curl
```

## Definitions
- GIF: the README text contains `.gif` (case-insensitive). `gifimg` (a `.gif` inside a markdown image or an img tag) gives the same 37 repos.
- Video: `<video`, `.mp4`, `.webm`, a GitHub user-attachments link, or a YouTube link.
- Short name: repo name of 8 characters or fewer (the median name is 9).
- Median gap: median stars with the feature minus without. 95% range from 2,000 bootstrap resamples (seed 7).
- Within-month gap: the same gap inside each creation month, months with at least 3 repos on each side.

## What this cannot tell you
- Descriptive only. A repo that is already popular may add a GIF, and a demo-friendly app may get both a GIF and stars.
- Sample: repos tagged `llm` that were recently updated. Repos with under 20 stars are not in it.
