"""Run the four-turn chat on a real GPU and compare the KV cache formula with what PyTorch allocates.

    python measure_kv.py --model Qwen/Qwen2.5-1.5B-Instruct --repeats 10

Part 1, the chat: each turn re-sends the whole history (like a stateless chat API), generates a reply
greedily, then measures the cache: tensor bytes, the formula, and torch.cuda memory.
Part 2, prefill timing: per turn, time a full re-prefill vs. prefilling only the new tokens on top of
the previous turn's cache (what prefix caching saves). N repeats, median and p90.
Part 3, a length sweep: cache bytes vs. formula from 512 to 16,384 tokens.
"""
import argparse
import gc
import json
import os
import statistics
import time
from pathlib import Path

import torch
import transformers
from transformers import AutoModelForCausalLM, AutoTokenizer

from chat import USER_TURNS
from kv_calc import kv_bytes_per_token

HERE = Path(__file__).parent
LOCK = HERE.parent / ".gpu.lock"


def take_gpu_lock():
    while True:
        try:
            os.close(os.open(LOCK, os.O_CREAT | os.O_EXCL))
            return
        except FileExistsError:
            print("GPU lock held by another run, retrying in 30 s")
            time.sleep(30)


def kv_tensors(cache):
    if hasattr(cache, "key_cache"):  # DynamicCache
        return list(cache.key_cache) + list(cache.value_cache)
    return [t for layer in cache for t in layer[:2]]  # legacy tuple of (k, v)


def cache_len(cache):
    return kv_tensors(cache)[0].shape[-2]


def cache_bytes(cache):
    return sum(t.numel() * t.element_size() for t in kv_tensors(cache))


def mib(x):
    return round(x / 2**20, 2)


def timed(fn):
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    out = fn()
    torch.cuda.synchronize()
    return out, (time.perf_counter() - t0) * 1000


def p90(xs):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, round(0.9 * (len(xs) - 1)))]


@torch.no_grad()
def run(args):
    tok = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=torch.float16,
                                                 attn_implementation="sdpa").cuda().eval()
    info = kv_bytes_per_token(model.config.to_dict(), "float16")
    bpt = info["bytes_per_token"]
    torch.cuda.synchronize()
    weights_alloc = torch.cuda.memory_allocated()

    # Part 1: the chat
    messages, turns, ids_history = [], [], None
    for i, user in enumerate(USER_TURNS, 1):
        messages.append({"role": "user", "content": user})
        prompt_ids = tok.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt").cuda()

        # Is the re-rendered history token-identical to what the GPU held last turn?
        prefix_ok = None
        if ids_history is not None:
            n = ids_history.shape[1]
            prefix_ok = bool(prompt_ids.shape[1] >= n and torch.equal(prompt_ids[:, :n], ids_history))

        torch.cuda.reset_peak_memory_stats()
        out = model.generate(prompt_ids, attention_mask=torch.ones_like(prompt_ids), max_new_tokens=300,
                             do_sample=False, temperature=None, top_p=None, top_k=None,
                             return_dict_in_generate=True)
        torch.cuda.synchronize()
        peak = torch.cuda.max_memory_allocated()
        cache = out.past_key_values
        seq = out.sequences
        reply_ids = seq[:, prompt_ids.shape[1]:]
        reply = tok.decode(reply_ids[0], skip_special_tokens=True)

        n_cache = cache_len(cache)
        actual = cache_bytes(cache)
        alloc_with = torch.cuda.memory_allocated()
        reserved_with = torch.cuda.memory_reserved()
        del out, cache
        gc.collect()
        alloc_without = torch.cuda.memory_allocated()

        turns.append({
            "turn": i, "user": user, "reply": reply,
            "prefill_tokens": prompt_ids.shape[1], "generated_tokens": reply_ids.shape[1],
            "tokens_in_cache": n_cache,
            "formula_bytes": n_cache * bpt, "kv_tensor_bytes": actual,
            "allocated_delta_bytes_when_cache_freed": alloc_with - alloc_without,
            "peak_allocated_above_weights_bytes": peak - weights_alloc,
            "reserved_bytes_with_cache": reserved_with,
            "history_prefix_token_identical": prefix_ok,
        })
        print(f"turn {i}: cache {n_cache} tok, formula {mib(n_cache * bpt)} MiB, tensors {mib(actual)} MiB, "
              f"freed {mib(alloc_with - alloc_without)} MiB, peak+{mib(peak - weights_alloc)} MiB")
        messages.append({"role": "assistant", "content": reply})
        ids_history = seq
        torch.cuda.empty_cache()

    # Part 2: prefill timing, full re-prefill vs. only the new tokens
    timing, prev_full = [], None
    msgs = []
    for i, t in enumerate(turns, 1):
        msgs.append({"role": "user", "content": t["user"]})
        prompt = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt").cuda()
        full_ms, new_ms = [], []
        for _ in range(args.repeats + 1):  # first one is warm-up, dropped
            _, ms = timed(lambda: model(prompt, use_cache=True))
            full_ms.append(ms)
            if prev_full is not None:
                n = prev_full.shape[1]
                past = model(prompt[:, :n], use_cache=True).past_key_values
                _, ms = timed(lambda: model(prompt[:, n:], past_key_values=past, use_cache=True))
                new_ms.append(ms)
                del past
        full_ms = full_ms[1:]
        row = {"turn": i, "prompt_tokens": prompt.shape[1], "full_prefill_ms_median": statistics.median(full_ms),
               "full_prefill_ms_p90": p90(full_ms), "n": len(full_ms)}
        if new_ms:
            new_ms = new_ms[1:]
            row.update({"reused_prefix_tokens": prev_full.shape[1], "new_tokens": prompt.shape[1] - prev_full.shape[1],
                        "new_only_prefill_ms_median": statistics.median(new_ms), "new_only_prefill_ms_p90": p90(new_ms)})
        timing.append(row)
        print(row)
        msgs.append({"role": "assistant", "content": t["reply"]})
        prev_full = tok.apply_chat_template(msgs, return_tensors="pt")  # history incl. this reply
        torch.cuda.empty_cache()

    # Part 3: length sweep (base model only, so no 150k-vocab logits for every position)
    sweep = []
    filler = tok(" ".join([t["reply"] for t in turns]), return_tensors="pt").input_ids[0]
    for n in [512, 1024, 2048, 4096, 8192, 16384]:
        ids = filler.repeat(n // len(filler) + 1)[:n].unsqueeze(0).cuda()
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        before = torch.cuda.memory_allocated()
        try:
            past = model.model(ids, use_cache=True).past_key_values
        except torch.cuda.OutOfMemoryError:
            sweep.append({"tokens": n, "error": "OOM"})
            break
        torch.cuda.synchronize()
        row = {"tokens": n, "formula_bytes": n * bpt, "kv_tensor_bytes": cache_bytes(past),
               "allocated_delta_bytes": torch.cuda.memory_allocated() - before,
               "peak_above_before_bytes": torch.cuda.max_memory_allocated() - before}
        sweep.append(row)
        print(row)
        del past
        gc.collect()

    props = torch.cuda.get_device_properties(0)
    return {
        "date": time.strftime("%Y-%m-%d %H:%M"), "model": args.model, "dtype": "float16",
        "gpu": props.name, "gpu_total_bytes": props.total_memory,
        "torch": torch.__version__, "transformers": transformers.__version__,
        "config": info, "weights_allocated_bytes": weights_alloc,
        "chat": turns, "prefill_timing": timing, "length_sweep": sweep,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
    ap.add_argument("--repeats", type=int, default=10)
    args = ap.parse_args()
    take_gpu_lock()
    try:
        result = run(args)
    finally:
        os.remove(LOCK)
    out = HERE / "results" / f"measure_{args.model.split('/')[-1]}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, indent=2))
    print("wrote", out)


if __name__ == "__main__":
    main()
