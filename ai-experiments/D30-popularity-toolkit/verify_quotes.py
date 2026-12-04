"""verify_quotes.py: check that every snippet in quotes.json appears word for word in its post.
Run: python3 -I verify_quotes.py      Reads ../../articles-v3/<post>; writes results/quotes_verified.json."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..", "..", "articles-v3")
Q = json.load(open(os.path.join(HERE, "quotes.json")))["quotes"]
text, bad = {}, []
for q in Q:
    t = text.setdefault(q["post"], open(os.path.join(ART, q["post"]), encoding="utf-8").read())
    if q["snippet"] not in t:
        bad.append(q["id"])
res = {"checked": len(Q), "posts": len(text), "missing": bad}
json.dump(res, open(os.path.join(HERE, "results", "quotes_verified.json"), "w"), indent=1)
print(f"{len(Q)} quotes from {len(text)} posts, {len(bad)} not found" + (": " + ", ".join(bad) if bad else ""))
raise SystemExit(1 if bad else 0)
