"""Step 4: read raw/sample/*.json and write results/sample_check.json (aggregates only).
For each sampled page: how much of its 12-month human views fall in its busiest month, and how much of the top-list count was human.
Run: python3 -I check_sample.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, statistics as st
from common import load_months, RAW, RES
M = load_months(); idx = json.load(open(os.path.join(RAW, "sample", "index.json")))
out = {"once": [], "steady": []}; failed = 0
for r in idx:
    d = json.load(open(os.path.join(RAW, "sample", "%02d.json" % r["i"])))
    if not d: failed += 1; continue
    v = [0] * 12
    for it in d["items"]: v[int(it["timestamp"][4:6]) - 1] = it["views"]
    tot = sum(v); peak = max(v); pm = v.index(peak) + 1
    listed = [m for m in M if r["title"] in M[m]]
    toplist = sum(M[m][r["title"]] for m in listed); human_in_listed = sum(v[m - 1] for m in listed)
    out[r["group"]].append({"peak_share": peak / tot if tot else 0, "peak_is_listed": pm in listed,
                            "human_vs_toplist": human_in_listed / toplist, "months_with_views": sum(1 for x in v if x > 0),
                            "year_human_views": tot, "peak_over_median": peak / st.median(v) if st.median(v) else None})
eq = tot_m = 0
for r in idx:
    d = json.load(open(os.path.join(RAW, "sample", "%02d.json" % r["i"])))
    if not d: continue
    for it in d["items"]:
        m = int(it["timestamp"][4:6])
        if r["title"] in M[m]: tot_m += 1; eq += (it["views"] == M[m][r["title"]])
S = {"failed_fetches": failed, "listed_page_months_compared": tot_m, "top_list_equals_agent_user": eq}
for g, rows in out.items():
    n = len(rows); ps = [x["peak_share"] for x in rows]; hv = [x["human_vs_toplist"] for x in rows]
    po = [x["peak_over_median"] for x in rows if x["peak_over_median"]]
    S[g] = {"n": n, "median_share_of_year_in_busiest_month_pct": round(100 * st.median(ps), 1),
            "n_busiest_month_has_over_half_of_year": sum(1 for p in ps if p > 0.5),
            "n_busiest_month_is_a_listed_month": sum(1 for x in rows if x["peak_is_listed"]),
            "median_human_share_of_toplist_count_pct": round(100 * st.median(hv), 1),
            "n_human_under_half_of_toplist_count": sum(1 for h in hv if h < 0.5),
            "median_peak_over_median_month": round(st.median(po), 2), "n_with_median_month": len(po),
            "n_peak_over_median_ge_3": sum(1 for p in po if p >= 3), "n_peak_over_median_ge_2": sum(1 for p in po if p >= 2),
            "min_peak_over_median": round(min(po), 2), "max_peak_over_median": round(max(po), 2)}
json.dump(S, open(os.path.join(RES, "sample_check.json"), "w"), indent=1); print(json.dumps(S, indent=1))
