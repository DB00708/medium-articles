# 04: The same 25 jobs on four Gemini models: pass rate, tokens, seconds, list-price cost

Run date: 2026-12-03. Numbers are MEASURED from `results/rows.jsonl` (token counts from the API usage field, seconds from the client wall clock). Dollar figures are **list-price ESTIMATES** from measured tokens: this run used the free quota, so actual cost was $0.

## Models and why these four
`results/available_models.json` lists the 27 text-generation models this key could call (including gemini-2.5-pro, gemini-2.5-flash, gemini-3.x flashes, gemma-4). I used only models whose **paid-tier list price appears on Google's pricing page** (rule: never use remembered prices). `gemini-2.5-flash` and `gemini-2.5-pro` are callable but have no section on the pricing page fetched today, so I left them out. There is no pro-class model with a listed price here; the biggest priced model is 3.8 Flash.
- `gemini-2.5-flash-lite` (small), `gemini-3.5-flash-lite` (small, newer), `gemini-3.6-flash` (medium), `gemini-3.8-flash` (large). "Small/medium/large" is my ordering by list price, not a Google tier name.
- Temperature 0. Thinking left at the model default (the two flash-lite models reported 0 thinking tokens; 3.6 and 3.8 think by default). Billed output tokens = candidate tokens + thinking tokens (page wording: "Output price (including thinking tokens)").

## Prices
Source: https://ai.google.dev/gemini-api/docs/pricing (redirects to https://aistudio.google.com/docs/pricing), fetched 2026-12-03. Standard, paid tier, USD per 1M tokens (`pricing.json`):

| model | input | output (incl. thinking) |
|---|---|---|
| gemini-2.5-flash-lite | $0.10 | $0.40 |
| gemini-3.5-flash-lite | $0.30 | $2.50 |
| gemini-3.6-flash | $0.75 through 2026-12-31, $1.50 from 2027-01-01 | $3.75 through 2026-12-31, $7.50 from 2027-01-01 |
| gemini-3.8-flash | $0.75 through 2026-12-31, $1.50 from 2027-01-01 | $3.75 through 2026-12-31, $7.50 from 2027-01-01 |

`summary.json` uses today's price. `list_cost_per_1000_jobs_usd_from_2027` uses the 2027 price.

## The 25 jobs (`jobs.py`: answer key and strict check in code)
5 extract-to-JSON (exact keys and values), 5 five-label classification (answer must equal the label), 5 multi-step arithmetic word problems (final `ANSWER: n`), 4 date jobs (keys computed with Python datetime), 3 SQL jobs (the model's query runs on a tiny in-memory sqlite DB and its rows are compared with the reference query's rows), 3 summaries (word limit plus required keywords). 5 jobs (e1, a2, d1, s2, m1) were repeated 3 times per model for noise. 100 main rows + 40 repeat rows = 140 calls.

## Rerun
```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
source /path/to/gemini.env      # exports GEMINI_API_KEY; never print it
.venv/bin/python -I run.py --budget 200     # resumable
.venv/bin/python -I aggregate.py            # writes results/summary.json
```

## Where each number lives
`results/summary.json` -> `models[<model>]` (pass counts, medians, cost per job, per 1,000 jobs, per passed job), `by_kind` (pass by job type, failed job ids), `noise` (repeated jobs). Raw text and tokens per call: `results/rows.jsonl`. Hand-checked disagreements: `hand_review.json`. Calls: `results/call_count.txt`, `results/run.log`.

## Headline results (25 jobs, first run)
| model | passed (auto) | passed (after hand review) | median billed output tokens | median seconds | list cost per 1,000 jobs | cost per passed job |
|---|---|---|---|---|---|---|
| gemini-2.5-flash-lite | 23/25 | 23/25 | 31 | 0.58 | $0.027 | $0.000030 |
| gemini-3.5-flash-lite | 23/25 | 23/25 | 34 | 0.60 | $0.124 | $0.000135 |
| gemini-3.6-flash | 25/25 | 25/25 | 407 (35 answer + 348 thinking) | 2.96 | $2.03 | $0.00203 |
| gemini-3.8-flash | 24/25 | 25/25 | 346 (35 answer + 321 thinking) | 4.38 | $1.49 | $0.00155 auto / $0.00149 hand |

- Best pass rate: gemini-3.6-flash (25/25 automatic). 3.8 Flash is 24/25 automatic and 25/25 after my review, so they tie on a generous reading.
- Best cost per passed job: gemini-2.5-flash-lite, about 68x cheaper than 3.6 Flash ($0.00003 vs $0.00203) and 4.5x cheaper than 3.5 Flash-Lite.
- Is the biggest model worth it for these jobs? No for 24 of 25 of them: all four models passed extraction, classification, arithmetic and SQL 100%. The gaps were one date job and the summary keyword checks. The thinking models used 10 to 12x more billed output tokens (all of it thinking) and ran 5 to 8x slower for 0 to 2 extra passes in 25. For this job mix, a flash-lite model plus a check on dates and summaries is the cheaper design. This says nothing about harder jobs.
- Noise (`noise` key, 5 jobs x 3 runs x 4 models): pass/fail stayed the same on every repeated job for every model. 2.5 flash-lite was token-identical across runs. The thinking models' billed tokens varied a lot (3.6 e1: 781/647/571; 3.8 m1: 606 to 944), so single-job costs for 3.6 and 3.8 carry up to about 50% run-to-run noise, and one run per job is a thin basis for them.

## Pass/fail disagreements checked by hand (`hand_review.json`)
- d1 (100 days after 2026-11-20): gemini-2.5-flash-lite answered 2027-03-01 in all 3 runs. I recomputed with Python: 2027-02-28. Real failure.
- m2 (summary): 2.5 flash-lite omitted the 50 percent figure; 3.5 flash-lite omitted the 10,000-step plateau. Real misses. m3: 3.5 flash-lite omitted severance. Real miss.
- m2 for gemini-3.8-flash: "halves the risk of early death" means 50 percent, but my keyword check wanted the string "50". A human reader would pass it, so the check is too literal. I report both counts. Treat the summary jobs as the weakest checks.

## What was NOT measured
- Quality beyond the automatic checks: summary fluency, SQL style, reasoning quality.
- gemini-2.5-flash and gemini-2.5-pro (callable, not priced on the fetched page), gemma-4, other providers.
- Long prompts (all prompts are about 70 input tokens), cached-input or batch prices, tool use, JSON mode.
- Real latency: seconds are client wall time on the shared free tier with other agents running.
- True cost: free tier, so $0 paid. Prices can change; the 3.6 and 3.8 prices double on 2027-01-01.
- Only 25 jobs, one prompt wording each, 5 jobs repeated. A one-job gap is not a solid difference.
