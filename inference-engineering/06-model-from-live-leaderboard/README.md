# 06: Picking a chat model from live data, then testing it

Code and raw results for the Medium post *I Picked a Chat Model From Live Leaderboards, Then Tested It on My Own Prompts* (Dec 10, 2026).

Two experiments:

1. **Price shortlist** (`shortlist.py`). Pulls every model's live price and context length from OpenRouter's public models API (no key), prices one assumed chat turn (2,000 input tokens, 300 output tokens), and keeps models under $5 per 1,000 turns with at least 128K context.
2. **Leaderboard vs my test** (`eval_gemini.py`, `analyze.py`). Runs 30 fixed chat-style prompts, 3 times each, on three Gemini models and records time to first answer token, total time, billed tokens (thinking included), cost and a rule-based quality check. Then compares that with what Artificial Analysis and LMArena say about the same models.

## Documented numbers I checked

| Claim | Source | What I measured | Match? |
|---|---|---|---|
| Gemini 3.8 Flash costs $0.75 / $3.75 per 1M tokens | [Google pricing](https://ai.google.dev/gemini-api/docs/pricing), [Artificial Analysis](https://artificialanalysis.ai/models/gemini-3-8-flash) | OpenRouter's API lists $0.825 / $4.125 (10% higher). Google's page also says it doubles to $1.50 / $7.50 on 2027-01-01 | No (OpenRouter differs) |
| Time to first answer token: 3.5 Flash-Lite 4.08 s, 3.8 Flash (High) 27.07 s, 4 Hydrogen (Xhigh) 46.08 s | [Artificial Analysis](https://artificialanalysis.ai/leaderboards/models) | Medians on my short chat prompts at default effort: 0.59 s, 4.28 s, 2.92 s | Order of the two reasoning models flips; AA ran both at higher effort on much harder tasks |
| Intelligence Index: Hydrogen 54, 3.8 Flash 31, Flash-Lite 12 | Artificial Analysis | Pass rate 100%, 100%, 96.7% | My test is too easy to separate the top two; it only catches Flash-Lite on one prompt |
| LMArena text: 3.8 Flash (High) rank 11, score 1,498; Hydrogen outside the top 15 | [LMArena](https://lmarena.ai/leaderboard/text) | No quality gap between them on my prompts | Neither confirmed nor refuted |
| Output price includes thinking tokens | Google pricing | Thinking was 97.5% (3.8 Flash) and 97.2% (Hydrogen) of billed output tokens | Yes, and it dominates the bill |

All leaderboard values I used are in `results/leaderboards_2026-12-01.json`.

## Results (run 2026-12-01, N = 90 calls per model: 30 prompts × 3 repeats)

| Model (API id) | Pass rate | TTFAT median | TTFAT p90 | Mean thinking tokens | Mean answer tokens | Cost per 1,000 turns |
|---|---|---|---|---|---|---|
| gemini-3.5-flash-lite | 87/90 (96.7%) | 0.59 s | 0.78 s | 0 | 5.3 | $0.0246 |
| gemini-3.8-flash | 90/90 (100%) | 4.28 s | 9.85 s | 213.1 | 5.5 | $0.8482 |
| gemini-4-hydrogen | 90/90 (100%) | 2.92 s | 4.78 s | 219.9 | 6.4 | $1.8095 |

Correct **and** first answer token within the budget (from `analyze.py`):

| Model | within 1 s | within 2 s | within 5 s | Cost per 1,000 qualified answers (2 s budget) |
|---|---|---|---|---|
| gemini-3.5-flash-lite | 85/90 | 86/90 | 86/90 | $0.0257 |
| gemini-3.8-flash | 0/90 | 0/90 | 57/90 | none qualified |
| gemini-4-hydrogen | 0/90 | 14/90 | 81/90 | $11.63 |

Flash-Lite's 3 failures are all one prompt (`i06`: say good night without the letter "e"). Its slowest call (7.74 s) was the very first call of the run.

Price shortlist (`results/shortlist_summary_2026-12-01.json`): 469 models in the API, 293 chat candidates after filters, 203 under the $5 per 1,000 turns ceiling. With list prices and the assumed turn, Hydrogen costs 3.9× Flash-Lite ($5.25 vs $1.35). Measured, with thinking tokens billed, it cost 73.6× ($1.8095 vs $0.0246).

## How quality is checked

No LLM judge. Each prompt in `prompts.json` has a rule: 10 maths questions and 10 stable facts are checked by regex on the expected answer; 10 instruction-following prompts are checked by code (word count, valid JSON with keys, all lowercase, four plain lines, exact yes/no, no letter "e", no punctuation, an integer 1–10, two sentences). This is deliberately simple and it is easy: it shows whether a model follows short chat instructions, not how smart it is.

## Rerun

```
pip install -r requirements.txt
python shortlist.py                          # no key needed
set GEMINI_API_KEY=...                       # PowerShell: $env:GEMINI_API_KEY="..."
python eval_gemini.py --repeats 3            # 270 calls, about 17 minutes, about $0.25
python analyze.py results/gemini_runs_<date>.jsonl
```

## Setup

- Date run: 2026-12-01, evening, over a home internet connection, so latency includes the network round trip to Google.
- Machine: Windows 11 laptop (AMD CPU). No GPU used.
- Python 3.11.5, google-genai 1.13.0, requests 2.32.3.
- Models: `gemini-3.5-flash-lite`, `gemini-3.8-flash`, `gemini-4-hydrogen` on the Gemini Developer API, default thinking settings, system prompt: "You are a helpful assistant in a consumer chat app. Be friendly and brief." Calls were sequential and interleaved across models.
- API spend for the full run: $0.24 (sum of `total_cost_usd` in the summary).

## Files

- `shortlist.py`, `eval_gemini.py`, `analyze.py`, `prompts.json`
- `results/openrouter_models_2026-12-01.json`: raw OpenRouter API snapshot
- `results/shortlist_2026-12-01.csv`, `results/shortlist_summary_2026-12-01.json`
- `results/gemini_runs_2026-12-01.jsonl`: every call, with the reply text
- `results/gemini_summary_2026-12-01.json`, `results/gemini_qualified_2026-12-01.json`
- `results/leaderboards_2026-12-01.json`: leaderboard values copied by hand that day
- `results/eval_stdout.log`: console log of the run

## Limits

30 short prompts are not a product eval. Single-turn only, English only, no long context, no prompt caching. Latency is from one location on one evening. Thinking effort was left at each model's default; a chat app would likely tune it down.
