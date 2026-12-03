# D22: What do winning hackathon projects show on their project page?

Run date: 2026-12-03. Everything is MEASURED from public Devpost pages (no login, no key, polite 0.4 to 0.5 s pause per request, robots.txt allows crawling).

## Question
The topic row asked: what do 30 winners show on the first screen against 30 that did not win? The public pages let me do it with 182 pairs instead of 30. "First screen" here means the gallery at the top of a project page: video, screenshots, tagline.

## Data
- `scan_hackathons.py`: the 540 most recently added ended hackathons from `devpost.com/api/hackathons`. Kept: winners announced, not invite-only, 300+ registered. 27 hackathons (autumn 2026).
- `fetch_galleries.py`: every project-gallery page of those 27 hackathons. 6,933 projects, 549 with the Winner badge.
- `fetch_projects.py`: for each hackathon, up to 8 random winners (seed 22) and the same number of random non-winners from the SAME hackathon. 26 hackathons had both groups. 182 winners and 182 others, each project page opened once.
- Raw rows stay in `data/` (local, git-ignored). `results/` holds aggregates only: no project names, usernames or URLs.

## Run (about 25 minutes, mostly pauses)
```
python3 -I scan_hackathons.py
python3 -I fetch_galleries.py
python3 -I fetch_projects.py
python3 -I analyze.py          # writes results/summary.json
python3 try_it.py https://hackutd-zeroday.devpost.com/project-gallery   # the reader snippet, about 1 minute
```
`make_charts.py` and `make_thumb.py` (in the article image folder) read `results/summary.json` only.

## Definitions
- Winner: the gallery card carries the Winner badge (any prize or sponsor track).
- Screenshots: gallery slides that are images (the video slide is not counted). Video: a gallery slide with an embedded player. Empty gallery: the page has no gallery block.
- Tagline: the line under the project title. Team size: people listed on the page.
- Team-size splits (1-2, 3, 4+ people) count 362 pages: 2 pages list no team size (`team_unknown` in the summary) and are left out of those rows only.
- Gap: share (or median) for winners minus others. 95% range: 2,000 bootstrap resamples of whole hackathons (seed 22).

## What this cannot tell you
- Pages were read on 3 Dec, after the awards. Winners may have polished their page after winning.
- Descriptive only. Judges may reward the project and the page together.
- 26 hackathons from one autumn, mostly student events with 300+ registrants. 5-or-more was chosen after seeing that the winners' median was 5; 1+, 3+ and 8+ are in `images_cut_check` and point the same way.
- Video and screenshot ranges overlap, so the data cannot say screenshots beat video outright.

## Where each number lives
| What | `results/summary.json` key |
|---|---|
| Sample sizes | `n_winners`, `n_non_winners`, `n_hackathons`, `pool` |
| Shares and gaps | `shares.*`, `ci95.*` |
| Medians | `medians.*` |
| Team-size splits | `video_by_team`, `five_plus_by_team`, `team_unknown` |
| Cut check, per-hackathon check | `images_cut_check`, `hackathons_images_median`, `hackathons_video_winners_ahead` |
| Reader snippet output | `results/try_it_output.txt` |
