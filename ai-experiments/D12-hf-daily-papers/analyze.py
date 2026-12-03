"""Aggregate the Hugging Face daily-papers rows. Stdlib only. Run: python3 -I analyze.py
Reads data/raw_*.json (from fetch.py). Writes results/summary.json (aggregates only: no titles, no ids, no names)."""
import datetime as dt, glob, json, os, random, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
rows = []
for f in sorted(glob.glob(os.path.join(HERE, "data", "raw_*.json"))):
    day = os.path.basename(f)[4:14]
    for x in json.load(open(f)):
        p = x["paper"]
        rows.append(dict(day=day, up=p["upvotes"], authors=len(p["authors"]), code=bool(p.get("githubRepo")),
                         proj=bool(p.get("projectPage")), org=bool(x.get("organization") or p.get("organization")),
                         tlen=len(p["title"]), colon=":" in p["title"]))
n = len(rows)
by_day = {}
for r in rows: by_day.setdefault(r["day"], []).append(r["up"])
for r in rows:   # share of the same day's papers with FEWER upvotes (ties count half): a rank that ignores busy and quiet days
    d = by_day[r["day"]]; r["pct"] = 100 * (sum(v < r["up"] for v in d) + 0.5 * sum(v == r["up"] for v in d)) / len(d)
def q(v, p): v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))]
def grp(sel):
    a = [r for r in rows if sel(r)]; u = [r["up"] for r in a]
    return dict(n=len(a), median=st.median(u), p25=q(u, .25), p75=q(u, .75), mean=round(sum(u) / len(u), 1),
                share_50_plus=round(100 * sum(x >= 50 for x in u) / len(u), 1), median_day_rank=round(st.median(r["pct"] for r in a), 1))
def boot(sa, sb, k=2000, seed=7):   # 95% interval for (median of A) - (median of B), resampling papers
    rnd = random.Random(seed); a = [r["up"] for r in rows if sa(r)]; b = [r["up"] for r in rows if sb(r)]
    d = sorted(st.median(rnd.choices(a, k=len(a))) - st.median(rnd.choices(b, k=len(b))) for _ in range(k))
    return [d[int(.025 * k)], d[int(.975 * k)]]
u = sorted(r["up"] for r in rows); tot = sum(u)
S = dict(
    fetched="2026-12-03 (papers listed 2026-09-01 to 2026-11-19, so every paper is at least 14 days old)",
    n_papers=n, n_days=len(by_day), n_zero_upvotes=sum(x == 0 for x in u),
    overall=dict(median=st.median(u), mean=round(tot / n, 1), p25=q(u, .25), p75=q(u, .75), p90=q(u, .9), max=u[-1],
                 share_of_all_upvotes_top10pct=round(100 * sum(u[-n // 10:]) / tot, 1), n_top10pct=n // 10,
                 share_of_all_upvotes_top1pct=round(100 * sum(u[-n // 100:]) / tot, 1), n_top1pct=n // 100,
                 pct_below_mean=round(100 * sum(x < tot / n for x in u) / n, 1)),
    by_month={m: dict(n=len([r for r in rows if r["day"][:7] == m]), median=(st.median([r["up"] for r in rows if r["day"][:7] == m]) if any(r["day"][:7] == m for r in rows) else None)) for m in ("2026-09", "2026-10", "2026-11")},
    authors={k: grp(f) for k, f in (("1-3", lambda r: r["authors"] <= 3), ("4-6", lambda r: 4 <= r["authors"] <= 6), ("7-9", lambda r: 7 <= r["authors"] <= 9),
                                    ("10-14", lambda r: 10 <= r["authors"] <= 14), ("15+", lambda r: r["authors"] >= 15))},
    authors_10plus=grp(lambda r: r["authors"] >= 10), authors_under10=grp(lambda r: r["authors"] < 10),
    code_link=grp(lambda r: r["code"]), no_code_link=grp(lambda r: not r["code"]),
    project_page=grp(lambda r: r["proj"]), no_project_page=grp(lambda r: not r["proj"]),
    org_page=grp(lambda r: r["org"]), no_org_page=grp(lambda r: not r["org"]),
    title_colon=grp(lambda r: r["colon"]), title_no_colon=grp(lambda r: not r["colon"]),
    by_weekday={d: grp(lambda r, i=i: dt.date.fromisoformat(r["day"]).weekday() == i) for i, d in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri"))},
    title_long=grp(lambda r: r["tlen"] > 75), title_short=grp(lambda r: r["tlen"] <= 75), title_median_chars=st.median(r["tlen"] for r in rows),
    ci95_median_diff=dict(
        authors_10plus_minus_under10=boot(lambda r: r["authors"] >= 10, lambda r: r["authors"] < 10),
        authors_10plus_minus_1to3=boot(lambda r: r["authors"] >= 10, lambda r: r["authors"] <= 3),
        code_minus_no_code=boot(lambda r: r["code"], lambda r: not r["code"]),
        org_minus_no_org=boot(lambda r: r["org"], lambda r: not r["org"])),
    code_within_team_size={k: dict(code=grp(lambda r, lo=lo, hi=hi: lo <= r["authors"] <= hi and r["code"]),
                                   no_code=grp(lambda r, lo=lo, hi=hi: lo <= r["authors"] <= hi and not r["code"]))
                           for k, (lo, hi) in (("1-3", (1, 3)), ("4-9", (4, 9)), ("10+", (10, 999)))},
    team_within_org={k: dict(authors_10plus=grp(lambda r, o=o: r["org"] == o and r["authors"] >= 10), authors_under10=grp(lambda r, o=o: r["org"] == o and r["authors"] < 10))
                     for k, o in (("org_page", True), ("no_org_page", False))},
    share_of_papers=dict(code_link=round(100 * sum(r["code"] for r in rows) / n, 1), org_page=round(100 * sum(r["org"] for r in rows) / n, 1),
                         authors_10plus=round(100 * sum(r["authors"] >= 10 for r in rows) / n, 1), authors_1to3=round(100 * sum(r["authors"] <= 3 for r in rows) / n, 1)),
    corr_org_and_10plus_authors=dict(
        org_page_share_among_10plus=round(100 * sum(r["org"] for r in rows if r["authors"] >= 10) / sum(r["authors"] >= 10 for r in rows), 1),
        org_page_share_among_1to3=round(100 * sum(r["org"] for r in rows if r["authors"] <= 3) / sum(r["authors"] <= 3 for r in rows), 1)),
)
os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
json.dump(S, open(os.path.join(HERE, "results", "summary.json"), "w"), indent=1)
print(json.dumps(S, indent=1))
