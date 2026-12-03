"""Summarise results/implicit_*.jsonl into results/summary.json and a table.

Usage: python summarize.py
"""
import glob
import json
import statistics
from collections import defaultdict


def p90(xs):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(0.9 * (len(xs) - 1))))]


rows = defaultdict(list)
for path in glob.glob("results/implicit_gemini-*.jsonl"):
    for line in open(path):
        r = json.loads(line)
        rows[(r["model"], r["condition"])].append(r)

summary = []
for (model, cond), rs in sorted(rows.items()):
    shares = [r["cached_share"] for r in rs]
    prompt = sum(r["prompt_tokens"] for r in rs)
    cached = sum(r["cached_tokens"] for r in rs)
    summary.append({
        "model": model, "condition": cond, "n": len(rs),
        "prompt_tokens_median": statistics.median(r["prompt_tokens"] for r in rs),
        "requests_with_hit": sum(1 for r in rs if r["cached_tokens"] > 0),
        "first_hit_at": next((r["i"] for r in rs if r["cached_tokens"] > 0), None),
        "share_median": statistics.median(shares),
        "share_p90": p90(shares),
        "token_weighted_share": round(cached / prompt, 3),
        # input bill vs no caching, with the documented 90% discount
        "input_cost_vs_uncached": round((prompt - 0.9 * cached) / prompt, 3),
    })

with open("results/summary.json", "w") as f:
    json.dump(summary, f, indent=2)

cols = ["model", "condition", "n", "prompt_tokens_median", "requests_with_hit",
        "first_hit_at", "share_median", "share_p90", "token_weighted_share",
        "input_cost_vs_uncached"]
print("| " + " | ".join(cols) + " |")
print("|" + "---|" * len(cols))
for s in summary:
    print("| " + " | ".join(str(s[c]) for c in cols) + " |")
