"""Aggregate spike measures per launch. Reads data/*.json (public Wikimedia daily views), writes results/summary.json.
Day 0 = public launch/announcement date (UTC). Spike = the run of consecutive days around the peak with views >= 50% of the peak.
Run: python3 -I analyze.py"""
import json, os, statistics as st, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["stable-diffusion","chatgpt","gpt-4","gemini","sora","gpt-4o","deepseek","gpt-5"]
LABEL = {"stable-diffusion":"Stable Diffusion","chatgpt":"ChatGPT","gpt-4":"GPT-4","gemini":"Gemini","sora":"Sora","gpt-4o":"GPT-4o","deepseek":"DeepSeek","gpt-5":"GPT-5"}
out = {"window_days_after_launch": 120, "launches": {}}
for slug in ORDER:
    j = json.load(open(os.path.join(HERE, "data", slug + ".json")))
    d0 = dt.date.fromisoformat(j["launch"])
    s = {(dt.datetime.strptime(d, "%Y%m%d").date() - d0).days: v for d, v in j["rows"]}
    days = sorted(k for k in s if 0 <= k <= 120)
    assert days == list(range(days[0], 121)), slug   # no gaps after the first day with data
    v = {k: s[k] for k in days}
    pk = max(v, key=v.get); P = v[pk]
    lo = pk
    while lo - 1 in v and v[lo - 1] >= P / 2: lo -= 1
    hi = pk
    while hi + 1 in v and v[hi + 1] >= P / 2: hi += 1
    def first_below(frac):
        for k in range(pk + 1, max(v) + 1):
            if k in v and v[k] <= P * frac: return k - pk
        return None
    first7 = sum(x for k, x in v.items() if k < 7); tot = sum(v.values())
    last30 = [x for k, x in v.items() if k >= 91]
    out["launches"][slug] = {"label": LABEL[slug], "launch": j["launch"], "first_day_with_data": days[0], "days_with_data": len(v),
        "peak_day": pk, "peak_views": P, "spike_first_day": lo, "spike_last_day": hi, "days_at_half_peak_or_more": hi - lo + 1,
        "days_after_peak_to_half": first_below(0.5), "days_after_peak_to_quarter": first_below(0.25), "days_after_peak_to_tenth": first_below(0.10),
        "first7_share_of_120d_pct": round(100 * first7 / tot, 1), "floor_median_day91_120": st.median(last30) if last30 else None,
        "floor_pct_of_peak": round(100 * st.median(last30) / P, 1) if last30 else None,
        "pre_launch_rows": sum(1 for k in s if k < 0)}
json.dump(out, open(os.path.join(HERE, "results", "summary.json"), "w"), indent=1)
for k, r in out["launches"].items(): print(f"{r['label']:16} peak d{r['peak_day']:>3} {r['peak_views']:>7}  run d{r['spike_first_day']}-d{r['spike_last_day']} ({r['days_at_half_peak_or_more']}d) halve+{r['days_after_peak_to_half']} q+{r['days_after_peak_to_quarter']} tenth+{r['days_after_peak_to_tenth']} first7 {r['first7_share_of_120d_pct']}% floor {r['floor_pct_of_peak']}% n={r['days_with_data']}")

# ---- curves for the charts (aggregates of public counts) ----
EVENT = ["gpt-4","gemini","sora","gpt-4o","deepseek","gpt-5"]
curves = {}
for slug in EVENT:
    j = json.load(open(os.path.join(HERE, "data", slug + ".json"))); d0 = dt.date.fromisoformat(j["launch"])
    s = {(dt.datetime.strptime(d, "%Y%m%d").date() - d0).days: v for d, v in j["rows"]}
    pk = out["launches"][slug]["peak_day"]; P = s[pk]
    curves[slug] = [round(100 * s[pk + k] / P, 1) for k in range(0, 31)]
out["pct_of_peak_by_day_after_peak"] = curves
out["median_pct_of_peak_by_day_after_peak"] = [st.median(curves[s][k] for s in EVENT) for k in range(0, 31)]
ev = [out["launches"][s] for s in EVENT]
out["event_launch_summary"] = {"n": 6,
  "days_at_half_or_more": sorted(r["days_at_half_peak_or_more"] for r in ev), "median_days_at_half_or_more": st.median(r["days_at_half_peak_or_more"] for r in ev),
  "days_peak_to_half": sorted(r["days_after_peak_to_half"] for r in ev), "days_peak_to_quarter": sorted(r["days_after_peak_to_quarter"] for r in ev),
  "median_days_peak_to_quarter": st.median(r["days_after_peak_to_quarter"] for r in ev),
  "peak_day_offsets": sorted(r["peak_day"] for r in ev), "floor_pct_of_peak_sorted": sorted(r["floor_pct_of_peak"] for r in ev),
  "first7_share_pct_sorted": sorted(r["first7_share_of_120d_pct"] for r in ev)}
weekly = {}
for slug in ("chatgpt", "stable-diffusion"):
    j = json.load(open(os.path.join(HERE, "data", slug + ".json"))); d0 = dt.date.fromisoformat(j["launch"])
    s = {(dt.datetime.strptime(d, "%Y%m%d").date() - d0).days: v for d, v in j["rows"]}
    first = min(k for k in s if k >= 0); wk = []
    for w in range(0, 17):
        a = [s[k] for k in range(first + 7 * w, first + 7 * w + 7) if k in s and k <= 120]
        if len(a) == 7: wk.append(round(st.mean(a)))
    weekly[slug] = {"first_day_with_data": first, "weekly_mean_views": wk, "index_first_week_100": [round(100 * x / wk[0]) for x in wk]}
out["weekly_slow_risers"] = weekly
json.dump(out, open(os.path.join(HERE, "results", "summary.json"), "w"), indent=1)
print(json.dumps({k: out[k] for k in ("event_launch_summary", "weekly_slow_risers")}))
print("median curve", out["median_pct_of_peak_by_day_after_peak"][:15])
