# 03 · One Timestamp Took My Prompt Cache Hit Rate to Zero

Code and raw results for the Medium post "One Timestamp Took My Prompt Cache Hit Rate to Zero" (Dec 4, 2026). I broke Gemini's prompt cache four ways on a fake customer-support prompt and logged, for every request, how many input tokens came from cache.

## What it does

- `cache_logger.py`: `cache_stats` and `log_cache` turn a response's usage field into read, write, total and hit rate, and log a warning (`cache_miss_mid_conversation`) when a request after the first in a conversation reads zero cached tokens. Only the `gemini` branch was run. The `anthropic` and `openai` branches follow the field names in those vendors' docs and were **not tested** (no keys).
- `prompts.py`: the fake support prompt (12 policy sections, about 5,556 tokens) and a helper that builds prompts of a chosen size.
- `implicit_cache.py`: implicit caching, N requests per condition, sent one after another. Conditions: `stable` (same prompt, only the short user question changes), `timestamp` (current time to the second as the first line), `reordered` (same 12 sections in a new order every call), `size-<T>` (prompt of about T tokens, to test the documented 2,048-token minimum). 16 output tokens max, temperature 0, one request roughly every 4 seconds.
- `implicit_gap.py`: does an implicit cache entry survive a user who walks away? Warm a fresh prefix, wait a gap, send probes with the same prefix.
- `explicit_cache.py`: explicit context caching: minimum size, default TTL, cached share over 20 requests, and a 60-second-TTL cache used at about 10 s and about 90 s.
- `summarize.py`: builds `results/summary.json` from the `implicit_*.jsonl` files.

## Setup

- API only, no GPU. Gemini Developer API, models `gemini-2.5-flash` and `gemini-2.5-flash-lite` (every response's `model_version` is stored in the jsonl rows).
- `google-genai` 1.13.0 (see `requirements.txt`), Python 3.11.5 on Windows 11.
- Date run: 2026-12-01 UTC (timestamps in the result files).
- Key: read from `GEMINI_API_KEY`. Never printed or saved.

## Rerun

```bash
pip install -r requirements.txt
export GEMINI_API_KEY=...            # never printed or saved
python implicit_cache.py --model gemini-2.5-flash --condition stable,timestamp,reordered --n 30
python implicit_cache.py --model gemini-2.5-flash --condition size-1900,size-2200,size-3000 --n 20
python summarize.py                  # writes results/summary.json
python explicit_cache.py --model gemini-2.5-flash --n 20
python implicit_gap.py --model gemini-2.5-flash --gaps 30,300,900 --reps 5
python implicit_gap.py --model gemini-2.5-flash-lite --gaps 30,120,600 --reps 5 --warm-mode fixed --warm 20 --probes 3
```

The last two commands are the ones in the `implicit_gap.py` docstring. For the implicit runs I did not save the exact command lines. The commands above are what I reconstruct from the script's options and the logs; the `--thinking-budget 0` setting the post mentions may need adding. Repeat the same with `--model gemini-2.5-flash-lite`. Each rerun uses a fresh run id in the prompt header, so earlier runs do not warm the cache for it.

## Which file holds which number in the post

| Post says | File |
|---|---|
| Timestamp: 0 of 30 hits, about 5,590 prompt tokens; shuffled sections: 0 of 30 | `results/summary.json` (conditions `timestamp`, `reordered`); per-request rows in `results/implicit_gemini-2.5-flash.jsonl` and `..-flash-lite.jsonl` |
| Warning logged 29 times for the timestamp condition (turns 2 to 30) | `results/implicit_run_abc.log`, `results/implicit_run_abc_2.5-flash.log` |
| Stable prompt: first 6 requests miss, 22 of the other 24 hit, 5,108 of 5,556 tokens cached, 67% of input tokens from cache, 39% of the uncached input cost at the documented 90% discount (a vendor claim, not measured) | `results/summary.json` (`stable`: `token_weighted_share` 0.674, `input_cost_vs_uncached` 0.393) and `results/implicit_gemini-2.5-flash.jsonl` |
| Flash-Lite: first hit at request 4, 24 hits in the chart | `results/implicit_gemini-2.5-flash-lite.jsonl` |
| 1,875-token prompt hit on 10 of 20 (flash) and 12 of 20 (flash-lite), 1,017 tokens reused; 3,004-token prompt reused 2,039; 5,108 of 5,556 | `results/summary.json` (`size-1900`, `size-2200`, `size-3000`), `results/implicit_run_sizes*.log` |
| Slow user, flash-lite: all 15 probes hit after 30 s and after 2 min; first probe missed in 5 of 5 after 10 min, 1 of 15 probes hit | `results/implicit_gap_gemini-2.5-flash-lite.jsonl` (logs: `implicit_gap_run_2.log`) |
| Slow user, flash: 0 of 14 first probes (inconclusive) | `results/implicit_gap_gemini-2.5-flash.jsonl` (log: `implicit_gap_run.log`) |
| Explicit cache: 5,541 tokens, 20 requests at 99.8% or more, default TTL 3,598 s, minimum-size error (1,024), 403 at 90 s with a 60 s TTL | `results/explicit_gemini-2.5-flash.json`, `results/explicit_run_2.5-flash.log` |

## What was NOT measured, and caveats

- Anthropic and OpenAI caching: not run. The logger branches for them are untested and the post says so. The Sonnet 5.5 price example ($0.020 uncached, $0.001 hit, $0.025 miss on a 10,000-token prompt) is arithmetic from Anthropic's published price table, not a test.
- The 1,024-token chunk pattern is my reading of the numbers above on two models. Google's docs do not describe it.
- The flash gap test is inconclusive: it stopped warming as soon as one request hit, one repetition crashed on a dropped connection and wrote no row (14 of 15 rows), and the two gap runs used different warm modes and probe counts, so I make no flash versus flash-lite comparison.
- The cause of the early hit, miss, hit, miss pattern in the stable runs is unknown.
- The 765 requests in the post is a lower bound counted from the files (300 implicit, 22 explicit, 345 flash-lite gap, 98 flash gap rows derived from `warm_hit_at`). The crashed repetition is not counted.
- Prices and Google's documented minimums were read on Dec 2, 2026 and can change.

## Files

- `results/*.jsonl`, `results/explicit_*.json`: raw per-request output. `results/*.log`: console output, including the crash traceback in `implicit_gap_run.log`.
- `results/summary.json`: table behind the cached-share numbers.
