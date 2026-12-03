"""Prefill vs decode on a local GPU, with no network in the way.

For each prompt length: one timed forward pass over the whole prompt (prefill, which
produces the first token), then a greedy loop that generates --decode tokens one at a
time from the KV cache (decode). CUDA is synchronised around every timer.

Usage:
  python time_local.py --n 30
Takes the shared GPU lock at ../.gpu.lock. Writes results/local_runs.jsonl.
"""
import argparse
import json
import os
import time
from datetime import datetime, timezone

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from prompts import long_prompt, short_prompt

LOCK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".gpu.lock")


def take_lock():
    while True:
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, b"08-latency-budget-chat-turn")
            os.close(fd)
            return
        except FileExistsError:
            print("GPU busy, waiting 30 s")
            time.sleep(30)


def sync_time():
    torch.cuda.synchronize()
    return time.perf_counter()


@torch.inference_mode()
def one_run(model, ids, n_decode):
    t0 = sync_time()
    out = model(ids, use_cache=True)
    nxt = out.logits[:, -1:].argmax(-1)
    t1 = sync_time()  # first token exists here: prefill = TTFT with no network
    past = out.past_key_values
    for _ in range(n_decode - 1):
        out = model(nxt, past_key_values=past, use_cache=True)
        past = out.past_key_values
        nxt = out.logits[:, -1:].argmax(-1)
    t2 = sync_time()
    return {"prefill_s": t1 - t0, "decode_s": t2 - t1,
            "decode_tok_s": (n_decode - 1) / (t2 - t1), "total_s": t2 - t0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--decode", type=int, default=128)
    ap.add_argument("--out", default="results/local_runs.jsonl")
    args = ap.parse_args()

    tok = AutoTokenizer.from_pretrained(args.model)
    # Prompt sizes: the same short and long prompts as the API run, plus two in between.
    sizes = {"short": short_prompt(), "log_100": long_prompt(100),
             "log_200": long_prompt(200), "long": long_prompt(420)}
    encoded = {}
    for name, text in sizes.items():
        msgs = [{"role": "user", "content": text}]
        encoded[name] = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt")

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    take_lock()
    try:
        model = AutoModelForCausalLM.from_pretrained(
            args.model, torch_dtype=torch.float16, attn_implementation="sdpa").cuda().eval()
        gpu = torch.cuda.get_device_name(0)
        with open(args.out, "a", encoding="utf-8") as f:
            for name, ids in sorted(encoded.items(), key=lambda kv: kv[1].shape[1]):
                ids = ids.cuda()
                for i in range(args.n + 1):  # run 0 is warm-up (CUDA kernels, allocator)
                    row = {"model": args.model, "gpu": gpu, "prompt": name,
                           "input_tokens": ids.shape[1], "decode_tokens": args.decode,
                           "run": i, "warmup": i == 0,
                           "utc": datetime.now(timezone.utc).isoformat()}
                    row.update(one_run(model, ids, args.decode))
                    f.write(json.dumps(row) + "\n")
                    print(name, ids.shape[1], i, round(row["prefill_s"], 4), round(row["decode_tok_s"], 1))
    finally:
        os.remove(LOCK)


if __name__ == "__main__":
    main()
