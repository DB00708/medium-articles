# D11: does the hour you post a Show HN go with more points?

Question: do Show HN posts made at some hours of the day reach 10+ points more often than posts made at other hours?

Data: public HN Algolia API, no key, no login. 44,607 Show HN posts created 1 Jan to 18 Nov 2026 UTC, fetched 3 Dec 2026 (every post at least 14 days old). Only three numbers per post are kept: time, points, comments. No titles, no authors, no links.

## Run it (standard library only, Python 3.9+)

```
python3 -I hn_hour_check.py 5.5          # your own clock; 5.5 = hours from UTC; takes about 20 s
python3 -I fetch_showhn.py 2026-01-01 2026-11-19 raw_local/showhn_raw.csv    # the study data, about 30 s
python3 -I analyze_study.py raw_local/showhn_raw.csv results                 # every number in the post
python3 -I check_complete.py 2026-01-01 2026-11-19 raw_local/showhn_raw.csv  # API count vs rows kept
```

If Python HTTPS fails on macOS with CERTIFICATE_VERIFY_FAILED, the scripts fall back to curl by themselves.

## Files
- `hn_hour_check.py`: the reader tool (the code block in the post). Last 180 days, hours in your time zone, shuffle test.
- `fetch_showhn.py`, `analyze_study.py`, `check_complete.py`: the study.
- `results/summary.txt`: all numbers in the post. `by_hour.csv`, `by_weekday.csv`, `out_of_sample.csv`, `split_halves.csv`: chart inputs.
- `results/completeness_check.txt`: 44,607 rows kept = 44,607 hits reported by the API, in 161 two-day slices.
- `results/tool_output_ist.txt`: one run of the reader tool on 3 Dec at UTC+5.5, India time (window differs from the study, so numbers differ).
- `raw_local/` is not published (timestamps and points only, but publish aggregates).

## Cannot know
Whether moving a post to another hour changes its points. Hour goes with who posts and who is awake. Removed and flagged posts are missing from the API.
