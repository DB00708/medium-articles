"""D21 analyze: reads data/raw.json, writes results/summary.json (aggregates only: no names, no URLs)."""
import json, os, re, random, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
raw = json.load(open(os.path.join(HERE, "data", "raw.json")))
rows = [r for r in raw["rows"] if r["readme"]]
GIF = re.compile(r"\.gif\b", re.I)
VID = re.compile(r"<video|\.mp4\b|\.webm\b|user-attachments/assets|youtu\.?be", re.I)
IMG = re.compile(r"!\[[^\]]*\]\(|<img\b", re.I)
GIFIMG = re.compile(r"(!\[[^\]]*\]\([^)]*\.gif\b)|(<img[^>]*\.gif\b)", re.I)
for r in rows:
    t = r["readme"]; r["gifimg"] = bool(GIFIMG.search(t)); r["gif"] = bool(GIF.search(t)); r["video"] = bool(VID.search(t))
    r["gifvid"] = r["gif"] or r["video"]; r["image"] = bool(IMG.search(t)) or r["gifvid"]
    r["short"] = len(r["name"]) <= 8; r["len"] = len(t)
    r["month"] = r["created_at"][:7]
def med(x): return st.median(x) if x else None
def grp(rs): s = [r["stars"] for r in rs]; return {"n": len(s), "median": med(s), "p25": st.quantiles(s, n=4)[0] if len(s) > 3 else None, "p75": st.quantiles(s, n=4)[2] if len(s) > 3 else None}
rng = random.Random(7)
def ci(a, b):
    sa, sb = [r["stars"] for r in a], [r["stars"] for r in b]; d = []
    for _ in range(2000):
        d.append(med([rng.choice(sa) for _ in sa]) - med([rng.choice(sb) for _ in sb]))
    d.sort(); return [d[50], d[1949]]
def within_month_gap(flag):
    """median over months of (median stars with flag - median stars without), months with >=3 in each side; plus share of months where flag side is higher"""
    gaps = []; bym = {}
    for m in sorted({r["month"] for r in rows}):
        a = [r["stars"] for r in rows if r["month"] == m and r[flag]]; b = [r["stars"] for r in rows if r["month"] == m and not r[flag]]
        if len(a) >= 3 and len(b) >= 3: gaps.append(med(a) - med(b)); bym[m] = [len(a), len(b), med(a) - med(b)]
    return {"months_used": len(gaps), "median_gap": med(gaps), "months_flag_higher": sum(1 for g in gaps if g > 0), "by_month_n_yes_n_no_gap": bym}
S = {"fetched": raw["fetched"], "n_repos": len(rows), "overall": grp(rows)}
for f in ("gif", "gifimg", "video", "gifvid", "image", "short"):
    a = [r for r in rows if r[f]]; b = [r for r in rows if not r[f]]
    S[f] = {"yes": grp(a), "no": grp(b), "share_yes": round(100 * len(a) / len(rows), 1), "gap": med([r["stars"] for r in a]) - med([r["stars"] for r in b]) if a and b else None,
            "ci95_gap": ci(a, b) if len(a) > 4 and len(b) > 4 else None, "within_month": within_month_gap(f)}
L = sorted(r["len"] for r in rows); cut = L[len(L) // 2]
S["readme_long"] = {"cut_chars": cut, "long": grp([r for r in rows if r["len"] > cut]), "short": grp([r for r in rows if r["len"] <= cut])}
S["by_month"] = {m: grp([r for r in rows if r["month"] == m]) for m in sorted({r["month"] for r in rows})}
S["gif_by_month_share"] = {m: round(100 * sum(r["gif"] for r in rows if r["month"] == m) / len([r for r in rows if r["month"] == m])) for m in S["by_month"]}
S["name_len_median"] = med([len(r["name"]) for r in rows])
S["corr_gif_and_long_readme_pct_of_long_with_gif"] = round(100 * sum(r["gif"] for r in rows if r["len"] > cut) / sum(1 for r in rows if r["len"] > cut), 1)
S["corr_gif_and_long_readme_pct_of_short_with_gif"] = round(100 * sum(r["gif"] for r in rows if r["len"] <= cut) / sum(1 for r in rows if r["len"] <= cut), 1)
for f in ("gif", "short"):
    for v, lab in ((True, "yes"), (False, "no")):
        g = [r["stars"] for r in rows if r[f] == v]; S[f]["share_500_plus_" + lab] = round(100 * sum(x >= 500 for x in g) / len(g), 1)
json.dump(S, open(os.path.join(HERE, "results", "summary.json"), "w"), indent=1)
print(json.dumps(S, indent=1))
