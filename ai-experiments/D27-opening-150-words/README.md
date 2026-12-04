# D27: what do popular Dev.to #ai posts do in their first 150 words?

Run date: 2026-12-03. Everything below is MEASURED from Dev.to's public API (no key, no login). Python 3.8+, standard library only, plus curl.
Why Dev.to: the planned source (the 48 most-clapped Medium AI posts) cannot be fetched without a login, so this uses the nearest public data.

## Question
Do posts that got many reactions open differently from a typical post? Ten simple checks on the first 150 words: question, digit in first sentence, I/My start, you/your, "In this post" opener, short first sentence, image, code, heading, link.

## Data
- Typical: 200 random English #ai posts published 8 to 19 Nov 2026 (pool 10,094; all at least 14 days old on 3 Dec), whatever their reactions. Median reactions 0.
- Popular: from Dev.to's top-of-the-year #ai feed, English posts published 1 Jan to 31 Oct 2026. 25 to 99 reactions: 150 random of 491. 100 or more: all 90.
- 440 bodies fetched; 6 had under 150 words and were dropped (typical 4, 25-99 2). Kept: typical 196, 25-99 148, 100+ 90. Popular = 25-99 plus 100+ = 238.
- Dev.to refuses feed offsets past 30,000 rows without a key, so the newest-first #ai feed reaches back to about 6 Nov; that is why "typical" is a 12-day window.
- `raw/` holds titles, usernames and post text: local only, git-ignored. `results/` holds aggregates only.

## Run (clean folder, about 25 min)
```
python3 -I fetch_feed.py raw            # 19 pages of 1,000 posts, 3 s apart
python3 -I fetch_top.py raw             # top-of-year feed, 1 page
python3 -I fetch_bodies.py raw          # 440 post bodies, 1 s apart (about 9 min)
python3 -I analyze.py raw results       # results/summary.json (every number in the post)
python3 -I fetch_holdout.py raw         # 300 more bodies, non-overlapping, seed 28
python3 -I holdout.py raw results       # results/holdout_summary.json
python3 -I check_tool_matches.py raw    # does the 32-line reader tool agree with measure.py?
python3 -I opening_check.py demo_post.md   # the tool in the post, on a synthetic draft
```
A re-fetch moves the feeds and gives a different random draw, so numbers will move a little.

## Definitions (measure.py)
- Opening: blocks of the post in order (blank-line blocks; a fenced code block is one block) until 150 prose words are counted. Headings, pure image lines and code are not counted as words. Front matter and `{% %}` embeds are removed.
- Question: a "?" inside those 150 words. Digit / short / I-start: judged on the first sentence (first prose block that is not a heading or an image, cut at the first . ? !). Short = 15 words or fewer. I-start = starts with I, I'm, I've, I'd or My. You = you, your, you're, you'll in the 150 words. Announces = first sentence starts In this post/article/tutorial/guide, This post..., Welcome, Hello, Hi, Hey, Today we/I, Let's. Heading, image, code, link: present in a block inside the opening.
- Heading position (round 3): `heading_first_block` = the first block of the opening is a heading; `heading_later` = a heading is in the opening but not first; `no_heading` = none. The three add to 100 per group. Typical 18.9 / 56.1 / 25.0, popular 5.9 / 48.3 / 45.8 (summary.json -> `heading_position`). The 75% vs 54% heading gap is the `no_heading` gap: +20.8 (95% range 12.1 to 29.5).
- Reader tool: headings, image-only lines and code are not counted as words (same as measure.py). Agreement with measure.py over 440 posts: 440 / 439 / 436 / 440 / 440.
- Difference: share of popular minus share of typical, in percentage points. 95% range: 2,000 bootstrap resamples (seed 27).
- Challenge post: body starts (first 600 characters) with a "submission for" line; Dev.to challenge posts. 18 of 238 popular, 0 of 196 typical.

## What this cannot tell you
- Descriptive only. A question may be a sign of a chatty writer, not the cause of reactions.
- Popular posts are picked by Dev.to's own ranking and span Jan to Oct; typical posts are 8 to 19 Nov. Dev.to only, no Medium data.
- Ten checks were looked at; the holdout re-checks five of them. The 100+ group was used in full, so it has no holdout.

## Where each number lives
| What | File / key |
|---|---|
| n per group, pools, medians | `results/summary.json` -> `n_kept`, `pools`, `median_reactions` |
| Share per group, gap, 95% range | `summary.json` -> `features[name].share`, `.diff_popular_minus_typical`, `.ci95` |
| Gap without challenge posts | `summary.json` -> `features[name].diff_without_challenge_posts`, `.ci95_without_challenge_posts`, `challenge_posts` |
| First-sentence length | `summary.json` -> `first_sentence_words_median` |
| Holdout | `results/holdout_summary.json`, `results/holdout_output.txt` |
| Tool agrees with counter | `results/check_tool_matches_output.txt` |
| Heading position | `summary.json` -> `heading_position[name].share`, `.diff_popular_minus_typical`, `.ci95` |
| Reader tool run | `results/opening_check_output.txt` |
