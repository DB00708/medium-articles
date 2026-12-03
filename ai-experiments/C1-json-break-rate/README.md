# C1: How often does each Gemini model break JSON? (4 models x 15 prompts = 60 calls)

Run date: 2026-12-03 on this Mac. All numbers are MEASURED from `results/rows.jsonl` (replies) and `results/summary.json` (`python3 -I aggregate.py`). No prices are used.

## What it does
`prompts.py` holds 15 prompts, each asking for "only a JSON object with exactly these keys": 5 flat, 5 tricky strings (quotes, backslashes, newline, code, 120-word text), 5 big or nested. Each goes once to 4 models: gemini-2.5-flash-lite, gemini-3.5-flash-lite, gemini-3.6-flash, gemini-3.8-flash. Default temperature, no JSON mode, no thinking setting (what an API user gets with no config). `classify.py` sorts each reply: clean (json.loads works raw), fenced (works after removing a ``` fence), prose (works after cutting first `{` to last `}`), broken. The parsed object is then compared with an answer key written in code (`content_ok`).

## Rerun
```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt     # google-genai==3.7.0 (run here from ../.venv-0304, same pin)
source /path/to/gemini.env       # exports GEMINI_API_KEY; never print it
.venv/bin/python -I run.py --budget 75      # resumable, 60 calls
python3 -I aggregate.py                     # standard library only; writes results/summary.json
```
Offline: `python3 -I aggregate.py` re-derives every number from `results/rows.jsonl`.

## Where each number lives
`results/summary.json`: `models.<model>` (clean/fenced/prose/broken, `bare_break_rate`, `bare_break_ci95` Wilson 95%), `pooled`, `by_group`, `failures`. Raw replies, tokens, seconds, finish reason: `results/rows.jsonl`. Calls: `results/call_count.txt`, `results/run.log`.

## Headline (n = 15 per model, one call per prompt)
| model | clean | fenced | prose | broken | json.loads fails | Wilson 95% |
|---|---|---|---|---|---|---|
| 2.5 flash-lite | 0 | 15 | 0 | 0 | 15/15 | 0.80 to 1.00 |
| 3.5 flash-lite | 14 | 1 | 0 | 0 | 1/15 | 0.01 to 0.30 |
| 3.6 flash | 14 | 1 | 0 | 0 | 1/15 | 0.01 to 0.30 |
| 3.8 flash | 15 | 0 | 0 | 0 | 0/15 | 0.00 to 0.20 |
| pooled | 43 | 17 | 0 | 0 | 17/60 (28.3%) | 0.19 to 0.41 |

After a fence strip all 60 replies parsed and all 60 matched the key. 0 replies hit a length limit.

## NOT measured
Gemini's JSON mode (`response_mime_type`) or structured-output schemas; repeat runs of the same prompt (each prompt ran once per model); long or huge outputs; other providers; non-English prompts; latency or price. Prompts are 15 easy-to-medium ones I wrote. n is small: a clean 0/15 does not mean 0% in general.
