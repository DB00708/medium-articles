# 09 · vLLM vs SGLang: The 3.1x Benchmark Had the Cache Switched Off

There is no code, no benchmark and no `results/` folder for this post. I did not run vLLM or SGLang. This README exists so nobody looks here for a measurement.

## What the post does instead

It counts, on paper, how much of one prompt each engine can reuse from its prefix cache, using each project's own docs and papers. Nothing in it comes from a GPU or an API call.

The example is a 232-token system prompt shared by two users:

- vLLM caches full blocks only. At a block size of 64 tokens, 232 tokens are three full blocks (3 x 64 = 192 tokens reused) and a 40-token tail that is recomputed on every request. At the older default of 16 tokens it is 14 full blocks (224 tokens reused).
- SGLang's default page size is 1 token, so all 232 tokens match.
- The most vLLM can lose to its block size is 63 tokens per request (the last partial block). The post's chart of recomputed tokens for prompts of 232, 500, 1,000, 2,000 and 4,000 tokens is this arithmetic (prompt length modulo block size), not a measurement.

Anyone can check that arithmetic by hand. The block sizes, the "we only cache full blocks" rule and the SGLang page size come from the sources the post links (vLLM design doc and v0.34.0 release notes, SGLang server arguments and the RadixAttention post). They were read for the post and can change; recheck them before you rely on them.

## What was NOT measured

- Throughput, latency, cache hit rate or cost on either engine. The post's only speed figures are other people's: SGLang's team reported up to 3.1x over vLLM 0.5.2 with the prefix cache off (July 2024); vLLM's team reported vLLM v0.6.0 ahead of SGLang v0.3.0 on H100 throughput (September 2024). Both are vendor claims and both are old.
- Current versions (vLLM v0.34.0, SGLang v0.5.23 at the time of writing). I did not run them.
- Eviction behaviour, cache-aware scheduling, or what a miss costs in dollars.
- SemiAnalysis's InferenceX results. The post says it did not read those curves.

## If you want a measurement

Replay your own traffic with one client against both servers. Both projects ship a shared-prefix load tester: `vllm bench serve --dataset-name prefix_repetition` and `python3 -m sglang.benchmark.serving` with `generated-shared-prefix`. For vLLM you can also compare the Prometheus counters `vllm:prefix_cache_queries` and `vllm:prefix_cache_hits` over an hour of traffic. I have not run any of these for this post.
