# 04: Why does every AI answer cost money?

Code and raw results for the Medium post *Why Does Every AI Answer Cost Money? Even "Thanks" Does* (Dec 8, 2026).

## What this measures

1. How many tokens an ordinary everyday question and its answer really use. I sent five normal questions (boiling an egg, declining a wedding invite, why the sky is blue, a quick dinner idea, a wine stain) to a cheap Gemini model and recorded the token counts the API reports for billing.
2. Whether the common rule of thumb holds. [OpenAI's token help page](https://help.openai.com/en/articles/4936856-understanding-and-counting-tokens) says 1 token is about 4 characters, or about 0.75 words, for English.
3. What happens to input tokens over a chat. The same five questions were sent as one chat, then "thanks!" as turn 6.
4. What those sizes cost at public list prices on four models (`calc.py`), plus a modeled 20-turn chat (`scenarios.py`).

## Setup

- Model measured: `gemini-3.5-flash-lite` via the Gemini Developer API, default settings (no system prompt, no max-token cap, default thinking).
- SDK: `google-genai` 1.13.0. Python 3.11.5 on Windows 11. No GPU used; API only.
- Date run: 2026-12-01 (UTC start time is in `results/summary.json`).
- Repeats: each single question asked 3 times (N=15 calls); the six-turn chat run 3 times (N=3 per turn).
- Key: read from the `GEMINI_API_KEY` environment variable. Never printed or saved.

## Rerun

```
pip install -r requirements.txt
python -m pytest test_calc.py     # checks the calculator math
python measure.py --repeats 3     # calls Gemini, writes results/
python scenarios.py               # modeled 20-turn chat, writes results/scenarios.json
python calc.py 13 525             # price any size on all four models
python calc.py 13 525 --turns 20  # same, as a 20-turn chat (no caching)
```

## Results

### Rule of thumb vs measured (answer text, N=15)

| | Docs say | Measured median | p90 | Match? |
|---|---|---|---|---|
| Characters per token | ~4 | 3.93 | 4.54 | Yes |
| Words per token | ~0.75 | 0.70 | 0.79 | Close (slightly fewer words per token) |

Caveat: the rule of thumb is from OpenAI's docs; the counts are from Gemini's tokenizer. Each vendor's tokenizer counts a little differently.

### One ordinary question (N=15)

| | Median | p90 |
|---|---|---|
| Input tokens (the question) | 13 | 17 |
| Answer tokens | 525 | 757 |
| Answer words | 354 | 524 |
| Thinking tokens | 0 | 0 |

Median question (13 in, 525 out) priced on each model, in cents:

| Model | In $/1M | Out $/1M | Cents | Price source |
|---|---|---|---|---|
| Gemini 3.5 Flash-Lite | 0.30 | 2.50 | 0.132 | [ai.google.dev](https://ai.google.dev/gemini-api/docs/pricing) |
| Gemini 3.8 Flash | 0.75 | 3.75 | 0.198 | [ai.google.dev](https://ai.google.dev/gemini-api/docs/pricing) |
| Claude Sonnet 5.5 | 2.00 | 10.00 | 0.528 | [anthropic](https://platform.claude.com/docs/en/about-claude/pricing) |
| Claude Fable 5.2 | 8.00 | 40.00 | 2.110 | [anthropic](https://platform.claude.com/docs/en/about-claude/pricing) |

Only the Flash-Lite row was actually called. The other rows apply list prices to Gemini's token counts, so treat them as estimates. (Anthropic's pricing page notes its newer tokenizer produces about 30% more tokens for the same text.)

### Input tokens per turn of one chat (N=3 per turn)

| Turn | Message | Median input tokens | p90 |
|---|---|---|---|
| 1 | egg question | 13 | 13 |
| 2 | wedding invite | 281 | 323 |
| 3 | sky blue | 912 | 917 |
| 4 | dinner idea | 1,134 | 1,138 |
| 5 | wine stain | 1,624 | 1,704 |
| 6 | "thanks!" | 2,176 | 2,274 |

Each turn's input equals the previous turn's input plus the previous answer plus the new message (see `results/chats.jsonl`). On Flash-Lite list prices, the turn-6 "thanks!" cost a median 0.073 cents vs 0.064 cents for the turn-1 question.

### Modeled 20-turn chat (`results/scenarios.json`)

Using the measured medians (13-token question, 525-token answer, 32-token reply to "thanks!"), no caching, Claude Sonnet 5.5 list prices: turn 20 reads 10,235 tokens and costs 2.57 cents; the whole chat costs 31.0 cents vs 10.6 cents for the same 20 questions asked fresh; a "thanks!" after 20 turns rereads 10,760 tokens and costs 2.18 cents, 4.1x the first question.

## Spend

The full run cost about $0.04 at Flash-Lite list prices (`experiment_spend_usd_at_list_price` in `summary.json`).

## Files

- `calc.py`: price table and cost functions. `test_calc.py`: tests for it.
- `measure.py`: the Gemini experiment. `scenarios.py`: modeled chats from the measured sizes.
- `results/singles.jsonl`, `results/chats.jsonl`: every call, with token counts and answer text. `results/summary.json`, `results/scenarios.json`: the numbers above.
