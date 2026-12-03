"""Classify one raw model reply. Same logic is used by the C3 wrapper demo."""
import json, re

def classify(raw):
    """Returns (kind, obj). kind: clean | fenced | prose | broken.
    clean  = json.loads(raw) works on the reply as it came (what a bare json.loads sees)
    fenced = fails raw, works after removing a ``` fence
    prose  = fails both, works after cutting from the first { to the last }
    broken = none of the above"""
    try: return "clean", json.loads(raw)
    except Exception: pass
    t = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw, flags=re.S)
    try: return "fenced", json.loads(t)
    except Exception: pass
    i, k = raw.find("{"), raw.rfind("}")
    if i != -1 and k > i:
        try: return "prose", json.loads(raw[i:k+1])
        except Exception: pass
    return "broken", None
