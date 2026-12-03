"""Count the article's four-turn chat in Qwen3-8B tokens (the table in the article).

Needs tokenizers>=0.21 (Qwen3's tokenizer.json does not load in 0.19), so run it in its own venv:
    python -m venv .venv-count && .venv-count/Scripts/pip install -r requirements-count.txt
    .venv-count/Scripts/python count_qwen3_tokens.py

Framing is plain ChatML: <|im_start|>role\\n ... <|im_end|>\\n. The system prompt is an assumed
1,200 tokens (a stand-in for a real app's prompt). Qwen3's empty <think></think> pair is left out.
"""
import json
from pathlib import Path

from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

from chat import USER_TURNS, WRITTEN_REPLIES

SYSTEM_TOKENS = 1200
OUT = Path(__file__).parent / "results" / "qwen3_8b_token_counts.json"


def main():
    tok = Tokenizer.from_file(hf_hub_download("Qwen/Qwen3-8B", "tokenizer.json"))
    n = lambda s: len(tok.encode(s, add_special_tokens=False).ids)

    rows, history = [], SYSTEM_TOKENS
    for i, (user, reply) in enumerate(zip(USER_TURNS, WRITTEN_REPLIES), 1):
        prefill = history + n(f"<|im_start|>user\n{user}<|im_end|>\n") + n("<|im_start|>assistant\n")
        generated = n(reply + "<|im_end|>\n")
        history = prefill + generated
        rows.append({"turn": i, "user_text_tokens": n(user), "reply_text_tokens": n(reply),
                     "prefill_tokens": prefill, "generated_tokens": generated, "tokens_in_cache_at_end": history})

    result = {"model": "Qwen/Qwen3-8B", "assumed_system_prompt_tokens": SYSTEM_TOKENS, "turns": rows}
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
