# 07 · Speculative Decoding Made My LLM 31% Slower

Code and raw results for the Medium post "Speculative Decoding Made My LLM 31% Slower" (Dec 10, 2026). I measured speculative decoding in Hugging Face `transformers` on one laptop GPU and compared it with plain decoding.

## What it does

`bench_spec_decode.py` generates up to 200 new tokens from a target model, `Qwen/Qwen2.5-1.5B-Instruct` (fp16), and records decode speed (new tokens per second) and how many forward passes the target model ran, so you get tokens per target pass. Three modes:

- `baseline`: the target model alone.
- `draft`: the target plus `Qwen/Qwen2.5-0.5B-Instruct` as `assistant_model` (assisted generation).
- `lookup`: the target plus prompt lookup decoding (`prompt_lookup_num_tokens=10`), no second model.

Three prompts (`code`: a palindrome function with tests; `creative`: a short story; `summarise`: a 4-bullet news summary) at temperatures 0, 0.7 and 1.0, five runs per cell, batch size 1. Temperature 0 is greedy decoding. Every cell reports the median and p90 tokens per second, plus the speed relative to baseline (`speedup_vs_baseline`).

`run_with_lock.py` takes a shared GPU lock file (`../.gpu.lock`) before running the benchmark and always releases it. If you have the GPU to yourself, you can call `bench_spec_decode.py` directly.

## Setup

- NVIDIA GeForce RTX 3070 Laptop GPU (8 GB), torch 2.5.1+cu121, transformers 4.44.0, fp16, batch size 1 (recorded in the `meta` block of each results file; other pins in `requirements.txt`).
- Date run: 2026-12-01 UTC.
- No API keys. The first full run overlapped other jobs on the GPU (see below).

## Rerun

```bash
pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cu121
pip install -r requirements.txt
python run_with_lock.py --runs 5 --out results/run.json
```

`results/run_code_rerun.json` has the same settings with the prompt list restricted to `code`: add `--prompts code` and a new `--out` path to reproduce it. The first run takes the whole 27-cell grid, so allow time and keep the GPU free of other jobs: baseline speed moved a lot when it was not.

## Which file holds which number in the post

| Post says | File |
|---|---|
| Draft model: 11.6 target-model tokens per pass; 16 big-model passes for a 185-token answer; 16.4 vs 23.8 tokens/s, so 0.69x of baseline (the 31%) | `results/run_code_rerun.json`, code prompt, T=0 (`median_tok_per_s`, `median_tokens_per_target_pass`); console summary in `results/run_code_rerun.log` |
| One plain step 42.1 ms (runs 40.6 to 43.4); one draft-and-check round 705.2 ms (691.1 to 745.2); 16.8 plain steps per round | computed from the `runs` entries of the same cells (seconds divided by target passes, code, T=0) in `results/run_code_rerun.json` |
| 12 draft cells; in 4, baseline swung by more than 10% between runs, so they were dropped; in the other 8, draft ran at 0.60x to 0.69x of baseline | `results/run.json` (9 cells) plus `results/run_code_rerun.json` (3 draft cells); `speedup_vs_baseline` and the per-run values in `runs` |
| Prompt lookup: 1.37x on the news summary (34.1 vs 24.9 tokens/s); 1.17x on the palindrome prompt (27.9 vs 23.8, rerun); 0.92x on the creative story; 1.03x on the summary at T=1.0 | `results/run.json` (summary, creative) and `results/run_code_rerun.json` (code); `results/run.log`, `results/run_code_rerun.log` |
| First pass looked better for the draft model (1.06x on code); that baseline swung between 11.6 and 20.3 tokens/s on identical work, while the rerun's stayed between 23.1 and 24.6 | `results/run.json` and `results/run_code_rerun.json`, `runs` entries of the code baseline cells. The 1.06x is not used in the post |
| Creative prompt tokens per pass 2.74, 3.45, 3.39 at T=0, 0.7, 1.0 | `results/run.json`, `results/run.log` |

`results/smoke.json` is a one-run, 30-token smoke test of the grid. It is not used in the post.

## What was NOT measured, and caveats

- One GPU, batch size 1, one prompt per type, and a draft model only three times smaller than its target. The paper's draft models were about two orders of magnitude smaller. This is one library's implementation, not a verdict on the method.
- Acceptance rate was not logged. Tokens per target pass is the stand-in.
- No batched or loaded-server test. The vLLM figures in the post (1.5x and 2.8x at low load, slowdowns of 1.4x and 1.8x at high load, Llama3-70B on four H100s) are from the vLLM team's blog post, not from this code.
- The 705 ms draft-and-check round is not split between the 0.5B model's steps and library overhead: there is no clean draft-alone run on an idle GPU. `results/draft_alone.log` is a single 12.7 vs 17.4 tokens/s line from a run that overlapped other GPU work. It is unreliable and the post does not use it. `bench_spec_decode.py` has a `draft_alone` mode, but the command that produced that log was not saved and I have not rerun it.
- The GPU was shared with other jobs during the first full run. The data shows the baseline swinging (code, T=0: 13.6 tokens/s in the first run, 23.8 in the rerun) but not why. The post does not assert a cause.
- Why tokens per pass did not fall with temperature on the creative prompt is unexplained.

## Files

- `bench_spec_decode.py`: the benchmark. `run_with_lock.py`: GPU-lock wrapper.
- `results/run.json`, `results/run.log`: full 27-cell grid, 5 runs per cell (15:54 UTC).
- `results/run_code_rerun.json`, `results/run_code_rerun.log`: code prompt only, rerun (18:34 UTC).
- `results/smoke.json`, `results/draft_alone.log`: see above.
