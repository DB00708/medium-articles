# D18: Are you really posting every day? A streak counter

Run date: 2026-12-03. The demo data is SYNTHETIC (a made-up writer, December 2026). No public data, no real person, nothing about our own accounts.

## Question
If you post "every day", does a log of your post dates agree? How long is your longest unbroken run, and does your timezone change it?

## Files
- `streak_log.py`: the tool. Standard library only, 50 lines, no internet. Reads one timestamp per line.
- `make_demo_log.py`: writes `demo_log.txt`, the synthetic log (31 posts, 26 days, five missed days, five double-post days, one post at 00:30 IST).
- `simulate.py`: seeded simulation (seed 18, 20,000 months of 31 days). Writes `results/simulation.json`.
- `results/`: `demo_ist.txt`, `demo_utc.txt`, `demo_pacific.txt` (tool output), `simulation_output.txt`, `simulation.json`, `demo_summary.json`.

## Run (clean folder, one second)
```
python3 -I make_demo_log.py
python3 -I streak_log.py demo_log.txt
python3 -I streak_log.py demo_log.txt --tz UTC --start 2026-12-01 --end 2026-12-31
python3 -I simulate.py
```

## Definitions
- Day with a post: a calendar date, in the chosen timezone, with at least one post. Two posts on one date count once.
- Streak: consecutive dates that each have a post. Longest streak: the longest such run inside the window.
- Window: first to last post date, unless `--start` and `--end` are given.
- Simulation: each of 31 days gets a post with probability p, independently. Real habits cluster (weekends, travel), so this is a rough guide.

## What this cannot tell you
- The demo log is made up on purpose: it shows how the tool behaves, not how people behave.
- The tool counts dates, not quality or reach.
- On Windows, `--tz` needs `pip install tzdata`. An empty file or an empty window exits with a message.
- Timestamps without an offset are used as written; with `--tz` only timestamps that carry an offset are converted.

## Where each number lives
| Number | File |
|---|---|
| 31 posts, 26 of 31 days, longest 9, current 3, missed days | `results/demo_ist.txt`, `results/demo_summary.json` |
| Longest 10 under UTC and Pacific | `results/demo_utc.txt`, `results/demo_pacific.txt` |
| Median longest run 31 / 12 / 7 / 5, share of months with a 7+ run | `results/simulation.json` -> `rows` |
| Every-weekday schedule: 23 days, longest 5 | `results/simulation.json` -> `weekday_schedule` |
