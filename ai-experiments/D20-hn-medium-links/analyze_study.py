"""D20 study: do Medium links do worse on Hacker News than other links?
Input : raw_local/stories_raw.csv (created_at_i, points, num_comments, is_show, host), linked stories, 1 Jan to 18 Nov 2026 UTC, each >= 14 days old.
Output: results/*.csv and results/summary.txt.   Run: python3 -I analyze_study.py raw_local/stories_raw.csv results
Outcome = share of stories with 10+ points (the typical linked story gets 2) and 100+ points. Hours/days are UTC. Seeds are fixed.
Medium = host is medium.com or ends in .medium.com. Custom domains hosted on Medium cannot be seen from the link, so they sit in 'other'."""
import csv, math, random, statistics as st, sys
from collections import defaultdict
raw, out = sys.argv[1], sys.argv[2]
R = [(int(r["created_at_i"]), int(r["points"]), int(r["num_comments"]), int(r["is_show"]), r["host"]) for r in csv.DictReader(open(raw))]
isM = lambda h: h == "medium.com" or h.endswith(".medium.com")
isS = lambda h: h == "substack.com" or h.endswith(".substack.com")
day = lambda t: t // 86400
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); w = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return 100 * (c - w) / d, 100 * (c + w) / d
log = []
def say(s=""): print(s); log.append(s)
def line(name, rows, T=10):
    n = len(rows); k = sum(1 for r in rows if r[1] >= T); lo, hi = wilson(k, n) if n else (0, 0)
    k100 = sum(1 for r in rows if r[1] >= 100)
    med = st.median(r[1] for r in rows) if n else 0
    return {"group": name, "n": n, "median_points": med, "pct_10plus": 100.0 * k / n if n else 0, "ci_lo": lo, "ci_hi": hi,
            "pct_100plus": 100.0 * k100 / n if n else 0, "median_comments": st.median(r[2] for r in rows) if n else 0}

M = [r for r in R if isM(r[4])]; S = [r for r in R if isS(r[4])]; O = [r for r in R if not isM(r[4])]
say("n linked stories %d, from %d to %d (unix); days %d" % (len(R), min(r[0] for r in R), max(r[0] for r in R), len({day(r[0]) for r in R})))
say("Medium links %d (%.2f%% of linked stories); Substack links %d; all other %d" % (len(M), 100.0 * len(M) / len(R), len(S), len(O)))
rows = [line("Medium", M), line("Substack", S), line("All other links", O), line("All linked stories", R)]
for r in rows:
    say("%-18s n=%6d  median pts %.0f  10+ pts %.1f%% [%.1f, %.1f]  100+ pts %.2f%%  median comments %.0f" % (r["group"], r["n"], r["median_points"], r["pct_10plus"], r["ci_lo"], r["ci_hi"], r["pct_100plus"], r["median_comments"]))
with open(out + "/groups.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

# Fairer yardsticks than "everything": other blogging platforms, and small sites (a host that has 5 or fewer linked stories in the window)
BLOG = ("substack.com", "github.io", "wordpress.com", "blogspot.com", "bearblog.dev", "ghost.io", "dev.to", "write.as", "mataroa.blog", "tumblr.com", "hashnode.dev", "notion.site", "livejournal.com", "micro.blog")
isB = lambda h: any(h == b or h.endswith("." + b) for b in BLOG)
hostn = defaultdict(int)
for r in R: hostn[r[4]] += 1
Bl = [r for r in R if isB(r[4])]; Sm = [r for r in R if hostn[r[4]] <= 5 and not isM(r[4])]
yard = [line("Medium", M), line("Other blogging platforms", Bl), line("Small sites (5 or fewer stories)", Sm)]
say("")
say("Blogging platforms counted: " + ", ".join(BLOG))
for r in yard:
    say("%-34s n=%6d  10+ pts %.1f%% [%.1f, %.1f]  100+ pts %.2f%%  median pts %.0f" % (r["group"], r["n"], r["pct_10plus"], r["ci_lo"], r["ci_hi"], r["pct_100plus"], r["median_points"]))
with open(out + "/yardsticks.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(yard[0])); w.writeheader(); w.writerows(yard)

# Fair comparison 1: same day. For every UTC day, the share of other-link stories reaching 10+ points, weighted by that day's Medium count.
byday = defaultdict(lambda: [0, 0])                     # day -> [others n, others hits]
for r in O:
    c = byday[day(r[0])]; c[0] += 1; c[1] += r[1] >= 10
mday = defaultdict(int)
for r in M: mday[day(r[0])] += 1
exp = sum(m * byday[d][1] / byday[d][0] for d, m in mday.items() if byday[d][0])
obs = sum(1 for r in M if r[1] >= 10)
say("")
say("Same-day check: Medium posts that reached 10+: %d. Expected if Medium links did as well as other links on the same days: %.1f (%.1f%%)" % (obs, exp, 100 * exp / len(M)))
# permutation: shuffle the 10+ flag among all linked stories of the same day, count Medium hits
rnd = random.Random(20); flags = defaultdict(list); medidx = defaultdict(int)
for r in R: flags[day(r[0])].append(r[1] >= 10)
for d, m in mday.items(): medidx[d] = m
sims = []
for _ in range(2000):
    s = 0
    for d, m in medidx.items(): s += sum(rnd.sample(flags[d], m))
    sims.append(s)
as_low = sum(1 for s in sims if s <= obs)
say("Shuffle test (2000 shuffles within each day): Medium count at or below the observed %d in %d of 2000 shuffles; shuffled min %d, max %d" % (obs, as_low, min(sims), max(sims)))

# Fair comparison 2: same kind of post. Show HN flag split; and same hour of day
for lab, flag in (("Show HN", 1), ("not Show HN", 0)):
    a = [r for r in M if r[3] == flag]; b = [r for r in O if r[3] == flag]
    if a:
        la, lb = line("Medium " + lab, a), line("Other " + lab, b)
        say("%-12s Medium n=%d  10+ %.1f%%   Other n=%d  10+ %.1f%%" % (lab, la["n"], la["pct_10plus"], lb["n"], lb["pct_10plus"]))

# Out of sample: first half of the window vs second half
mid = (min(r[0] for r in R) + max(r[0] for r in R)) // 2
say("")
sh = []
for lab, sel in (("first half", lambda r: r[0] < mid), ("second half", lambda r: r[0] >= mid)):
    a = line("Medium", [r for r in M if sel(r)]); b = line("Other", [r for r in O if sel(r)])
    say("%-11s Medium n=%d  10+ %.1f%% [%.1f, %.1f]   Other n=%d  10+ %.1f%%" % (lab, a["n"], a["pct_10plus"], a["ci_lo"], a["ci_hi"], b["n"], b["pct_10plus"]))
    sh += [dict(half=lab, **a), dict(half=lab, **{**b, "group": "Other"})]
with open(out + "/split_halves.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(sh[0])); w.writeheader(); w.writerows(sh)

# By month
mon = lambda t: (t // 86400 - 20454) // 30                # 30-day blocks from 1 Jan 2026 (day 20454 since epoch)
blk = []
say("")
for b in sorted({mon(r[0]) for r in R}):
    a = line("Medium", [r for r in M if mon(r[0]) == b]); o = line("Other", [r for r in O if mon(r[0]) == b])
    blk.append({"block": b + 1, "medium_n": a["n"], "medium_pct10": a["pct_10plus"], "other_n": o["n"], "other_pct10": o["pct_10plus"], "medium_share_of_linked_pct": 100.0 * a["n"] / (a["n"] + o["n"])})
for r in blk: say("30-day block %2d  Medium n=%4d  10+ %.1f%%   Other n=%5d  10+ %.1f%%  Medium share %.2f%%" % (r["block"], r["medium_n"], r["medium_pct10"], r["other_n"], r["other_pct10"], r["medium_share_of_linked_pct"]))
with open(out + "/by_30day_block.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(blk[0])); w.writeheader(); w.writerows(blk)

# Biggest hosts (public sites only, 200+ stories): where Medium sits in the ranking by 10+ rate
H = defaultdict(list)
for r in R: H[r[4]].append(r)
big = [line(h, v) for h, v in H.items() if len(v) >= 200 and h]
big.sort(key=lambda x: -x["pct_10plus"])
say("")
say("Hosts with 200+ linked stories: %d. Medium rank by 10+ rate: %d of %d (1 = best)" % (len(big), 1 + [x["group"] for x in big].index("medium.com") if any(x["group"] == "medium.com" for x in big) else -1, len(big)))
with open(out + "/hosts_200plus.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(big[0])); w.writeheader(); w.writerows(big)
for x in big[:5] + [y for y in big if y["group"] in ("medium.com", "substack.com", "github.com", "dev.to", "nytimes.com", "arxiv.org")]:
    say("  %-22s n=%6d  10+ %.1f%%  median %.0f" % (x["group"], x["n"], x["pct_10plus"], x["median_points"]))
# Medium by the part before .medium.com is a person or publication: report only counts, no names
sub = [r for r in M if r[4] != "medium.com"]
say("")
say("Medium links on medium.com itself: %d; on a name.medium.com address: %d" % (len(M) - len(sub), len(sub)))
a = line("medium.com", [r for r in M if r[4] == "medium.com"]); b = line("name.medium.com", sub)
say("medium.com n=%d 10+ %.1f%%;  name.medium.com n=%d 10+ %.1f%%" % (a["n"], a["pct_10plus"], b["n"], b["pct_10plus"]))
with open(out + "/by_address.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(a)); w.writeheader(); w.writerows([a, b])
# Share of Medium links that got 0 or 1 points
say("Medium links stuck at 1 point or less: %.1f%%; other links: %.1f%%" % (100.0 * sum(1 for r in M if r[1] <= 1) / len(M), 100.0 * sum(1 for r in O if r[1] <= 1) / len(O)))
say("")
say("Medium below the all-other rate in %d of %d 30-day blocks" % (sum(1 for r in blk if r["medium_pct10"] < r["other_pct10"]), len(blk)))
k100 = sum(1 for r in M if r[1] >= 100)
say("Medium stories with 100+ points: %d of %d (%.2f%%, about 1 in %.0f); other blogging platforms: 1 in %.0f" % (k100, len(M), 100.0 * k100 / len(M), len(M) / k100, 100.0 / yard[1]["pct_100plus"]))
say("Medium 10+ points: about 1 in %.0f; other blogging platforms: about 1 in %.0f; all other links: about 1 in %.0f" % (100.0 / yard[0]["pct_10plus"], 100.0 / yard[1]["pct_10plus"], 100.0 / rows[2]["pct_10plus"]))
say("Medium links per day: %.1f" % (len(M) / len({day(r[0]) for r in R})))
open(out + "/summary.txt", "w").write("\n".join(log) + "\n")
