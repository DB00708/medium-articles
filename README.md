# Inference engineering, measured

Code and raw results behind my Medium series on inference engineering (December 2026).
Every number in a post that says "I measured" comes from a script in this repo, with the raw output saved next to it.

Author: [Divyansh Bhatia on Medium](https://medium.com/@divyanshbhatiajm19)

| # | Article | Code and results |
|---|---|---|
| 01 | The AI story of the week (Dec 2) | no code |
| 02 | What is inference engineering? (Dec 3) | no code |
| 03 | Is your prompt caching actually working? (Dec 4) | [03-prompt-caching-check](03-prompt-caching-check/) |
| 04 | Why does every AI answer cost money? (Dec 8) | [04-why-ai-answers-cost-money](04-why-ai-answers-cost-money/) |
| 05 | KV cache, explained with one four-turn chat (Dec 9) | [05-kv-cache-four-turn-chat](05-kv-cache-four-turn-chat/) |
| 06 | Picking a model from a live leaderboard (Dec 10) | [06-model-from-live-leaderboard](06-model-from-live-leaderboard/) |
| 07 | Speculative decoding: when it helps (Dec 16) | [07-speculative-decoding](07-speculative-decoding/) |
| 08 | The latency budget of one chat turn (Dec 17) | [08-latency-budget-chat-turn](08-latency-budget-chat-turn/) |
| 09 | vLLM vs SGLang (Dec 23) | no benchmark run, see article |
| 10 | An inference bill, line by line (Dec 29) | [10-inference-bill-line-by-line](10-inference-bill-line-by-line/) |

## Setup

Python 3.11. Each folder has its own `requirements.txt` and a README with the exact command to rerun it.
API keys are read from environment variables (`GEMINI_API_KEY`). Nothing here contains a key.

Local GPU runs used one NVIDIA RTX 3070 Laptop GPU (8 GB).
