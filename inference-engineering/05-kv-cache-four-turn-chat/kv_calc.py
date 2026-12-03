"""KV cache size calculator: reads a model's config.json and prints bytes per token.

    python kv_calc.py Qwen/Qwen3-8B                 # a Hugging Face repo id
    python kv_calc.py path/to/config.json --tokens 1757 32768
    python kv_calc.py Qwen/Qwen3-8B --article       # reproduce every number in the article

Formula: layers x KV heads x head_dim x 2 (K and V) x bytes per value.
"""
import argparse
import json
from pathlib import Path

DTYPE_BYTES = {"float32": 4, "float16": 2, "bfloat16": 2, "fp8": 1, "int8": 1}
HERE = Path(__file__).parent


def load_config(model):
    path = Path(model)
    if not path.exists():
        from huggingface_hub import hf_hub_download
        path = Path(hf_hub_download(model, "config.json"))
    return json.loads(path.read_text())


def kv_bytes_per_token(cfg, kv_dtype=None):
    cfg = cfg.get("text_config", cfg)  # multimodal configs nest the LLM
    layers = cfg["num_hidden_layers"]
    q_heads = cfg["num_attention_heads"]
    kv_heads = cfg.get("num_key_value_heads") or q_heads
    head_dim = cfg.get("head_dim") or cfg["hidden_size"] // q_heads
    nbytes = DTYPE_BYTES[kv_dtype or cfg.get("torch_dtype", "bfloat16")]
    return {"layers": layers, "q_heads": q_heads, "kv_heads": kv_heads, "head_dim": head_dim,
            "bytes_per_value": nbytes, "bytes_per_token": layers * kv_heads * head_dim * 2 * nbytes,
            "bytes_per_token_if_full_mha": layers * q_heads * head_dim * 2 * nbytes}


def article_numbers(model, info, gpu_gb, util, overhead_gb):
    """Everything the article states about Qwen3-8B, computed from config + token counts."""
    from huggingface_hub import hf_hub_download
    weights = json.loads(Path(hf_hub_download(model, "model.safetensors.index.json")).read_text())["metadata"]["total_size"]
    counts = json.loads((HERE / "results" / "qwen3_8b_token_counts.json").read_text())["turns"]
    bpt = info["bytes_per_token"]

    turns = [{**t, "kv_bytes": t["tokens_in_cache_at_end"] * bpt} for t in counts]
    final_tokens = turns[-1]["tokens_in_cache_at_end"]
    budget = gpu_gb * 1e9 * util - weights - overhead_gb * 1e9
    prefill_no_reuse = sum(t["prefill_tokens"] for t in turns)
    prefill_reuse = turns[0]["prefill_tokens"] + sum(
        turns[i]["prefill_tokens"] - turns[i - 1]["tokens_in_cache_at_end"] for i in range(1, len(turns)))
    return {
        "turns": turns,
        "weights_bytes": weights,
        "gpu_assumptions": {"gpu_gb": gpu_gb, "utilization": util, "overhead_gb_guess": overhead_gb},
        "kv_budget_bytes": budget,
        "kv_budget_tokens": budget / bpt,
        "chats_that_fit_at_final_length": budget / (final_tokens * bpt),
        "bytes_per_user_at_32768": 32768 * bpt,
        "users_that_fit_at_32768": budget / (32768 * bpt),
        "full_mha_chat_bytes": final_tokens * info["bytes_per_token_if_full_mha"],
        "full_mha_chats_that_fit": budget / (final_tokens * info["bytes_per_token_if_full_mha"]),
        "prefill_tokens_no_reuse": prefill_no_reuse,
        "prefill_tokens_perfect_prefix_reuse": prefill_reuse,
        "slab_waste_fraction_32768": 1 - final_tokens / 32768,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model", help="HF repo id or path to config.json")
    ap.add_argument("--tokens", type=int, nargs="*", default=[])
    ap.add_argument("--kv-dtype", choices=DTYPE_BYTES, help="override (e.g. fp8 KV cache)")
    ap.add_argument("--article", action="store_true")
    ap.add_argument("--gpu-gb", type=float, default=80)
    ap.add_argument("--util", type=float, default=0.9)
    ap.add_argument("--overhead-gb", type=float, default=3)
    args = ap.parse_args()

    info = kv_bytes_per_token(load_config(args.model), args.kv_dtype)
    out = {"model": args.model, **info,
           "by_tokens": {t: t * info["bytes_per_token"] for t in args.tokens}}
    if args.article:
        out["article"] = article_numbers(args.model, info, args.gpu_gb, args.util, args.overhead_gb)
        (HERE / "results" / "calculator_qwen3_8b_article.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
