"""Implicit prompt caching on the Gemini API: what hits and what misses.

Conditions (N requests each, sent one after another):
  stable     same long system prompt every time, only the user question changes
  timestamp  same prompt with "Current time: <now>" as the first line
  reordered  same sections, shuffled into a new order on every call
  size-<T>   prompt of about T tokens, to test the documented minimum

Usage:
  python implicit_cache.py --condition all --n 20
Writes one JSON line per request to results/implicit_<model>.jsonl
"""
import argparse
import json
import os
import random
import time
from datetime import datetime, timezone

from google import genai
from google.genai import types

import prompts
from cache_logger import log_cache

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])


THINKING_BUDGET = None  # set by --thinking-budget; 0 turns thinking off


def ask(model, system, question):
    extra = {}
    if THINKING_BUDGET is not None:
        extra["thinking_config"] = types.ThinkingConfig(
            thinking_budget=THINKING_BUDGET)
    t0 = time.time()
    r = client.models.generate_content(
        model=model,
        contents=question,
        config=types.GenerateContentConfig(
            system_instruction=system, max_output_tokens=16, temperature=0,
            **extra,
        ),
    )
    return r, time.time() - t0


def prefix_of_size(model, header, target):
    """Largest prompt built from whole rule lines whose token count <= target."""
    lines = "\n".join(prompts.sections(20)).split("\n")
    lo, hi = 1, len(lines)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        n = client.models.count_tokens(
            model=model, contents=header + "\n" + "\n".join(lines[:mid])
        ).total_tokens
        lo, hi = (mid, hi) if n <= target else (lo, mid - 1)
    return header + "\n" + "\n".join(lines[:lo])


def run(model, condition, n, gap, out, run_id):
    secs = prompts.sections(12)
    header = f"You are the support assistant for shop {condition}-{run_id}."
    fixed = None
    if condition.startswith("size-"):
        fixed = prefix_of_size(model, header, int(condition.split("-")[1]))
    for i in range(n):
        if fixed is not None:
            system = fixed
        elif condition == "stable":
            system = prompts.build(header, secs)
        elif condition == "timestamp":
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            system = f"Current time: {now}\n" + prompts.build(header, secs)
        elif condition == "reordered":
            order = list(range(len(secs)))
            random.Random(i).shuffle(order)
            system = prompts.build(header, secs, order)
        else:
            raise ValueError(condition)
        question = prompts.QUESTIONS[i % len(prompts.QUESTIONS)]
        r, latency = ask(model, system, question)
        s = log_cache(r.usage_metadata, "gemini", f"{condition}-{run_id}", i + 1)
        rec = {
            "condition": condition, "model": model,
            "model_version": r.model_version, "i": i + 1,
            "sent_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "latency_s": round(latency, 3),
            "prompt_tokens": s["total"], "cached_tokens": s["read"],
            "cached_share": s["hit_rate"],
            "output_tokens": r.usage_metadata.candidates_token_count,
        }
        out.write(json.dumps(rec) + "\n")
        out.flush()
        print(condition, i + 1, s["total"], s["read"], s["hit_rate"])
        time.sleep(gap)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="gemini-2.5-flash-lite")
    ap.add_argument("--condition", default="all")
    ap.add_argument("--sizes", default="1900,2200,3000")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--gap", type=float, default=2.0)
    ap.add_argument("--thinking-budget", type=int, default=None)
    a = ap.parse_args()
    THINKING_BUDGET = a.thinking_budget
    conds = ["stable", "timestamp", "reordered"] + [
        f"size-{s}" for s in a.sizes.split(",")]
    if a.condition != "all":
        conds = a.condition.split(",")
    run_id = datetime.now(timezone.utc).strftime("%H%M%S")
    os.makedirs("results", exist_ok=True)
    with open(f"results/implicit_{a.model}.jsonl", "a") as out:
        for c in conds:
            run(a.model, c, a.n, a.gap, out, run_id)
