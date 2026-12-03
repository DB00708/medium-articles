# D20: do Medium links do worse on Hacker News than other links?

Question: do links to Medium articles reach 10+ points on Hacker News as often as links to other sites?

Data: public HN Algolia API, no key, no login. 311,976 stories that carry a web address, created 1 Jan to 18 Nov 2026 UTC, fetched 3 Dec 2026 (every story at least 14 days old). Kept per story: time, points, comments, a Show HN flag and the host part of the link. No titles, no authors, no full addresses, no ids. Ask HN and text posts (14,976) are dropped because they have no link.

## Run it (Python 3.9+, standard library plus curl; `pillow` and `matplotlib` only for the images)

```
python3 -I fetch_stories.py 2026-01-01 2026-11-19 raw_local/stories_raw.csv   # about 3 minutes
python3 -I check_complete.py 2026-01-01 2026-11-19                            # API count vs stories seen
python3 -I analyze_study.py raw_local/stories_raw.csv results                 # every number in the post
python3 -I hn_domain_check.py medium.com 180                                  # the reader tool; swap in your domain
```

## Definitions
- Medium link: host is `medium.com` or ends in `.medium.com`. Medium articles on a custom domain cannot be seen from the link and count as "other".
- Other blogging platforms (14): substack.com, github.io, wordpress.com, blogspot.com, bearblog.dev, ghost.io, dev.to, write.as, mataroa.blog, tumblr.com, hashnode.dev, notion.site, livejournal.com, micro.blog (host or subdomain of).
- Small sites: a host with 5 or fewer linked stories in the window (Medium excluded).
- Outcome: share of stories with 10+ points (the median linked story gets 3). Ranges are 95% Wilson intervals.

## Files
- `results/summary.txt`: every number in the post. `groups.csv`, `yardsticks.csv`, `by_30day_block.csv`, `by_address.csv`, `split_halves.csv`, `hosts_200plus.csv`: chart inputs.
- `results/completeness_check.txt` and `fetch_log.txt`: 326,952 stories seen = 326,952 hits the API reports (summed over 322 one-day slices); 14,976 have no link; 311,976 kept.
- `results/tool_output_medium.txt`: one run of the reader tool for medium.com. The all-stories count drifts by a few between runs.
- `raw_local/` is not published (host, time and points per story; publish aggregates only).

## Cannot know
Whether HN ranks Medium lower, or Medium links are different posts by different people. Removed and flagged stories are missing from the API.
