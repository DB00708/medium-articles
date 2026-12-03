"""Explicit context caching on the Gemini API.

Checks:
  1. minimum size: try to create caches of a few sizes, record which fail
  2. default TTL: create a cache with no ttl, read expire_time - create_time
  3. cached share over N requests that use the cache
  4. expiry: create a cache with ttl=60s, use it at ~10s and again at ~90s

Usage:
  python explicit_cache.py --model gemini-2.5-flash --n 20
Writes results/explicit_<model>.json
"""
import argparse
import json
import os
import time
from datetime import datetime, timezone

from google import genai
from google.genai import types

import prompts
from cache_logger import log_cache

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])


def body(n_rules):
    return prompts.build("Support policy for shop explicit-test.",
                         prompts.sections(n_rules))


def create(model, text, ttl=None):
    cfg = types.CreateCachedContentConfig(system_instruction=text)
    if ttl:
        cfg.ttl = ttl
    return client.caches.create(model=model, config=cfg)


def ask(model, cache_name, question, thinking_budget):
    extra = {}
    if thinking_budget is not None:
        extra["thinking_config"] = types.ThinkingConfig(
            thinking_budget=thinking_budget)
    return client.models.generate_content(
        model=model, contents=question,
        config=types.GenerateContentConfig(
            cached_content=cache_name, max_output_tokens=16, temperature=0,
            **extra))


def main(model, n, thinking_budget):
    out = {"model": model,
           "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}

    # 1. minimum size
    out["min_size"] = []
    for n_rules in (1, 2, 3, 4, 5, 6, 10):
        text = body(n_rules)
        tokens = client.models.count_tokens(model=model, contents=text).total_tokens
        rec = {"tokens": tokens}
        try:
            c = create(model, text, ttl="60s")
            rec["created"] = True
            rec["cache_token_count"] = c.usage_metadata.total_token_count
            client.caches.delete(name=c.name)
        except Exception as e:  # record the API's own message
            rec["created"] = False
            rec["error"] = str(e)[:300]
        out["min_size"].append(rec)
        print("min_size", rec)

    # 2. default TTL and 3. cached share
    c = create(model, body(12))
    out["default_ttl_s"] = (c.expire_time - c.create_time).total_seconds()
    out["cache_tokens"] = c.usage_metadata.total_token_count
    rows = []
    try:
        for i in range(n):
            r = ask(model, c.name, prompts.QUESTIONS[i % 10], thinking_budget)
            s = log_cache(r.usage_metadata, "gemini", "explicit", i + 1)
            rows.append({"i": i + 1, "prompt_tokens": s["total"],
                         "cached_tokens": s["read"], "cached_share": s["hit_rate"]})
            print("explicit", rows[-1])
            time.sleep(1)
    finally:
        client.caches.delete(name=c.name)
    out["requests"] = rows

    # 4. expiry with ttl=60s
    c = create(model, body(12), ttl="60s")
    t0 = time.time()
    out["expiry"] = {"ttl_set": "60s",
                     "reported_ttl_s": (c.expire_time - c.create_time).total_seconds()}
    for wait in (10, 90):
        time.sleep(max(0, wait - (time.time() - t0)))
        key = f"at_{wait}s"
        try:
            r = ask(model, c.name, "Where is my order?", thinking_budget)
            out["expiry"][key] = {
                "ok": True,
                "cached_tokens": r.usage_metadata.cached_content_token_count,
                "prompt_tokens": r.usage_metadata.prompt_token_count}
        except Exception as e:
            out["expiry"][key] = {"ok": False, "error": str(e)[:300]}
        print("expiry", key, out["expiry"][key])
    try:
        client.caches.delete(name=c.name)
    except Exception:
        pass

    with open(f"results/explicit_{model}.json", "w") as f:
        json.dump(out, f, indent=2, default=str)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="gemini-2.5-flash")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--thinking-budget", type=int, default=0)
    a = ap.parse_args()
    main(a.model, a.n, a.thinking_budget)
