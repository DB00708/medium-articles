"""Show HN title features vs points. Stdlib only. Run: python3 -I showhn_titles.py RAW_DIR OUT_DIR
Reads slice_*.json made by fetch_showhn.py. Writes aggregates only (no titles, no names, no links) to OUT_DIR."""
import csv, glob, json, os, random, re, statistics as st, sys, time
raw, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
rows, half = [], []
for i, f in enumerate(sorted(glob.glob(os.path.join(raw, "slice_*.json")))):
    for h in json.load(open(f))["hits"]:
        rows.append(h); half.append(0 if i < 4 else 1)

AI = re.compile(r"\b(ai|llms?|gpt\S*|claude|agents?|openai|gemini|chatgpt|rag|mcp)\b", re.I)
def feats(title):
    t = re.sub(r"^\s*show hn\s*[:\-–—]?\s*", "", title, flags=re.I)
    alone = bool(re.search(r"(?<![\w.\-/+#])\d[\d,.]*(?![\w\-/+#])", t))   # a figure on its own: "50", "1,000", "3.5"
    return {"number": bool(re.search(r"\d", t)),
            "number_on_its_own": alone,
            "number_only_inside_a_name": bool(re.search(r"\d", t)) and not alone,
            "question_mark": "?" in t,
            "short_40_or_less": len(t) <= 40,
            "long_over_60": len(t) > 60,
            "starts_with_I": bool(re.match(r"I\s", t)),
            "starts_I_built_made_wrote": bool(re.match(r"I\s+(built|made|created|wrote|coded|developed|open[- ]sourced)\b", t, re.I)),
            "has_tagline_dash": bool(re.search(r"\s[–—-]\s|:\s", t)),
            "mentions_AI": bool(AI.search(t)),
            "free_or_open_source": bool(re.search(r"\b(free|open[- ]source|oss)\b", t, re.I))}, len(t)
data = []
for h, hf in zip(rows, half):
    f, n = feats(h["title"])
    hr = int((h["created_at_i"] % 86400) // 3600)
    wd = time.gmtime(h["created_at_i"]).tm_wday
    data.append(dict(points=h["points"] or 0, comments=h["num_comments"] or 0, hour_utc=hr, weekday=wd,
                     chars=n, half=hf, block=(hr // 6, wd >= 5), **f))
P = lambda g: [d["points"] for d in g]
share = lambda g, k=10: sum(d["points"] >= k for d in g) / len(g) if g else float("nan")
FL = ["number", "number_on_its_own", "number_only_inside_a_name", "question_mark", "short_40_or_less", "long_over_60", "starts_with_I", "starts_I_built_made_wrote", "has_tagline_dash", "mentions_AI", "free_or_open_source"]
random.seed(7)

def boot(a, b, reps=1000):
    """95% interval of (share>=10 with) minus (share>=10 without), resampling posts."""
    diffs = []
    for _ in range(reps):
        ra = [random.choice(a)["points"] >= 10 for _ in a]; rb = [random.choice(b)["points"] >= 10 for _ in b]
        diffs.append(100 * (sum(ra) / len(ra) - sum(rb) / len(rb)))
    diffs.sort(); return diffs[25], diffs[974]

def adjusted(flag):
    """Same difference, but only inside strata of (6-hour block, weekend, mentions AI; for the AI flag itself: block and weekend only); strata weighted by size."""
    num = den = 0
    key = (lambda d: d["block"]) if flag == "mentions_AI" else (lambda d: (d["block"], d["mentions_AI"]))
    for k in {key(d) for d in data}:
        a = [d for d in data if key(d) == k and d[flag]]
        b = [d for d in data if key(d) == k and not d[flag]]
        if len(a) >= 15 and len(b) >= 15:
            num += (len(a) + len(b)) * (share(a) - share(b)); den += len(a) + len(b)
    return 100 * num / den if den else float("nan")

lines = ["Show HN posts: %d (%s to %s UTC), every one at least 14 days old" % (len(data),
         time.strftime("%d %b %Y", time.gmtime(min(r["created_at_i"] for r in rows))), time.strftime("%d %b %Y", time.gmtime(max(r["created_at_i"] for r in rows))))]
ps = P(data)
lines.append("All posts: median points %.1f, 90th percentile %.0f, share >=10 points %.1f%%, share <=1 point %.1f%%, max %d" % (
    st.median(ps), st.quantiles(ps, n=10)[-1], 100 * share(data), 100 * sum(p <= 1 for p in ps) / len(ps), max(ps)))
lines.append("")
hdr = ["flag", "n_with", "n_without", "median_with", "median_without", "pct10_with", "pct10_without", "diff_pct_points", "ci_low", "ci_high", "adj_diff", "diff_first_half", "diff_second_half", "pct_le1_with", "pct_le1_without"]
table = []
for fl in FL:
    a = [d for d in data if d[fl]]; b = [d for d in data if not d[fl]]
    lo, hi = boot(a, b)
    h0 = [d for d in data if d["half"] == 0]; h1 = [d for d in data if d["half"] == 1]
    dh = lambda hh: 100 * (share([d for d in hh if d[fl]]) - share([d for d in hh if not d[fl]]))
    table.append([fl, len(a), len(b), st.median(P(a)), st.median(P(b)), round(100 * share(a), 1), round(100 * share(b), 1),
                  round(100 * (share(a) - share(b)), 1), round(lo, 1), round(hi, 1), round(adjusted(fl), 1), round(dh(h0), 1), round(dh(h1), 1),
                  round(100 * sum(d["points"] <= 1 for d in a) / len(a), 1), round(100 * sum(d["points"] <= 1 for d in b) / len(b), 1)])
w = csv.writer(open(os.path.join(out, "flag_table.csv"), "w", newline="")); w.writerow(hdr); w.writerows(table)
lines.append("%-22s %6s %7s  %-10s %-12s %-12s  %s" % ("flag", "n with", "n w/o", "median", "share>=10", "diff (95%)", "adjusted / half1 / half2 (points)"))
for r in table:
    lines.append("%-22s %6d %7d  %4.1f vs %-4.1f %5.1f%% v %-5.1f%% %+5.1f (%+.1f..%+.1f)  %+.1f / %+.1f / %+.1f" % (r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10], r[11], r[12]))
# length buckets (quartiles of title length without the "Show HN:" prefix)
q = st.quantiles([d["chars"] for d in data], n=4)
edges = [0, q[0], q[1], q[2], 10 ** 6]
lb = [["bucket", "chars_from", "chars_to", "n", "median_points", "pct10"]]
lines.append("\nLength quartiles (characters, prefix removed)")
for i in range(4):
    g = [d for d in data if edges[i] < d["chars"] <= edges[i + 1]]
    lb.append([i + 1, int(edges[i]) + 1, "" if i == 3 else int(edges[i + 1]), len(g), st.median(P(g)), round(100 * share(g), 1)])
    lines.append("  Q%d %s-%s chars: n=%d, median %.1f, share>=10 %.1f%%" % (i + 1, lb[-1][1], lb[-1][2] or "max", len(g), st.median(P(g)), 100 * share(g)))
csv.writer(open(os.path.join(out, "length_buckets.csv"), "w", newline="")).writerows(lb)
# by weekday and 6-hour block (the confounder the post mentions)
bl = [["block_utc", "n", "median_points", "pct10"]]
lines.append("\nPosting time (UTC, 6-hour blocks)")
for b in range(4):
    g = [d for d in data if d["hour_utc"] // 6 == b]
    bl.append(["%02d-%02d" % (b * 6, b * 6 + 6), len(g), st.median(P(g)), round(100 * share(g), 1)])
    lines.append("  %02d-%02d: n=%d, median %.1f, share>=10 %.1f%%" % (b * 6, b * 6 + 6, len(g), st.median(P(g)), 100 * share(g)))
csv.writer(open(os.path.join(out, "time_blocks.csv"), "w", newline="")).writerows(bl)
# points distribution
bins = [("0-1", 0, 1), ("2-4", 2, 4), ("5-9", 5, 9), ("10-49", 10, 49), ("50-199", 50, 199), ("200+", 200, 10 ** 9)]
dist = [["points", "n", "pct"]]
lines.append("\nPoints distribution")
for nm, a, b in bins:
    c = sum(a <= d["points"] <= b for d in data); dist.append([nm, c, round(100 * c / len(data), 1)]); lines.append("  %s points: %d (%.1f%%)" % (nm, c, 100 * c / len(data)))
csv.writer(open(os.path.join(out, "points_distribution.csv"), "w", newline="")).writerows(dist)
# features only, no titles/names/links
w = csv.writer(open(os.path.join(out, "features.csv"), "w", newline=""))
w.writerow(["points", "comments", "hour_utc", "weekday_0mon", "chars"] + FL)
for d in data:
    w.writerow([d["points"], d["comments"], d["hour_utc"], d["weekday"], d["chars"]] + [int(d[f]) for f in FL])
lines.append("\nCannot know: whether a flag causes points. Front-page luck, topic, posting time and the product itself all move points.")
open(os.path.join(out, "summary.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
