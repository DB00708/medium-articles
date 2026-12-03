# 05: KV cache, explained with one four-turn chat

Code and raw results for the Medium post "The KV cache, explained with one four-turn chat about fried rice" (Dec 9, 2026).

## What this measures

1. **The formula.** KV cache bytes per token = layers × KV heads × head_dim × 2 (K and V) × bytes per value. `kv_calc.py` reads any model's `config.json` and applies it. With `--article` it reproduces every Qwen3-8B number in the post.
2. **Formula vs a real GPU.** `measure_kv.py` runs the post's four user messages through Qwen2.5-1.5B-Instruct on a laptop GPU. After each turn it measures the real K/V tensor bytes and how much `torch.cuda.memory_allocated()` drops when the cache is deleted, and compares both with the formula. It also times full re-prefill against prefill of only the new tokens (prefix reuse), and sweeps prompt length from 512 to 16,384 tokens.

Documented numbers checked:
- Qwen3-8B [config.json](https://huggingface.co/Qwen/Qwen3-8B/blob/main/config.json): 36 layers, 8 KV heads, head_dim 128, bfloat16, so 147,456 bytes per token.
- Qwen2.5-1.5B-Instruct [config.json](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/blob/main/config.json): 28 layers, 2 KV heads, head_dim 1536/12 = 128, run in fp16, so 28,672 bytes per token.

## Results

Formula vs measured, Qwen2.5-1.5B-Instruct, fp16, greedy decoding, replies capped at 300 tokens (`results/measure_Qwen2.5-1.5B-Instruct.json`):

| Turn | Prompt tokens | Generated | Tokens in cache | Formula (bytes) | K/V tensors (bytes) | Freed on delete (bytes) | Peak above weights (bytes) |
|---|---|---|---|---|---|---|---|
| 1 | 51 | 259 | 309 | 8,859,648 | 8,859,648 | 8,859,648 | 57,098,752 |
| 2 | 328 | 300 | 627 | 17,977,344 | 17,977,344 | 17,977,344 | 318,958,080 |
| 3 | 644 | 300 | 943 | 27,037,696 | 27,037,696 | 27,037,696 | 616,864,768 |
| 4 | 968 | 140 | 1,107 | 31,739,904 | 31,739,904 | 31,739,904 | 922,926,592 |

The cache holds prompt + generated − 1 tokens (the last generated token's K/V is never computed). Memory numbers are deterministic (greedy decoding), so they come from one run.

Peak memory is dominated by logits, not the cache: transformers 4.44 computes logits for every prompt position and upcasts them to fp32 (`logits = logits.float()` in `Qwen2ForCausalLM.forward`). For turn 4: 968 × 151,936 × (2 + 4) bytes ≈ 882 MB.

Prefill timing, N = 10 per cell after one warm-up (milliseconds):

| Turn | Prompt tokens | Full prefill median / p90 | Reused prefix | New tokens | New-only prefill median / p90 |
|---|---|---|---|---|---|
| 1 | 51 | 66.7 / 80.7 | | | |
| 2 | 328 | 62.8 / 66.8 | 311 | 17 | 66.5 / 77.0 |
| 3 | 644 | 101.3 / 102.1 | 630 | 14 | 62.0 / 70.4 |
| 4 | 968 | 143.0 / 151.1 | 946 | 22 | 63.1 / 78.8 |

At small prompts, prefix reuse saves nothing on this setup: fixed per-layer overhead in eager PyTorch (about 60 ms) dominates.

Length sweep (base model forward, no logits):

| Tokens | Formula (bytes) | K/V tensors | Allocated delta | Peak above start |
|---|---|---|---|---|
| 512 | 14,680,064 | 14,680,064 | 14,680,064 | 49,549,312 |
| 1,024 | 29,360,128 | 29,360,128 | 29,360,128 | 98,050,048 |
| 2,048 | 58,720,256 | 58,720,256 | 58,720,256 | 197,148,672 |
| 4,096 | 117,440,512 | 117,440,512 | 146,800,640 | 417,366,016 |
| 8,192 | 234,881,024 | 234,881,024 | 234,881,024 | 776,011,776 |
| 16,384 | 469,762,048 | 469,762,048 | 469,762,048 | 1,552,023,552 |

The 4,096-token allocated delta is 29,360,128 bytes above the cache. Not explained.

Article numbers for Qwen3-8B (`results/calculator_qwen3_8b_article.json`, token counts from `results/qwen3_8b_token_counts.json`): 1,757 tokens at the end of turn 4 = 259,080,192 bytes; with an assumed 80 GB × 0.9 budget, 16,381,470,720 bytes of weights and a guessed 3 GB overhead, about 203 such chats fit, or 10 users at 32,768 tokens.

## Rerun

```
pip install -r requirements.txt          # plus a CUDA build of torch 2.5.1
python kv_calc.py Qwen/Qwen3-8B --article
python measure_kv.py --model Qwen/Qwen2.5-1.5B-Instruct --repeats 10
```

`count_qwen3_tokens.py` needs `tokenizers>=0.21` (Qwen3's tokenizer file does not load in 0.19), so it runs in its own venv:

```
python -m venv .venv-count
.venv-count/Scripts/pip install -r requirements-count.txt
.venv-count/Scripts/python count_qwen3_tokens.py
```

`measure_kv.py` takes `../.gpu.lock` before using the GPU (shared machine) and removes it when done.

## Run details

- Date: 2026-12-01
- Hardware: NVIDIA GeForce RTX 3070 Laptop GPU, 8 GB, Windows 11
- Software: Python 3.11, torch 2.5.1+cu121, transformers 4.44.0, sdpa attention
- Models: Qwen/Qwen2.5-1.5B-Instruct (revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306), Qwen/Qwen3-8B (config, tokenizer and safetensors index only)

## Files

- `chat.py`: the four user messages and the hand-written replies used in the post
- `kv_calc.py`: the calculator
- `count_qwen3_tokens.py`: token counts for the post's Qwen3-8B table
- `measure_kv.py`: the GPU experiment
- `results/`: raw JSON from the runs above
