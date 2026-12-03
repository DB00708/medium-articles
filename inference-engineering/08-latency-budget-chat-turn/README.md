# 08 · 250 Tokens a Second, and Your User Still Stares at a Blank Bubble

Code and raw results for the Medium post "250 Tokens a Second, and Your User Still Stares at a Blank Bubble" (Dec 17, 2026), on the latency budget of one chat turn.

## What this measures

One chat turn, split into the stages I could time from outside a real app:

1. **Gemini API, streaming** (`time_gemini.py`): for each call, a fresh DNS lookup, TCP connect and TLS handshake to `generativelanguage.googleapis.com`, then a streamed request on a warm connection, timing time to first token (TTFT), total time, decode speed from the second chunk on, and every chunk's arrival time with its cumulative token count.
2. **A local model on one GPU** (`time_local.py`): prefill (one forward pass over the prompt) and decode (128 greedy tokens from the KV cache), timed separately with CUDA synchronised, at four prompt lengths. No network at all.

Not measured, because there is no app server in this test: auth, retrieval/context assembly, client rendering, moderation and saving.

## Documented numbers I tried to replicate

From [Artificial Analysis](https://artificialanalysis.ai/methodology/performance-benchmarking) (independent benchmarker; runs from Google Cloud Run `us-central1`, every 6 h for live models and every 18 h for deprecated ones, headline = average of workloads over 5 days). Output Speed is defined over the full request, from sending it to the final token, so it includes TTFT.

| Model (non-reasoning) | AA Time to First Answer Token | AA Output Speed | My TTFT, short / long prompt (median) | My whole-request tok/s (median) | My decode tok/s from 2nd chunk (median) |
|---|---|---|---|---|---|
| Gemini 2.5 Flash-Lite | 0.35 s | 265 tok/s | 0.64 s / 0.79 s | 126 / 112 | 250 / 235 |
| Gemini 2.5 Flash | 0.63 s | 166 tok/s | 0.70 s / 0.87 s | 109 / 103 | 181 / 199 |

AA figures from https://artificialanalysis.ai/models/gemini-2-5-flash-lite and https://artificialanalysis.ai/models/gemini-2-5-flash, read Dec 2, 2026 (non-reasoning variant; rolling 5-day averages; both pages mark the models deprecated).

Did it replicate? TTFT for 2.5 Flash roughly yes (0.63 s vs 0.70 s). TTFT for Flash-Lite no: mine is 0.64 s against their 0.35 s, nearly double, from a different network location (they run from Google Cloud Run `us-central1`, I ran from a home connection). Output Speed no (126 vs 265 for Flash-Lite, 109 vs 166 for Flash), although both sides count from sending the request. My answers are about 141 tokens, so the 641 ms first-token wait is over half of the request. Part of the gap is answer length, but I cannot see the length of their workloads. Length alone cannot explain all of it for Flash-Lite: even an endless answer would top out near my decode speed of 250 tok/s, under their 265. Their headline is a 5-day mean over several workloads and I cannot pull those apart.

## Results

Run date: 2026-12-01. Gemini 15:29 to 15:35 UTC, local 15:54 to 16:07 UTC. N = 30 per row after one discarded warm-up. Tail = p90 for times, p10 for speeds (the slow end).

### Gemini API (thinking budget 0, max 400 output tokens)

| Model | Prompt | N | TCP ms | TLS ms | TTFT ms | Total ms | Decode tok/s (from 2nd chunk) | Whole-request tok/s |
|---|---|---|---|---|---|---|---|---|
| gemini-2.5-flash | short (~30 in) | 30 | 10 (p90 31) | 70 (p90 81) | 696 (p90 809) | 1493 (p90 1700) | 181 (p10 171) | 109 (p10 101) |
| gemini-2.5-flash | long (~11370 in) | 30 | 11 (p90 32) | 70 (p90 81) | 873 (p90 933) | 1639 (p90 1838) | 199 (p10 178) | 103 (p10 93) |
| gemini-2.5-flash-lite | short (~30 in) | 30 | 9 (p90 29) | 59 (p90 76) | 641 (p90 709) | 1118 (p90 1238) | 250 (p10 208) | 126 (p10 115) |
| gemini-2.5-flash-lite | long (~11370 in) | 30 | 10 (p90 27) | 58 (p90 66) | 789 (p90 1231) | 1452 (p90 1862) | 235 (p10 203) | 112 (p10 90) |

Streaming shape (all non-warm-up runs): the first chunk carries 1 to 6 tokens and a second chunk arrives within milliseconds (median gap 0.4 to 1.9 ms), bringing the count to 17 to 26; after that, chunks carry a median of 48 tokens. A 150-token answer arrives in about four chunks.

| Model | Gap between chunks ms | Tokens per chunk | DNS ms (OS cache) |
|---|---|---|---|
| gemini-2.5-flash | 238 (p90 299) | 48 | 0.8 |
| gemini-2.5-flash-lite | 182 (p90 255) | 48 | 0.8 |

(Flash-Lite pools both prompts; per prompt it is 161 ms short and 188 ms long. Per-prompt first-chunk token counts are in `results/summary.md`.)

### Local: Qwen2.5-1.5B-Instruct, fp16, SDPA attention, RTX 3070 Laptop GPU (8 GB)

| Prompt tokens | N | Prefill ms | Decode tok/s | Total ms (128 out) |
|---|---|---|---|---|
| 56 | 30 | 35.7 (p90 37.2) | 27.6 (p10 27.4) | 4643 (p90 4681) |
| 2757 | 30 | 404.1 (p90 427.6) | 27.5 (p10 27.0) | 5031 (p90 5112) |
| 5436 | 30 | 1184.4 (p90 1225.0) | 28.2 (p10 27.9) | 5684 (p90 5742) |
| 11396 | 30 | 3139.7 (p90 3184.8) | 19.5 (p10 19.4) | 9655 (p90 9720) |

Decode here is a plain Python loop through Hugging Face `transformers`, one token per forward call, no CUDA graphs or batching, so it is slow by serving-engine standards. Prefill is the honest part of this table.

## Rerun

```bash
pip install -r requirements.txt
export GEMINI_API_KEY=...            # never printed or saved
python time_gemini.py --models gemini-2.5-flash-lite gemini-2.5-flash --n 30
python time_local.py --n 30          # needs a CUDA GPU; takes ../.gpu.lock while running
python summarize.py > results/summary.md
```

Spend for both Gemini passes (v1 + v2): about 1.5M input tokens and 40k output tokens, roughly $0.35 at Google's listed paid-tier prices.

## Files

- `prompts.py`: short prompt (~30 tokens) and synthetic long prompt (~11.4k Gemini tokens). A random nonce at the start of every prompt keeps provider prefix caches from serving repeats.
- `time_gemini.py`, `time_local.py`, `summarize.py`: the code.
- `results/gemini_runs.jsonl`: one line per Gemini call, including `chunk_log` (seconds since send, cumulative tokens).
- `results/local_runs.jsonl`: one line per local run.
- `results/summary.json`, `results/summary.md`: medians and tails used in the post.
- `results/*_console.log`: console output of each run.
- `results/gemini_runs_v1_superseded.jsonl`: first pass. Its decode formula counted the first chunk's tokens as decoded after the first chunk; v2 logs per-chunk token counts. Kept for transparency, not used in the post. The first formula over-credited decode: Flash-Lite short read 286 tok/s on it against 250 from the second chunk (`summary.md` has both columns). The post uses the second-chunk figure.

## Environment

Windows 11, Python 3.11.5, NVIDIA driver 552.44, home internet connection. Versions in `requirements.txt`. The Gemini responses reported `model_version` equal to the requested model name on every call.
