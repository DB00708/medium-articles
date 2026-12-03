"""Generation check: gemini-2.5-flash-lite answers 10 everyday questions in English and Hindi.
Instruction appended to each question: "Answer in 2 sentences."  temperature 0, thinking budget 0.
(Script share of the answer is computed later in analyze.py from output_text.)
2 repetitions x 10 questions x 2 languages = 40 generate calls (budget cap: 60). Needs GEMINI_API_KEY.
Usage: python3 generation_check.py -> results/generation.jsonl"""
import json, os, time, re
from google import genai
from google.genai import types
MODEL = "gemini-2.5-flash-lite"
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options=types.HttpOptions(api_version="v1beta"))  # thinking_config needs v1beta
cfg = types.GenerateContentConfig(temperature=0, thinking_config=types.ThinkingConfig(thinking_budget=0))
qs = [json.loads(l) for l in open("data/sentences.jsonl", encoding="utf8")]
qs = [r for r in qs if r["set"] == "everyday"]
calls = 0
def gen(prompt):
    global calls
    for attempt in range(6):
        calls += 1
        t0 = time.perf_counter()
        try:
            r = client.models.generate_content(model=MODEL, contents=prompt, config=cfg)
            return r, time.perf_counter() - t0
        except Exception as e:
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e) or "503" in str(e):
                time.sleep(min(60, 3 * 2 ** attempt)); continue
            raise
    raise RuntimeError("failed")
with open("results/generation.jsonl", "w", encoding="utf8") as out:
    for rep in (1, 2):
        for q in qs:
            for lang in ("en", "hi"):
                prompt = q["texts"][lang]["text"] + "\n\nAnswer in 2 sentences."
                r, dt = gen(prompt)
                u = r.usage_metadata
                text = r.text or ""
                dev = sum("ऀ" <= c <= "ॿ" for c in text)
                letters = sum(c.isalpha() for c in text) or 1
                out.write(json.dumps({"id": q["id"], "lang": lang, "rep": rep, "model_version": r.model_version,
                    "prompt_tokens": u.prompt_token_count, "output_tokens": u.candidates_token_count,
                    "thoughts_tokens": u.thoughts_token_count or 0, "wall_s": round(dt, 3),
                    "output_chars": len(text), "output_text": text},
                    ensure_ascii=False) + "\n")
                time.sleep(0.5)
print("generate calls made (incl. retries):", calls)
