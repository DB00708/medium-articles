# D17: How long does AI launch buzz last? About 3 days on Wikipedia

Run date: 2026-12-03. Everything below is MEASURED from the public Wikimedia page-view API (no login, no key).

## Question
After an AI launch, how many days does the launch's English Wikipedia article stay at half its best day or higher?

## Data
- Source: `https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/<Article>/daily/<start>/<end>` (people only, bots excluded).
- 8 launch articles, chosen before fetching: Stable Diffusion, ChatGPT, GPT-4, Gemini, Sora, GPT-4o, DeepSeek, GPT-5. Window: 14 days before to 120 days after day 0.
- Day 0 (UTC): public release date from each article's infobox, except Sora (announcement, 15 Feb 2024) and DeepSeek (R1 launch, 20 Jan 2025).
- Article counts per day are public aggregates about topics, not people. `data/` holds the raw daily counts; `results/` holds aggregates.

## Run (about 30 seconds)
```
python3 -I fetch.py        # needs curl; writes data/<slug>.json
python3 -I analyze.py      # writes results/summary.json
python3 -I try_it.py "GPT-4.5" 2025-02-27 "GPT-4o" 2024-05-13 "GPT-5" 2025-08-07
```
Images: `articles-v3/img/D17/make_thumb.py`, `make_charts.py` (pillow; read `results/summary.json` only).

## Definitions
- Peak: the single day with the most views in days 0..120 (only days that have data).
- Spike: run of consecutive days around the peak with views >= 50% of the peak.
- Days after peak to half / quarter: first day after the peak with views <= 50% / 25% of the peak.
- Floor: median views on days 91 to 120, as % of the peak.
- Six "event" launches: GPT-4, Gemini, Sora, GPT-4o, DeepSeek, GPT-5. ChatGPT and Stable Diffusion are reported apart: their pages were redirects for the first 5 and 9 days, and their peak is not near launch (ChatGPT day 120, Stable Diffusion day 44).

## What this cannot tell you
- Eight launches, picked by me, all English Wikipedia. Wikipedia views are one signal of curiosity. They do not measure signups, revenue or news coverage.
- Day 0 is a UTC date, so a late-evening launch peaks on day 1.
- For ChatGPT and Stable Diffusion the launch days are missing (redirects), so a launch spike cannot be ruled out. Descriptive only; I did not test why they differ.

## Not used in the main result (tried after the main run, reported in the post)
Five more pages, rows in `results/extra_pages.txt` (day 0 = the date I chose, shown in the file): GPT-4.5 (clean page, quarter +14 days), OpenAI o3 (peak day 3, 6 days at half, quarter +26), OpenAI o1 (best day 32), Grok chatbot (best day 35), Llama language model (best day had 2 views).

## Where each number lives
| What | File / key |
|---|---|
| Peak day, views, spike run, days to half/quarter, first-7-day share, floor | `results/summary.json` -> `launches[slug]` |
| Median, ranges over the six | `summary.json` -> `event_launch_summary` |
| Curves for chart 3 and the cover | `summary.json` -> `pct_of_peak_by_day_after_peak`, `median_pct_of_peak_by_day_after_peak` |
| ChatGPT and Stable Diffusion weekly index | `summary.json` -> `weekly_slow_risers` |
| try_it output | `results/try_it_output.txt` |
| Five extra pages | `results/extra_pages.txt` |
