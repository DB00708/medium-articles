"""Turn the raw .jsonl runs into median / p90 tables (results/summary.json and printed markdown).

Usage: python summarize.py
Warm-up runs (run 0) and failed runs are excluded and counted separately.
"""
import json
import statistics
from collections import defaultdict


def pct(xs, q):
    xs = sorted(xs)
    k = (len(xs) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
    except FileNotFoundError:
        return []


def add_second_chunk_decode(rows):
    """Decode speed measured from the SECOND chunk.

    Gemini sends the first two chunks almost together (0.3 to 60 ms apart), and together they
    already hold 17-26 tokens. Counting from the first chunk credits those near-instant tokens
    to decode. This metric starts the decode clock at the second chunk instead.
    """
    for r in rows:
        log = r.get("chunk_log")
        if not log or len(log) < 3:
            continue
        t1, n1 = log[1]
        r["decode2_tok_s"] = (r["output_tokens"] - n1) / (r["total_s"] - t1)
        r["second_chunk_gap_ms"] = (log[1][0] - log[0][0]) * 1000
        r["tokens_by_second_chunk"] = n1
    return rows


def summarise(rows, keys, fields, low_is_bad=()):
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in keys)].append(r)
    out = []
    for g, rs in groups.items():
        ok = [r for r in rs if not r.get("warmup") and "error" not in r]
        rec = dict(zip(keys, g))
        rec["n"] = len(ok)
        rec["errors"] = sum("error" in r for r in rs)
        for fld in fields:
            xs = [r[fld] for r in ok if r.get(fld) is not None]
            if not xs:
                continue
            # For speeds the bad tail is the slow end, so report p10 instead of p90.
            tail = pct(xs, 0.10) if fld in low_is_bad else pct(xs, 0.90)
            rec[fld] = {"median": statistics.median(xs), "tail": tail,
                        "tail_is": "p10" if fld in low_is_bad else "p90"}
        warm = [r for r in rs if r.get("warmup") and "error" not in r]
        if warm:
            rec["warmup_ttft_s" if "ttft_s" in warm[0] else "warmup_prefill_s"] = (
                warm[0].get("ttft_s", warm[0].get("prefill_s")))
        for extra in ("input_tokens", "model_version", "output_tokens", "chunks", "tokens_in_first_chunk"):
            vals = [r.get(extra) for r in ok if r.get(extra) is not None]
            if vals:
                rec[extra + "_seen"] = (sorted(set(vals)) if isinstance(vals[0], str)
                                        else statistics.median(vals))
        out.append(rec)
    return out


def fmt(rec, fld, scale=1.0, nd=0):
    if fld not in rec:
        return "-"
    m, t = rec[fld]["median"] * scale, rec[fld]["tail"] * scale
    return f"{m:.{nd}f} ({rec[fld]['tail_is']} {t:.{nd}f})"


def main():
    g = summarise(add_second_chunk_decode(load("results/gemini_runs.jsonl")), ["model", "prompt"],
                  ["dns_s", "tcp_s", "tls_s", "ttft_s", "total_s", "decode_tok_s", "decode2_tok_s",
                   "e2e_tok_s", "second_chunk_gap_ms", "tokens_by_second_chunk"],
                  low_is_bad=("decode_tok_s", "decode2_tok_s", "e2e_tok_s"))
    l = summarise(load("results/local_runs.jsonl"), ["model", "prompt"],
                  ["prefill_s", "decode_tok_s", "total_s"], low_is_bad=("decode_tok_s",))
    # Streaming shape: gaps between chunks after the first two (the first two arrive together).
    chunks = {}
    for r in load("results/gemini_runs.jsonl"):
        if r.get("warmup") or "chunk_log" not in r:
            continue
        c = chunks.setdefault(r["model"], {"gap_ms": [], "tokens_per_chunk": [], "dns_ms": []})
        log = r["chunk_log"]
        for (t0, n0), (t1, n1) in zip(log[1:], log[2:]):
            c["gap_ms"].append((t1 - t0) * 1000)
            c["tokens_per_chunk"].append(n1 - n0)
        c["dns_ms"].append(r["dns_s"] * 1000)
    chunk_summary = {m: {k: {"median": statistics.median(v), "p90": pct(v, 0.9), "n": len(v)}
                         for k, v in c.items()} for m, c in chunks.items()}
    with open("results/summary.json", "w", encoding="utf-8") as f:
        json.dump({"gemini": g, "local": l, "gemini_chunks": chunk_summary}, f, indent=2)

    print("| Model | Prompt | N | TCP ms | TLS ms | TTFT ms | Total ms | Decode tok/s (from 2nd chunk) "
          "| Decode tok/s (from 1st chunk, superseded) | Whole-request tok/s |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for r in sorted(g, key=lambda r: (r["model"], r["prompt"] != "short")):
        print(f"| {r['model']} | {r['prompt']} (~{r.get('input_tokens_seen', 0):.0f} in) | {r['n']} | "
              f"{fmt(r, 'tcp_s', 1000)} | {fmt(r, 'tls_s', 1000)} | {fmt(r, 'ttft_s', 1000)} | "
              f"{fmt(r, 'total_s', 1000)} | {fmt(r, 'decode2_tok_s')} | {fmt(r, 'decode_tok_s')} | "
              f"{fmt(r, 'e2e_tok_s')} |")
    print()
    print("| Model | Prompt | First chunk tokens (min-max) | 2nd chunk gap ms, median (max) | Tokens by 2nd chunk (min-max) |")
    print("|---|---|---|---|---|")
    rows = [r for r in add_second_chunk_decode(load("results/gemini_runs.jsonl")) if not r.get("warmup")]
    for key in sorted({(r["model"], r["prompt"]) for r in rows}, key=lambda k: (k[0], k[1] != "short")):
        rs = [r for r in rows if (r["model"], r["prompt"]) == key]
        f1 = [r["tokens_in_first_chunk"] for r in rs]
        gap = [r["second_chunk_gap_ms"] for r in rs]
        n2 = [r["tokens_by_second_chunk"] for r in rs]
        print(f"| {key[0]} | {key[1]} | {min(f1)}-{max(f1)} | {statistics.median(gap):.1f} ({max(gap):.1f}) | "
              f"{min(n2)}-{max(n2)} |")
    print()
    print("| Model | Prompt tokens | N | Prefill ms | Decode tok/s | Total ms (128 out) |")
    print("|---|---|---|---|---|---|")
    for r in sorted(l, key=lambda r: r.get("input_tokens_seen", 0)):
        print(f"| {r['model']} | {r.get('input_tokens_seen', 0):.0f} | {r['n']} | "
              f"{fmt(r, 'prefill_s', 1000, 1)} | {fmt(r, 'decode_tok_s', 1, 1)} | {fmt(r, 'total_s', 1000)} |")
    print()
    print("| Model | Gap between chunks ms | Tokens per chunk | DNS ms |")
    print("|---|---|---|---|")
    for m, c in sorted(chunk_summary.items()):
        print(f"| {m} | {c['gap_ms']['median']:.0f} (p90 {c['gap_ms']['p90']:.0f}) | "
              f"{c['tokens_per_chunk']['median']:.0f} | {c['dns_ms']['median']:.1f} |")


if __name__ == "__main__":
    main()
