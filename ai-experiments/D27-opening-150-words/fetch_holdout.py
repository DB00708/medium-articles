"""Step 4 (check). A second, non-overlapping draw: 150 more typical posts and 150 more 25-99 posts. random.seed(28).
Usage: python3 -I fetch_holdout.py RAW_DIR   (about 5 min). The 100+ group was fully used in step 2, so it has no holdout."""
import json, os, random, subprocess, sys, time
def get(url):
    for attempt in range(8):
        p = subprocess.run(["curl", "-s", "-w", "\n%{http_code}", "-A", "opening-words-study", url], capture_output=True)
        body, _, code = p.stdout.rpartition(b"\n")
        if code == b"200": return json.loads(body)
        time.sleep(10 * (attempt + 1))
    sys.exit("giving up on " + url)
def main(raw):
    en = lambda r: r.get("language") in ("en", None)
    used = set(json.load(open(os.path.join(raw, "bodies.json"))))
    feed = {r["id"]: r for r in json.load(open(os.path.join(raw, "feed_ai.json")))}.values()
    top = {r["id"]: r for r in json.load(open(os.path.join(raw, "top_ai.json")))}.values()
    typ = sorted([r for r in feed if en(r) and "2026-11-08" <= r["published_at"][:10] <= "2026-11-19" and str(r["id"]) not in used], key=lambda r: r["id"])
    mid = sorted([r for r in top if en(r) and "2026-01-01" <= r["published_at"][:10] <= "2026-10-31" and 25 <= r["reactions"] <= 99 and str(r["id"]) not in used], key=lambda r: r["id"])
    random.seed(28)
    pick = [("typical", r["id"]) for r in random.sample(typ, 150)] + [("25-99", r["id"]) for r in random.sample(mid, 150)]
    path = os.path.join(raw, "holdout.json"); out = json.load(open(path)) if os.path.exists(path) else {}
    for b, i in pick:
        if str(i) in out: continue
        d = get("https://dev.to/api/articles/%d" % i)
        out[str(i)] = {"band": b, "reactions": d["public_reactions_count"], "body_markdown": d["body_markdown"]}
        json.dump(out, open(path, "w")); time.sleep(1)
    print("holdout", len(out))
if __name__ == "__main__": main(sys.argv[1])
