"""Step 2. Draw posts into three groups and fetch each body from Dev.to's public API.
Usage: python3 -I fetch_bodies.py RAW_DIR      (about 9 min, 1 s between bodies). random.seed(27).
  typical : 200 random English #ai posts published 8 to 19 Nov 2026 (from feed_ai.json), whatever their reactions
  25-99   : 150 random English #ai posts published 1 Jan to 31 Oct 2026 with 25 to 99 reactions (from top_ai.json)
  100+    : every English #ai post from the same months with 100 or more reactions (all 90)"""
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
    feed = {r["id"]: r for r in json.load(open(os.path.join(raw, "feed_ai.json")))}.values()
    top = {r["id"]: r for r in json.load(open(os.path.join(raw, "top_ai.json")))}.values()
    typ = sorted([r for r in feed if en(r) and "2026-11-08" <= r["published_at"][:10] <= "2026-11-19"], key=lambda r: r["id"])
    tp = [r for r in top if en(r) and "2026-01-01" <= r["published_at"][:10] <= "2026-10-31"]
    mid = sorted([r for r in tp if 25 <= r["reactions"] <= 99], key=lambda r: r["id"])
    hi = sorted([r for r in tp if r["reactions"] >= 100], key=lambda r: r["id"])
    random.seed(27)
    pick = [("typical", r["id"]) for r in random.sample(typ, 200)] + [("25-99", r["id"]) for r in random.sample(mid, 150)] + [("100+", r["id"]) for r in hi]
    pools = {"typical": len(typ), "25-99": len(mid), "100+": len(hi)}
    print("pools", pools); json.dump(pools, open(os.path.join(raw, "pools.json"), "w"))
    path = os.path.join(raw, "bodies.json"); out = json.load(open(path)) if os.path.exists(path) else {}
    for b, i in pick:
        if str(i) in out: continue
        d = get("https://dev.to/api/articles/%d" % i)
        out[str(i)] = {"band": b, "reactions": d["public_reactions_count"], "published_at": d["published_at"], "body_markdown": d["body_markdown"]}
        json.dump(out, open(path, "w")); time.sleep(1)
    print("bodies", len(out))
if __name__ == "__main__": main(sys.argv[1])
