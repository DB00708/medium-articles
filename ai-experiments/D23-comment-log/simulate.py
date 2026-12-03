"""How many comments does it take? Seeded simulation on SYNTHETIC comments. Writes results/simulation.json.
MODEL (made up, stated in the post): impressions per comment ~ lognormal, median 250, sigma 1.0.
Each comment has its own luck: its true rate = style rate x Gamma(shape 2, mean 1) (some comments land, most don't).
Reactions ~ Poisson(rate x impressions / 1000). Replies ~ Poisson(reactions x 0.1)."""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comment_log import rate, gap_range, boot_range

MODEL = {"impressions_median": 250, "impressions_sigma": 1.0, "luck_gamma_shape": 2, "reply_per_reaction": 0.1}

def poisson(rng, lam):
    L, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= L: return k
        k += 1

def make_comments(rng, n, per1000):
    out = []
    for _ in range(n):
        imp = max(20, int(rng.lognormvariate(math.log(MODEL["impressions_median"]), MODEL["impressions_sigma"])))
        luck = rng.gammavariate(MODEL["luck_gamma_shape"], 1 / MODEL["luck_gamma_shape"])
        rx = poisson(rng, per1000 * luck * imp / 1000)
        out.append((imp, rx, poisson(rng, rx * MODEL["reply_per_reaction"])))
    return out

def rows(cs): return [{"impressions": i, "reactions": r, "replies": p} for i, r, p in cs]

if __name__ == "__main__":
    SIMS, B = 400, 400
    SIZES = [10, 20, 40, 80, 160]
    out = {"model": MODEL, "sims_per_cell": SIMS, "bootstrap": B, "seed": 23, "cells": []}
    for truth, (ra, rb) in {"gap": (12, 20), "no_gap": (16, 16)}.items():
        for n in SIZES:
            rng = random.Random(1000 * n + (0 if truth == "gap" else 1))
            clear = right = 0
            width = []
            single_zero = []
            for _ in range(SIMS):
                a, b = rows(make_comments(rng, n, ra)), rows(make_comments(rng, n, rb))
                lo, hi = gap_range(a, b, B, seed=rng.randrange(10**6))   # a minus b; truth: a < b
                if lo > 0 or hi < 0:
                    clear += 1
                    if hi < 0: right += 1
                width.append(hi - lo)
                single_zero.append(sum(1 for r in a if r["reactions"] == 0) / n)
            width.sort()
            cell = {"truth": truth, "per_style_comments": n, "impressions_per_style_expected": round(n * MODEL["impressions_median"] * math.exp(MODEL["impressions_sigma"] ** 2 / 2)),
                    "share_calling_a_clear_gap": clear / SIMS, "share_clear_and_right_way": right / SIMS,
                    "median_gap_range_width": round(width[SIMS // 2], 1),
                    "mean_share_of_comments_with_0_reactions_style_a": round(sum(single_zero) / SIMS, 3)}
            out["cells"].append(cell); print(cell, flush=True)
    # one 200-comment pool: how wild is a single comment's rate
    rng = random.Random(77)
    per = sorted(1000 * r / i for i, r, p in make_comments(rng, 5000, 16))
    out["single_comment_rate_per_1000_true16"] = {"p10": per[500], "p50": per[2500], "p90": per[4500], "max": per[-1],
                                                  "share_zero": sum(1 for x in per if x == 0) / 5000}
    # impressions needed: smallest per-style comments where >=80% of runs call it clear (interpolated at tested sizes)
    os.makedirs("results", exist_ok=True)
    json.dump(out, open("results/simulation.json", "w"), indent=1)
    print(out["single_comment_rate_per_1000_true16"])
