"""D11 study: does the hour a Show HN post goes up change its chance of 10+ points?
Input : raw_local/showhn_raw.csv (created_at_i, points, num_comments), 1 Jan to 19 Nov 2026 UTC, every post >= 14 days old.
Output: results/*.csv and results/summary.txt.  Run:  python3 -I analyze_study.py raw_local/showhn_raw.csv results
Outcome = share of posts with 10+ points (the median post gets 2). All hours are UTC. Seeds are fixed."""
import csv, math, random, statistics as st, sys, os
from collections import defaultdict
raw, out = sys.argv[1], sys.argv[2]
rows = [(int(r["created_at_i"]), int(r["points"]), int(r["num_comments"])) for r in csv.DictReader(open(raw))]
T, HIT = 10, lambda p: p >= 10
hour = lambda t: (t // 3600) % 24
wday = lambda t: ((t // 86400) + 3) % 7                  # 0 = Monday (1 Jan 1970 was a Thursday)
rate = lambda xs: 100.0 * sum(xs) / len(xs)
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); w = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return 100 * (c - w) / d, 100 * (c + w) / d
log = []
def say(s=""): print(s); log.append(s)

hit = [HIT(p) for _, p, _ in rows]
n = len(rows); t0, t1 = min(r[0] for r in rows), max(r[0] for r in rows)
say("Show HN posts: %d (UTC day %d to %d of 2026), every one at least 14 days old when fetched on 3 Dec" % (n, 1, 1 + (t1 - t0) // 86400))
say("Median points %.1f; share with 10+ points %.1f%%; with 50+ %.1f%%; with 100+ %.1f%%" % (
    st.median(p for _, p, _ in rows), rate(hit), rate([p >= 50 for _, p, _ in rows]), rate([p >= 100 for _, p, _ in rows])))

# 1. by UTC hour
by = defaultdict(list)
for (t, p, c), h in zip(rows, hit): by[hour(t)].append(h)
say("\nBy UTC hour: n, share with 10+ points, 95% range (Wilson)")
by50 = defaultdict(list)
for t, p, c in rows: by50[hour(t)].append(p >= 50)
days = (t1 - t0) / 86400.0
byhour_rows = []
for hr in range(24):
    v = by[hr]; lo, hi = wilson(sum(v), len(v))
    byhour_rows.append([hr, len(v), round(rate(v), 2), round(lo, 2), round(hi, 2), round(rate(by50[hr]), 2), round(len(v) / days, 2)])
    say("  %02d  n=%5d  %5.1f%%  (%.1f to %.1f)" % (hr, len(v), rate(v), lo, hi))
rates = {h: rate(by[h]) for h in range(24)}
best, worst = max(rates, key=rates.get), min(rates, key=rates.get)
say("Best hour %02d: %.1f%%.  Worst hour %02d: %.1f%%.  Gap %.1f percentage points (%.1fx)" % (best, rates[best], worst, rates[worst], rates[best] - rates[worst], rates[best] / rates[worst]))

# 2. shuffle test: how big a best-minus-worst gap does luck alone make with these hour sizes?
random.seed(11); labels = [hour(t) for t, _, _ in rows]; obs = rates[best] - rates[worst]; ge = 0; gaps = []
for _ in range(2000):
    random.shuffle(labels); g = defaultdict(lambda: [0, 0])
    for l, h in zip(labels, hit): g[l][0] += h; g[l][1] += 1
    rr = [100 * a / b for a, b in g.values()]; gap = max(rr) - min(rr); gaps.append(gap); ge += gap >= obs
gaps.sort()
say("\nShuffle test (2000 shuffles of the hour labels): luck alone gives a best-minus-worst gap of %.1f percentage points (middle), %.1f (95th percentile), %.1f (largest). Real gap %.1f. Shuffles as big as real: %d of 2000." % (
    gaps[1000], gaps[1900], gaps[-1], obs, ge))

# 3. out of sample: pick hours in the first half of the year, test them in the second half
mid = t0 + (t1 - t0) // 2
H1 = [(t, h) for (t, p, c), h in zip(rows, hit) if t < mid]; H2 = [(t, h) for (t, p, c), h in zip(rows, hit) if t >= mid]
def hr_rates(sub):
    g = defaultdict(list)
    for t, h in sub: g[hour(t)].append(h)
    return {k: rate(v) for k, v in g.items()}
r1, r2 = hr_rates(H1), hr_rates(H2)
def spearman(a, b):
    ra = {k: i for i, k in enumerate(sorted(a, key=a.get))}; rb = {k: i for i, k in enumerate(sorted(b, key=b.get))}
    ks = sorted(a); m = len(ks); d2 = sum((ra[k] - rb[k]) ** 2 for k in ks)
    return 1 - 6 * d2 / (m * (m * m - 1))
rho = spearman(r1, r2)
top = sorted(r1, key=r1.get, reverse=True)[:6]; bot = sorted(r1, key=r1.get)[:6]
def pool(sub, hours): v = [h for t, h in sub if hour(t) in hours]; return rate(v), len(v)
say("\nOut of sample: first half = %d posts (to day %d), second half = %d posts" % (len(H1), 1 + (mid - t0) // 86400, len(H2)))
say("  Rank correlation of the 24 hourly rates, first half vs second half: %.2f" % rho)
say("  Top 6 hours by the first half %s: first half %.1f%% (n=%d); second half %.1f%% (n=%d)" % (sorted(top), *pool(H1, top), *pool(H2, top)))
say("  Bottom 6 hours by the first half %s: first half %.1f%% (n=%d); second half %.1f%% (n=%d)" % (sorted(bot), *pool(H1, bot), *pool(H2, bot)))
(ta, na), (ba, nb) = pool(H2, top), pool(H2, bot)
(ta1, na1), (ba1, nb1) = pool(H1, top), pool(H1, bot)
with open(os.path.join(out, "out_of_sample.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["group", "hours_utc", "half", "n", "pct10"])
    w.writerow(["top6_from_first_half", " ".join("%02d" % h for h in sorted(top)), "first (used to pick)", na1, round(ta1, 2)])
    w.writerow(["top6_from_first_half", " ".join("%02d" % h for h in sorted(top)), "second (never seen)", na, round(ta, 2)])
    w.writerow(["bottom6_from_first_half", " ".join("%02d" % h for h in sorted(bot)), "first (used to pick)", nb1, round(ba1, 2)])
    w.writerow(["bottom6_from_first_half", " ".join("%02d" % h for h in sorted(bot)), "second (never seen)", nb, round(ba, 2)])
se = math.sqrt(ta / 100 * (1 - ta / 100) / na + ba / 100 * (1 - ba / 100) / nb) * 100
say("  Second-half gap, top 6 minus bottom 6: %.1f percentage points (95%% range %.1f to %.1f); about 1 in %.1f against 1 in %.1f" % (ta - ba, ta - ba - 1.96 * se, ta - ba + 1.96 * se, 100 / ta, 100 / ba))
# same idea with alternating weeks, which cannot be a trend
W1 = [(t, h) for (t, p, c), h in zip(rows, hit) if ((t - t0) // (7 * 86400)) % 2 == 0]; W2 = [(t, h) for (t, p, c), h in zip(rows, hit) if ((t - t0) // (7 * 86400)) % 2 == 1]
a1, a2 = hr_rates(W1), hr_rates(W2)
topw = sorted(a1, key=a1.get, reverse=True)[:6]; botw = sorted(a1, key=a1.get)[:6]
say("  Alternating weeks, rank correlation %.2f; top 6 from even weeks: %.1f%% in odd weeks (n=%d); bottom 6: %.1f%% (n=%d)" % (
    spearman(a1, a2), *pool(W2, topw), *pool(W2, botw)))
say("  Alternating weeks picked their own sets: top 6 from even weeks %s; bottom 6 %s" % (sorted(topw), sorted(botw)))

# the same good six and bad six (picked from the first half) in each calendar quarter
import datetime
def quarter(t): return (datetime.datetime.fromtimestamp(t, datetime.timezone.utc).month - 1) // 3 + 1
say("  Quarters, good six vs bad six (share with 10+ points, n): " + "; ".join("Q%d %.1f%% (n=%d) vs %.1f%% (n=%d)" % (q, *pool([(t, h) for (t, p, c), h in zip(rows, hit) if quarter(t) == q], top), *pool([(t, h) for (t, p, c), h in zip(rows, hit) if quarter(t) == q], bot)) for q in (1, 2, 3, 4)))

# 4. fixed windows, chosen in the first half only, with an honest range from the second half
def block(sub, hours): return pool(sub, hours)
say("\nWeekday (UTC): n, share with 10+ points")
with open(os.path.join(out, "by_weekday.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["weekday", "n", "pct10"]); names = "Mon Tue Wed Thu Fri Sat Sun".split()
    g = defaultdict(list)
    for (t, p, c), h in zip(rows, hit): g[wday(t)].append(h)
    for d in range(7): w.writerow([names[d], len(g[d]), round(rate(g[d]), 2)]); say("  %s  n=%5d  %.1f%%" % (names[d], len(g[d]), rate(g[d])))
# do weekday mix differences explain the hours? indirect standardisation
wrate = {d: rate(g[d]) for d in range(7)}
say("\nHour rate with the weekday mix held fixed (observed vs expected from weekday alone), UTC hours %02d, %02d" % (best, worst))
for hr in (best, worst):
    mix = defaultdict(int)
    for t, p, c in rows:
        if hour(t) == hr: mix[wday(t)] += 1
    exp = sum(wrate[d] * k for d, k in mix.items()) / sum(mix.values()); say("  hour %02d observed %.1f%%, expected from weekday mix %.1f%%" % (hr, rates[hr], exp))

# 5. competition: is a busy hour a worse hour?
vol = {h: len(by[h]) / days for h in range(24)}
xs = [vol[h] for h in range(24)]; ys = [rates[h] for h in range(24)]
mx, my = st.mean(xs), st.mean(ys); r = sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / math.sqrt(sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys))
say("\nCorrelation across the 24 hours between posts per day in that hour and the 10+ share: %.2f (n=24 hours)" % r)
say("  Busiest hour %02d: %.1f posts per day; quietest hour %02d: %.1f per day" % (max(vol, key=vol.get), max(vol.values()), min(vol, key=vol.get), min(vol.values())))
with open(os.path.join(out, "split_halves.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["utc_hour", "pct10_first_half", "pct10_second_half"])
    for hr in range(24): w.writerow([hr, round(r1[hr], 2), round(r2[hr], 2)])
# 6. same hour, 50+ points (do not trust small counts: 1,300 posts reach 50+)
n50 = sum(p >= 50 for _, p, _ in rows)
say("\nPosts with 50+ points: %d. Hours with the highest share: %s" % (n50, ", ".join("%02d (%.1f%%)" % (h, rate(by50[h])) for h in sorted(by50, key=lambda k: rate(by50[k]), reverse=True)[:3])))
say("\nCannot know: whether YOUR post is good, who saw it first, or that moving the time moves the points.")
with open(os.path.join(out, "by_hour.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["utc_hour", "n", "pct10", "lo95", "hi95", "pct50", "posts_per_day", "picked_top6", "picked_bottom6"])
    for r_ in byhour_rows: w.writerow(r_ + [int(r_[0] in top), int(r_[0] in bot)])
open(os.path.join(out, "summary.txt"), "w").write("\n".join(log) + "\n")
