"""Log prompt-cache hit rate per request.

Only the "gemini" branch was run for this article (see README). The
"anthropic" and "openai" branches follow the field names in those
providers' docs and were not tested, because no keys were available.
"""
import json
import logging

log = logging.getLogger("prompt_cache")


def cache_stats(usage, provider):
    if provider == "gemini":
        read = usage.cached_content_token_count or 0
        write = 0  # Gemini does not report a per-request write count
        total = usage.prompt_token_count or 0
    elif provider == "anthropic":  # untested, from the docs
        read = usage.cache_read_input_tokens or 0
        write = usage.cache_creation_input_tokens or 0
        total = read + write + usage.input_tokens
    else:  # openai Responses API, untested, from the docs
        details = usage.input_tokens_details
        read = details.cached_tokens or 0
        write = getattr(details, "cache_write_tokens", 0) or 0
        total = usage.input_tokens
    return {
        "read": read,
        "write": write,
        "total": total,
        "hit_rate": round(read / total, 3) if total else 0.0,
    }


def log_cache(usage, provider, conversation_id, turn):
    s = cache_stats(usage, provider)
    s.update(conversation=conversation_id, turn=turn)
    if turn > 1 and s["read"] == 0:
        log.warning("cache_miss_mid_conversation %s", json.dumps(s))
    else:
        log.info("cache %s", json.dumps(s))
    return s
