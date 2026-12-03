# D31: what the month's checks say about getting noticed

A wrap-up. It adds **no new data**. Every number in the post comes from the saved results of twelve earlier experiments
(D05 Show HN titles, D06 Dev.to reactions, D09 Dev.to reaction rank, D10 noise test, D11 Hacker News posting hour,
D12 Hugging Face daily papers, D16 thumbnail test, D18 streak log, D19 post length, D20 Medium links on Hacker News,
D22 Devpost winners, D23 comment log). Aggregates only: no usernames, no URLs of individuals, no post text.

| File | What it does |
|---|---|
| `check_claims.py` | Re-derives all 36 claims in the post from the sibling experiments' `results/` files and, if given the articles folder, checks that the numbers sit in the post text. Prints `OK` or `BAD` per claim. |
| `where_am_i.py` | The reader's script from the post: type a Dev.to reaction count or a Show HN point count and see which bar it cleared. Standard library only, offline. |
| `results/check_output.txt` | Output of the last `check_claims.py` run. |
| `results/summary.json` | Claim count and problem count. |
| `results/where_am_i_output.txt` | Output of five runs of `where_am_i.py`. |

## Run it

```
python3 -I check_claims.py            # needs the sibling folders D05, D06, D09, D10, D11, D12, D16, D18, D19, D20, D22, D23
python3 -I where_am_i.py devto 3
python3 -I where_am_i.py showhn 12
python3 -I where_am_i.py devto 0
```

## Limits

- The counts inside `where_am_i.py` are copied from D09 (Dev.to, 16,749 posts in 8 tags, at least 14 days old) and D05 (6,842 Show HN posts, at least 14 days old). They describe those samples, not all of Dev.to or Hacker News.
- `check_claims.py` proves the post matches the earlier results. It does not re-fetch any data.
