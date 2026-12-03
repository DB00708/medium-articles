#!/usr/bin/env python3
"""ai_bill_check: count tokens and cost of your own prompts. Standard library only; tiktoken and google-genai are optional.
No price is built in: copy your prices (USD per 1M tokens) from the vendor pricing page.
  count    --file p.txt [--price-in 0.10 --price-out 0.40 --out-tokens 300] [--gemini [--model M]]
  compare  --file a.txt --file b.txt [--gemini]
  variants --question "..." [--model M] [--yes] [--dry-run]    (3 Gemini calls; needs GEMINI_API_KEY)"""
import argparse, os, re, sys, time
MODEL = "gemini-2.5-flash-lite"
STE = ("Answer using these writing rules. Use no more than 20 words in each sentence. Use the active voice. "
       "Use simple, common words. Use one word for one meaning. Put one idea in each sentence. "
       "Do not use filler words or polite openings. Give the answer first.")
VARIANTS = {"plain": lambda q: q, "brief": lambda q: q + "\n\nBe brief.", "STE-style": lambda q: STE + "\n\n" + q}

def gem_client():
    key = os.environ.get("GEMINI_API_KEY")  # read from the environment only; never printed or stored
    if not key: sys.exit("GEMINI_API_KEY is not set.")
    try: from google import genai; from google.genai import types
    except ImportError: sys.exit("Needs: pip install google-genai==3.7.0")
    return genai.Client(api_key=key, http_options=types.HttpOptions(api_version="v1beta")), types

def retry(fn):
    for i in range(6):
        try: return fn()
        except Exception as e:
            if i == 5 or not any(c in str(e) for c in ("429", "RESOURCE_EXHAUSTED", "503")): raise
            time.sleep(2 ** i * 2)

def count_tokens(text, gemini=False, model=MODEL):
    """Returns (tokens, tokenizer name). Order: Gemini countTokens (only if asked), tiktoken, plain estimate."""
    if gemini:
        c, _ = gem_client()
        return retry(lambda: c.models.count_tokens(model=model, contents=text).total_tokens), model
    try:
        import tiktoken
        return len(tiktoken.get_encoding("o200k_base").encode(text)), "tiktoken o200k_base"
    except Exception:
        return max(1, round(max(len(text.split()) * 1.3, len(text) / 4))), "ESTIMATE (no tiktoken)"

def note(name):
    if name.startswith("tiktoken"): print("note: o200k_base is OpenAI's tokenizer. For other vendors it is only an approximation.")
    elif name.startswith("ESTIMATE"): print("note: tiktoken is not installed, so this is only a rough estimate (max of 1.3 x words and chars / 4).")

def read(path):
    with open(path, encoding="utf8") as f: return f.read().strip()

def cmd_count(a):
    text = read(a.file); tok, name = count_tokens(text, a.gemini, a.model); w = max(1, len(text.split()))
    print(f"tokenizer:       {name}\ntokens:          {tok}\ncharacters:      {len(text)}\ntokens per word: {tok / w:.2f}")
    note(name)
    if a.price_in is None: print("no prices given: add --price-in (USD per 1M tokens, from the vendor page) to see cost."); return
    cost = tok * a.price_in / 1e6
    if a.price_out is not None and a.out_tokens: cost += a.out_tokens * a.price_out / 1e6
    kind = "input+output" if a.price_out is not None and a.out_tokens else "input only"
    print(f"cost ({kind}, at your prices): per call ${cost:.6f} | per 1,000 calls ${cost * 1e3:.4f} | per 1,000,000 calls ${cost * 1e6:,.2f}")

def cmd_compare(a):
    rows = []
    for p in a.file:
        t = read(p); tok, name = count_tokens(t, a.gemini, a.model); rows.append((p, tok, len(t)))
    print(f"tokenizer: {name}"); note(name)
    for p, tok, ch in rows: print(f"{p}: {tok} tokens, {ch} chars, ratio vs first {tok / rows[0][1]:.2f}x")

def flesch(text):  # same behaviour as experiment 03 readability.py; returns (reading ease, word count)
    t = re.sub(r"```.*?```", " ", text, flags=re.S); t = re.sub(r"[*_`#>]+", "", t)
    t = re.sub(r"^\s*[-+]\s+|^\s*\d+[.)]\s+", "", t, flags=re.M)
    ws = re.findall(r"[A-Za-z0-9']+", t)
    ns = max(1, len([p for p in re.split(r"(?<=[.!?:])\s+|\n+", t) if re.search(r"[A-Za-z0-9]", p.strip())]))
    def syl(w):
        w = w.lower()
        if w.isdigit(): return max(1, len(w))
        w = re.sub(r"[^a-z]", "", w)
        if not w: return 1
        n = len(re.findall(r"[aeiouy]+", w))
        if w.endswith("e") and not w.endswith("le") and n > 1: n -= 1
        return max(1, n)
    if not ws: return None, 0
    return round(206.835 - 1.015 * (len(ws) / ns) - 84.6 * (sum(map(syl, ws)) / len(ws)), 1), len(ws)

def cmd_variants(a):
    prompts = {k: f(a.question) for k, f in VARIANTS.items()}
    print(f"This makes exactly {len(prompts)} Gemini generate calls to {a.model} (thinking budget 0, temperature 0).")
    if a.dry_run or not os.environ.get("GEMINI_API_KEY"):
        print("DRY RUN (no GEMINI_API_KEY set or --dry-run): nothing is sent. Would send:")
        for k, p in prompts.items(): print(f"--- {k} ---\n{p}")
        return
    if not a.yes and input("Type y to run: ").strip().lower() != "y": sys.exit("Cancelled.")
    c, types = gem_client(); print(f"{'variant':10} {'out_tokens':>10} {'words':>6} {'seconds':>8} {'flesch':>7}")
    for k, p in prompts.items():
        def call(think=True):
            cfg = dict(temperature=0.0)
            if think: cfg["thinking_config"] = types.ThinkingConfig(thinking_budget=0)
            return c.models.generate_content(model=a.model, contents=p, config=types.GenerateContentConfig(**cfg))
        t0 = time.perf_counter()
        try: r = retry(call)
        except Exception as e:
            if "thinking" not in str(e).lower(): raise
            r = retry(lambda: call(False))  # model does not accept thinking budget 0
        dt = time.perf_counter() - t0; fre, nw = flesch(r.text or "")
        print(f"{k:10} {r.usage_metadata.candidates_token_count or 0:>10} {nw:>6} {dt:>8.2f} {fre!s:>7}")

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n, fn in (("count", cmd_count), ("compare", cmd_compare)):
        s = sub.add_parser(n); s.set_defaults(fn=fn); s.add_argument("--gemini", action="store_true", help="use Gemini countTokens (network call)")
        s.add_argument("--model", default=MODEL)
        if n == "count":
            s.add_argument("--file", required=True); s.add_argument("--price-in", type=float, help="USD per 1M input tokens, from the vendor page")
            s.add_argument("--price-out", type=float, help="USD per 1M output tokens"); s.add_argument("--out-tokens", type=int, default=0, help="output tokens per call you expect")
        else: s.add_argument("--file", action="append", required=True)
    v = sub.add_parser("variants"); v.set_defaults(fn=cmd_variants); v.add_argument("--question", required=True); v.add_argument("--model", default=MODEL)
    v.add_argument("--yes", action="store_true", help="skip the y/n question"); v.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv); a.fn(a)

if __name__ == "__main__": main()
