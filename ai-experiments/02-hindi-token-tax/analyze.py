"""Turn raw rows into per-language aggregates. Standard library only.
Usage: python3 -I analyze.py  -> results/summary.json + a printed table.
Inputs: results/token_counts.jsonl, results/generation.jsonl.  No API calls."""
import json, statistics as st
from collections import defaultdict

CTX = 1_000_000
# Vendor list prices, USD per 1M tokens, gemini-2.5-flash-lite, paid tier Standard.
# Source: https://ai.google.dev/gemini-api/docs/pricing  (fetched 2026-12-03)
PRICE_IN, PRICE_OUT = 0.10, 0.40
LANGS = ["en", "hi", "hinglish", "ta", "te", "bn", "mr", "ar", "ja", "es", "de"]

def q(v, p):  # quantile, inclusive method
    return st.quantiles(v, n=100, method="inclusive")[p - 1]

rows = [json.loads(l) for l in open("results/token_counts.jsonl", encoding="utf8")]
tok = defaultdict(dict)    # tokenizer -> (id, lang) -> row
for r in rows:
    tok[r["tokenizer"]][(r["id"], r["lang"])] = r

out = {"ctx_window_tokens": CTX, "price_usd_per_1M": {"model": "gemini-2.5-flash-lite", "input": PRICE_IN, "output": PRICE_OUT,
       "source": "https://ai.google.dev/gemini-api/docs/pricing", "fetched": "2026-12-03", "kind": "vendor list price"}}
# do the two Gemini models count identically?
g1, g2 = tok["gemini-2.5-flash-lite"], tok["gemini-2.5-flash"]
out["gemini_models_disagreements"] = sum(g1[k]["tokens"] != g2[k]["tokens"] for k in g1)
out["gemini_models_compared"] = len(g1)

def block(T, sset, ids, langs):
    res = {}
    en = {i: T[(i, "en")] for i in ids}
    for lang in langs:
        rr = {i: T[(i, lang)] for i in ids}
        toks = [rr[i]["tokens"] for i in ids]
        ratios = [rr[i]["tokens"] / en[i]["tokens"] for i in ids]
        tt, cc, ww = sum(toks), sum(rr[i]["chars"] for i in ids), sum(rr[i]["words"] for i in ids)
        ew = sum(en[i]["words"] for i in ids)
        mean_tok = st.mean(toks)
        res[lang] = {
            "n_sentences": len(ids),
            "tokens_median": st.median(toks), "tokens_mean": round(mean_tok, 2),
            "tokens_per_word": None if lang == "ja" else round(tt / ww, 3),  # ja has no spaces: whitespace words are meaningless
            "tokens_per_english_word": round(tt / ew, 3),   # same meaning, English word count as the yardstick
            "chars_per_token": round(cc / tt, 3),
            "ratio_to_en_median": round(st.median(ratios), 3), "ratio_to_en_min": round(min(ratios), 3),
            "ratio_to_en_max": round(max(ratios), 3),
            "ratio_to_en_q1": round(q(ratios, 25), 3), "ratio_to_en_q3": round(q(ratios, 75), 3),
            "bill_multiplier_total": round(tt / sum(en[i]["tokens"] for i in ids), 3),  # sum of tokens / sum of English tokens
            "messages_in_1M_context": int(CTX / mean_tok),
            "usd_input_per_1M_messages": round(mean_tok * 1e6 / 1e6 * PRICE_IN, 2),   # mean tokens x 1M messages x $/1M tokens
        }
    for lang in langs:
        res[lang]["context_vs_en"] = round(res[lang]["messages_in_1M_context"] / res["en"]["messages_in_1M_context"], 3)
    return res

flo = [r["id"] for r in map(json.loads, open("data/sentences.jsonl", encoding="utf8")) if r["set"] == "flores"]
eve = [r["id"] for r in map(json.loads, open("data/sentences.jsonl", encoding="utf8")) if r["set"] == "everyday"]
out["tokenizers"] = {}
for name, T in tok.items():
    out["tokenizers"][name] = {
        "flores_40": block(T, "flores", flo, LANGS),
        "everyday_10": block(T, "everyday", eve, ["en", "hi", "hinglish"]),
    }
# 'worst/best' on the Gemini tokenizer, FLORES set, by median ratio
g = out["tokenizers"]["gemini-2.5-flash-lite"]["flores_40"]
rank = sorted((l for l in LANGS if l != "en"), key=lambda l: g[l]["ratio_to_en_median"])
out["gemini_rank_by_median_ratio_best_to_worst"] = rank

# generation check
gen = [json.loads(l) for l in open("results/generation.jsonl", encoding="utf8")]
def dev_share(t):
    d = sum("ऀ" <= c <= "ॿ" for c in t)
    lat = sum(("a" <= c.lower() <= "z") for c in t)
    return d / ((d + lat) or 1)
bylang = defaultdict(list)
for r in gen: bylang[r["lang"]].append(r)
go = {"n_calls": len(gen), "model_versions": sorted({r["model_version"] for r in gen}),
      "settings": "temperature 0, thinking_budget 0, instruction 'Answer in 2 sentences.'"}
for lang, rs in bylang.items():
    go[lang] = {"prompt_tokens_mean": round(st.mean(r["prompt_tokens"] for r in rs), 2),
                "output_tokens_mean": round(st.mean(r["output_tokens"] for r in rs), 2),
                "output_tokens_median": st.median(r["output_tokens"] for r in rs),
                "wall_s_mean": round(st.mean(r["wall_s"] for r in rs), 3), "wall_s_median": round(st.median(r["wall_s"] for r in rs), 3),
                "thoughts_tokens_total": sum(r["thoughts_tokens"] for r in rs),
                "script_share_devanagari_vs_latin_mean": round(st.mean(dev_share(r["output_text"]) for r in rs), 3),
                "usd_per_1000_answers": round(1000 * (st.mean(r["prompt_tokens"] for r in rs) * PRICE_IN + st.mean(r["output_tokens"] for r in rs) * PRICE_OUT) / 1e6, 5)}
# per-question paired ratio (mean over the two reps), Hindi / English
pair = defaultdict(dict)
for r in gen: pair[(r["id"], r["lang"])].setdefault("o", []).append(r["output_tokens"]); pair[(r["id"], r["lang"])].setdefault("w", []).append(r["wall_s"])
ids = sorted({k[0] for k in pair})
ro = [st.mean(pair[(i, "hi")]["o"]) / st.mean(pair[(i, "en")]["o"]) for i in ids]
rw = [st.mean(pair[(i, "hi")]["w"]) / st.mean(pair[(i, "en")]["w"]) for i in ids]
go["hi_over_en"] = {"output_tokens_ratio_of_means": round(go["hi"]["output_tokens_mean"] / go["en"]["output_tokens_mean"], 3),
                    "output_tokens_per_question_ratio_median": round(st.median(ro), 3),
                    "output_tokens_per_question_ratio_min": round(min(ro), 3), "output_tokens_per_question_ratio_max": round(max(ro), 3),
                    "wall_time_ratio_of_means": round(go["hi"]["wall_s_mean"] / go["en"]["wall_s_mean"], 3),
                    "wall_time_per_question_ratio_median": round(st.median(rw), 3)}
out["generation_check"] = go
json.dump(out, open("results/summary.json", "w", encoding="utf8"), indent=1, ensure_ascii=False)

for name in out["tokenizers"]:
    for sset in ("flores_40", "everyday_10"):
        print(f"\n== {name} / {sset}")
        print(f"{'lang':9}{'med':>6}{'mean':>7}{'t/w':>7}{'c/t':>6}{'ratio med [min-max] (IQR)':>34}{'bill x':>8}{'msgs/1M ctx':>13}")
        for l, v in out["tokenizers"][name][sset].items():
            print(f"{l:9}{v['tokens_median']:>6}{v['tokens_mean']:>7}{str(v['tokens_per_word']):>7}{v['chars_per_token']:>6}"
                  f"{v['ratio_to_en_median']:>8} [{v['ratio_to_en_min']}-{v['ratio_to_en_max']}] ({v['ratio_to_en_q1']}-{v['ratio_to_en_q3']})".ljust(34)
                  + f"{v['bill_multiplier_total']:>8}{v['messages_in_1M_context']:>13}")
print("\ngemini models disagreements:", out["gemini_models_disagreements"], "of", out["gemini_models_compared"])
print("rank best->worst (gemini):", rank)
print(json.dumps(go, indent=1, ensure_ascii=False))
