# D05-showhn-number-titles: does a number in a Show HN title go with more points?

Public Hacker News search API (hn.algolia.com), no key, no login. Python 3 standard library only.

## Run (any clean folder, `python3 -I`)
```
python3 -I hn_number_check.py                       # 1,000 newest posts older than 14 days, 3 seconds, the block in the post
python3 -I fetch_showhn.py RAW_DIR                  # 8 calls, 6-day slices, writes slice_*.json (keep RAW_DIR private)
python3 -I showhn_titles.py RAW_DIR results         # all flags, intervals, buckets; writes aggregates only
python3 -I extra_checks.py results/features.csv     # thresholds, shuffle test, number kinds, AI split
```
`fetch_showhn.py` and `hn_number_check.py` fall back to `curl` when macOS Python lacks root certificates.
The window moves with the date, so a fresh fetch gives slightly different counts. The post uses the fetch of 3 Dec 2026 (2 Oct to 19 Nov 2026, 6,842 posts).

## Files
- `results/features.csv`: one row per post, features only (points, comments, hour, weekday, title length, 11 yes/no flags). No titles, no names, no links.
- `results/summary.txt`, `flag_table.csv`, `length_buckets.csv`, `time_blocks.csv`, `points_distribution.csv`: output of `showhn_titles.py`.
- `results/extra_checks.txt`: output of `extra_checks.py` (every percentage in the post comes from here or `summary.txt`).
- `results/clean_dir_test_hn_number_check.txt`: the 3-second block run from a clean temp folder.
- Charts and cover: `articles-v3/img/D05/make_charts_v7.py`, `make_thumb_v7.py`.

## Two intervals, on purpose
The gap between titles with and without a number has a 95% interval of 1.5 to 5.1 in `extra_checks.txt` (2,000 resamples, seed 11) and 1.6 to 5.1 in `summary.txt` and `flag_table.csv` (1,000 resamples, seed 7). Same data, same gap (+3.3), different random draws. The post uses the first. The post compares figures on their own (8.7%) with titles with no digit at all (6.2%); `flag_table.csv` compares them with every other title (6.6%).

## Not measured
Whether a number causes points; topic, product quality, who posted; sites other than Hacker News. A digit anywhere counts as a number ("GPT-5", "v2"). "Mentions AI" is a word list (AI, LLM, GPT, Claude, agent, OpenAI, Gemini, ChatGPT, RAG, MCP). The AI split was a second look, one of 11 features checked.
