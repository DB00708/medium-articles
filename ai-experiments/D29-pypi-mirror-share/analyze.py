"""D29 analyze: reads data/raw_*.json, writes results/summary.json (aggregates only: no package names).
Per package (181 days, 2026-06-05 to 2026-12-02):
  mirror_share  = (with_mirrors - without_mirrors) / with_mirrors, summed over all days
  linux_share   = Linux downloads / all downloads with a known system (pypistats 'system', without mirrors, 'null' excluded)
  weekend_share = Sat+Sun share of without-mirror downloads (a flat week would be 2/7 = 28.6%)
  spike_ratio   = biggest single day / median day, without mirrors
  top_day_share = biggest single day / 181-day total, without mirrors
  day_extra     = (biggest day - median day) / 181-day total, without mirrors: what the biggest day adds above a normal day"""
import glob, json, os, random, statistics as st, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
P = []
for f in sorted(glob.glob(os.path.join(HERE, "data", "raw_*.json"))):
    r = json.load(open(f)); m = r["meta"]
    w = {x["date"]: x["downloads"] for x in r["overall"] if x["category"] == "with_mirrors"}
    wo = {x["date"]: x["downloads"] for x in r["overall"] if x["category"] == "without_mirrors"}
    days = sorted(set(w) & set(wo))
    if len(days) < 170: continue
    tw, two = sum(w[d] for d in days), sum(wo[d] for d in days)
    if two == 0: continue
    sysd = {}
    for x in r["system"]:
        if x["category"] in ("Linux", "Windows", "Darwin", "other"): sysd[x["category"]] = sysd.get(x["category"], 0) + x["downloads"]
    ts = sum(sysd.values())
    we = sum(wo[d] for d in days if dt.date.fromisoformat(d).weekday() >= 5)
    series = [wo[d] for d in days]; med = st.median(series)
    P.append({"tier": m["tier"], "tw": tw, "two": two, "mirror": (tw - two) / tw, "linux": sysd.get("Linux", 0) / ts if ts else None,
              "weekend": we / two, "spike": (max(series) / med) if med else None, "topday": max(series) / two, "dayextra": (max(series) - med) / two, "d30": m["d30"]})
def q(v, p):
    v = sorted(v); k = (len(v) - 1) * p; a = int(k); b = min(a + 1, len(v) - 1); return v[a] + (v[b] - v[a]) * (k - a)
def desc(v):
    v = [x for x in v if x is not None]
    return {"n": len(v), "median": round(st.median(v), 5), "p25": round(q(v, .25), 5), "p75": round(q(v, .75), 5), "max": round(max(v), 5), "min": round(min(v), 5)}
def boot(v, seed=29):
    r = random.Random(seed); m = sorted(st.median(r.choices(v, k=len(v))) for _ in range(2000)); return [round(m[50], 5), round(m[1949], 5)]
S = {"window": "2026-06-05 to 2026-12-02", "n_packages": len(P), "tiers": {}}
for name in ["all", "1-100", "101-1000", "1001-5000", "5001-15000"]:
    X = [p for p in P if name == "all" or p["tier"] == name]
    if not X: continue
    S["tiers"][name] = {"n": len(X), "mirror_share": desc([p["mirror"] for p in X]), "mirror_median_ci95": boot([p["mirror"] for p in X]), "linux_share": desc([p["linux"] for p in X]),
        "weekend_share": desc([p["weekend"] for p in X]), "spike_ratio": desc([p["spike"] for p in X]), "top_day_share": desc([p["topday"] for p in X]), "day_extra": desc([p["dayextra"] for p in X]),
        "day_extra_over_1pct": sum(p["dayextra"] > .01 for p in X), "day_extra_over_5pct": sum(p["dayextra"] > .05 for p in X),
        "day_extra_beats_mirror": sum(p["dayextra"] > p["mirror"] for p in X),
        "pooled_mirror_share": round(1 - sum(p["two"] for p in X) / sum(p["tw"] for p in X), 5),
        "mirror_over_1pct": sum(p["mirror"] > .01 for p in X), "mirror_over_5pct": sum(p["mirror"] > .05 for p in X),
        "mirror_over_10pct": sum(p["mirror"] > .10 for p in X),
        "spike_over_5x": sum(1 for p in X if p["spike"] and p["spike"] > 5), "spike_over_10x": sum(1 for p in X if p["spike"] and p["spike"] > 10),
        "linux_over_90pct": sum(1 for p in X if p["linux"] is not None and p["linux"] > .9)}
os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
json.dump(S, open(os.path.join(HERE, "results", "summary.json"), "w"), indent=1)
print(json.dumps(S["tiers"]["all"], indent=1))
