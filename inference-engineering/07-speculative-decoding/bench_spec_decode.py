"""Speculative decoding on one consumer GPU, with Hugging Face transformers.

Measures decode speed (new tokens per second) for a Qwen2.5 target model:
  - baseline: target model alone
  - draft:    target + Qwen2.5-0.5B-Instruct as assistant_model (assisted generation)
  - lookup:   target + prompt lookup decoding (prompt_lookup_num_tokens), no draft model

Across temperatures 0 / 0.7 / 1.0 and three prompt types (code, creative, summarise).
Also counts how many forward passes the target model ran, so we can report
"tokens per target pass" (the thing acceptance rate controls).

Usage:
    python bench_spec_decode.py --runs 5 --out results/run.json
"""

import argparse
import json
import os
import statistics
import time
from datetime import datetime, timezone

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

TARGET = "Qwen/Qwen2.5-1.5B-Instruct"
DRAFT = "Qwen/Qwen2.5-0.5B-Instruct"

ARTICLE = (
    "The city council met on Tuesday to vote on the new bike lane plan for Harbor Street. "
    "The plan adds a protected two-way bike lane on the north side of the street, removes 40 "
    "parking spaces, and lowers the speed limit from 30 to 25 miles per hour. Supporters said the "
    "street had 14 crashes involving cyclists last year and that the lane would make the route to "
    "the train station safer. Shop owners on Harbor Street said losing 40 parking spaces would hurt "
    "their business, and asked the council to delay the vote until a parking study is done. The "
    "council voted 5 to 2 to approve the plan, with an amendment that adds 20 short-term loading "
    "spaces on side streets. Construction is set to start in March and take about four months. "
    "The city will publish crash numbers for the street every six months after the lane opens."
)

PROMPTS = {
    "code": "Write a Python function is_palindrome(s) that ignores case and punctuation. "
    "Include a docstring and three assert-based tests. Output only the code.",
    "creative": "Write a short, strange story about a lighthouse keeper who collects lost sounds.",
    "summarise": "Summarise the following news article in 4 bullet points, reusing its wording "
    "where you can.\n\n" + ARTICLE,
}

MODES = ["baseline", "draft", "lookup", "draft_alone"]
TEMPS = [0.0, 0.7, 1.0]


class PassCounter:
    """Counts forward calls of the target model."""

    def __init__(self, model):
        self.n = 0
        model.register_forward_hook(self._hook)

    def _hook(self, module, args, output):
        self.n += 1


def gen_kwargs(mode, temp, draft_model, max_new_tokens):
    kw = dict(max_new_tokens=max_new_tokens)
    if temp == 0.0:
        kw.update(do_sample=False, temperature=None, top_p=None, top_k=None)
    else:
        kw.update(do_sample=True, temperature=temp, top_p=1.0, top_k=0)
    if mode == "draft":
        kw["assistant_model"] = draft_model
    elif mode == "lookup":
        kw["prompt_lookup_num_tokens"] = 10
    return kw


def one_run(model, tok, counter, inputs, kwargs, seed):
    torch.manual_seed(seed)
    counter.n = 0
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    out = model.generate(**inputs, **kwargs, pad_token_id=tok.eos_token_id)
    torch.cuda.synchronize()
    dt = time.perf_counter() - t0
    new = out.shape[1] - inputs["input_ids"].shape[1]
    return {"new_tokens": int(new), "seconds": dt, "tok_per_s": new / dt,
            "target_passes": counter.n, "tokens_per_target_pass": new / max(counter.n, 1)}


def p90(xs):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, round(0.9 * (len(xs) - 1)))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--max-new-tokens", type=int, default=200)
    ap.add_argument("--out", default="results/run.json")
    ap.add_argument("--prompts", default=",".join(PROMPTS))
    ap.add_argument("--modes", default="baseline,draft,lookup")
    ap.add_argument("--temps", default=",".join(str(t) for t in TEMPS))
    args = ap.parse_args()

    tok = AutoTokenizer.from_pretrained(TARGET)
    target = AutoModelForCausalLM.from_pretrained(TARGET, torch_dtype=torch.float16).cuda().eval()
    draft = AutoModelForCausalLM.from_pretrained(DRAFT, torch_dtype=torch.float16).cuda().eval()
    counter = PassCounter(target)

    cells = []
    modes = args.modes.split(",")
    temps = [float(t) for t in args.temps.split(",")]
    draft_counter = PassCounter(draft)
    for prompt_name in args.prompts.split(","):
        prompt = PROMPTS[prompt_name]
        text = tok.apply_chat_template([{"role": "user", "content": prompt}],
                                       tokenize=False, add_generation_prompt=True)
        inputs = tok(text, return_tensors="pt").to("cuda")
        for temp in temps:
            for mode in modes:
                kw = gen_kwargs(mode, temp, draft, args.max_new_tokens)
                # "draft_alone" runs the 0.5B draft by itself, to price one draft step against one target step
                m, cnt = (draft, draft_counter) if mode == "draft_alone" else (target, counter)
                one_run(m, tok, cnt, inputs, kw, seed=999)  # warm-up, not recorded
                runs = [one_run(m, tok, cnt, inputs, kw, seed=i) for i in range(args.runs)]
                tps = [r["tok_per_s"] for r in runs]
                tpp = [r["tokens_per_target_pass"] for r in runs]
                cell = {"prompt": prompt_name, "temperature": temp, "mode": mode,
                        "n": len(runs), "median_tok_per_s": statistics.median(tps),
                        "p90_tok_per_s": p90(tps),
                        "median_tokens_per_target_pass": statistics.median(tpp),
                        "runs": runs}
                cells.append(cell)
                print(f"{prompt_name:9s} T={temp:<3} {mode:8s} median {cell['median_tok_per_s']:6.1f} tok/s"
                      f"  tokens/pass {cell['median_tokens_per_target_pass']:.2f}", flush=True)

    # speedup vs baseline for the same prompt and temperature
    base = {(c["prompt"], c["temperature"]): c["median_tok_per_s"] for c in cells if c["mode"] == "baseline"}
    for c in cells:
        b = base.get((c["prompt"], c["temperature"]))
        c["speedup_vs_baseline"] = c["median_tok_per_s"] / b if b else None

    meta = {
        "date_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "gpu": torch.cuda.get_device_name(0),
        "torch": torch.__version__,
        "transformers": __import__("transformers").__version__,
        "target": TARGET, "draft": DRAFT, "dtype": "float16",
        "max_new_tokens": args.max_new_tokens, "runs_per_cell": args.runs,
        "prompt_lookup_num_tokens": 10, "batch_size": 1,
    }
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "prompts": PROMPTS, "cells": cells}, f, indent=2)
    print("wrote", args.out)


if __name__ == "__main__":
    main()
