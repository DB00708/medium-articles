# D25: How many GitHub stars does a new AI repo get?

Run date: 2026-12-03. MEASURED from the public GitHub search API (read only). `fetch.py` used the logged-in `gh` CLI for the rate limit (30 calls a minute); the same counts come from keyless curl (`USE_CURL=1`, 10 a minute, slower). `try_it.py` is keyless.

## Question
After 5 to 9 weeks, how many stars does a typical new public repo tagged `llm` (or `ai`) have?

## Data
- Search: `topic:<tag> created:<week> fork:false`, four weeks 1 to 28 Oct 2026, tags `llm` (20,360 repos) and `ai` (8,808 repos). Archived repos are included.
- For each week and tag: the total, then the count with `stars:>=N` for N in 1, 2, 3, 5, 10, 20, 50, 100, 200, 500, 1000. No sampling; `incomplete_results` was false for every call.
- `results/counts.json` holds counts only: no repo names, no URLs, no usernames.

## Run
```
python3 -I fetch.py      # about 8 minutes (2 tags x 4 weeks x 12 searches, 2.2 s apart)
python3 -I analyze.py    # writes results/summary.json, prints results/analyze_output.txt
python3 -I try_it.py llm 2026-10-01 2026-10-07 10     # the reader's check, keyless
```

## What this cannot tell you
- Counts, not causes. Many zero-star repos may be class projects or tests (a guess, not checked).
- Day-30 stars were not fetched (star history needs one call per page of stargazers per repo). Stars almost only go up, so day-30 was at most the counted value.
- Repos deleted or made private before 3 Dec are missing. Untagged repos are missing.
- Live search: a re-run drifts slightly (stars arrive, repos vanish). Run on 3 Dec 2026.
- Younger weeks had less time: share at 10+ stars by week was 4.6, 4.3, 3.6, 2.9% (llm).
