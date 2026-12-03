#!/usr/bin/env python3
"""ESTIMATE: apply vendor LIST prices to the logged tokens (reads results/summary.json).
Prices: https://platform.claude.com/docs/en/about-claude/pricing , fetched 2026-12-03.
USD per 1M tokens: input, cache write 5m, cache write 1h, cache read, output.
Haiku 5.5 uses the 'up to 100k prompt' tier (its >100k tier is not applied; 0.04% of tokens).
Fast mode, US-only inference and batch multipliers are NOT applied."""
import json, sys
P = {
 "claude-opus-5":   (5, 6.25, 10, 0.50, 25),
 "claude-opus-5-5": (4, 5, 8, 0.20, 20),
 "claude-opus-4-8": (5, 6.25, 10, 0.50, 25),
 "claude-sonnet-5": (2, 2.5, 4, 0.20, 10),
 "claude-sonnet-5-5": (2, 2.5, 4, 0.10, 10),
 "claude-sonnet-4-6": (3, 3.75, 6, 0.30, 15),
 "claude-fable-5-1": (10, 12.5, 20, 0.25, 50),
 "claude-haiku-5-5": (0.10, 0.125, 0.20, 0.01, 0.50),
 "claude-haiku-4-5-20251001": (1, 1.25, 2, 0.10, 5),
}
src = sys.argv[1] if len(sys.argv) > 1 else "results/summary.json"
d = json.load(open(src))
tot = dict(fresh_input=0, cache_write=0, cache_read=0, output=0)
per_model = {}
for m, v in d["by_model"].items():
    if m not in P:
        print("no price for", m); continue
    i, w5, w1, r, o = P[m]
    w1t = v["cache_write_1h_tokens"]; w5t = v["cache_creation_input_tokens"] - w1t
    c = dict(fresh_input=v["input_tokens"] * i / 1e6, cache_write=(w5t * w5 + w1t * w1) / 1e6,
             cache_read=v["cache_read_input_tokens"] * r / 1e6, output=v["output_tokens"] * o / 1e6)
    per_model[m] = {k: round(x, 2) for k, x in c.items()} | {"total_usd": round(sum(c.values()), 2),
        "prices_per_1M": dict(input=i, cache_write_5m=w5, cache_write_1h=w1, cache_read=r, output=o)}
    for k in tot: tot[k] += c[k]
g = sum(tot.values())
out = dict(label="ESTIMATE: list prices x logged tokens; not what a subscription plan charges or limits",
           pricing_url="https://platform.claude.com/docs/en/about-claude/pricing", pricing_fetched="2026-12-03",
           list_price_total_usd=round(g, 2), usd_by_type={k: round(v, 2) for k, v in tot.items()},
           share_of_list_price_bill_pct={k: round(100 * v / g, 2) for k, v in tot.items()}, per_model=per_model)
json.dump(out, open("results/cost_estimate.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ("label", "list_price_total_usd", "usd_by_type", "share_of_list_price_bill_pct")}, indent=1))
for m, v in per_model.items(): print(m, v["total_usd"])
