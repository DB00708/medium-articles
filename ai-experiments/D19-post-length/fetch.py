"""Step 1. Fetch Dev.to's public feeds (no key, no login) and then the body of a stratified sample.
Usage: python3 -I fetch.py RAW_DIR            (about 15 min: 3 s between feed pages, 1 s between bodies)
Writes RAW_DIR/top_p1..p31.json (top-365-days feed), RAW_DIR/latest_p1..p5.json (newest posts), RAW_DIR/bodies.json.
Posts are drawn with random.seed(19)."""
import json, os, random, subprocess, sys, time
def get(url):
    for attempt in range(8):
        p = subprocess.run(["curl", "-s", "-w", "\n%{http_code}", "-A", "post-length-study", url], capture_output=True)
        body, _, code = p.stdout.rpartition(b"\n")
        if code == b"200": return json.loads(body)
        time.sleep(10 * (attempt + 1))
    sys.exit("giving up on " + url)
def feed(raw, name, tmpl, pages):
    rows = []
    for pg in pages:
        path = os.path.join(raw, f"{name}_p{pg}.json")
        if os.path.exists(path): r = json.load(open(path))
        else:
            r = get(tmpl % pg); json.dump(r, open(path, "w")); time.sleep(3)
        rows += r
    print(name, len(rows), "rows")
    return rows
def main(raw):
    os.makedirs(raw, exist_ok=True)
    top = feed(raw, "top", "https://dev.to/api/articles?top=365&per_page=1000&page=%d", range(1, 32))
    new = feed(raw, "latest", "https://dev.to/api/articles/latest?per_page=1000&page=%d", range(1, 6))
    ok = lambda r: r.get("language") in ("en", None) and "2026-01-01" <= r["published_at"][:10] <= "2026-10-31"
    top = [r for r in top if ok(r)]
    bands = {"3-9": (3, 9), "10-24": (10, 24), "25-99": (25, 99), "100+": (100, 10**9)}
    random.seed(19); pick = []
    for b, (lo, hi) in bands.items():
        pool = [r for r in top if lo <= r["public_reactions_count"] <= hi]
        s = random.sample(pool, min(150, len(pool))); pick += [(b, r["id"], r["public_reactions_count"], len(pool)) for r in s]
    pool = [r for r in new if r.get("language") in ("en", None)]
    s = random.sample(pool, 150); pick += [("new", r["id"], r["public_reactions_count"], len(pool)) for r in s]
    path = os.path.join(raw, "bodies.json")
    out = json.load(open(path)) if os.path.exists(path) else {}
    for b, i, rc, npool in pick:
        if str(i) in out: continue
        d = get("https://dev.to/api/articles/%d" % i)
        out[str(i)] = {"band": b, "pool": npool, "reactions": d["public_reactions_count"], "published_at": d["published_at"],
                       "reading_time_minutes": d["reading_time_minutes"], "tags": d.get("tag_list"), "body_markdown": d["body_markdown"]}
        json.dump(out, open(path, "w")); time.sleep(1)
    print("bodies", len(out))
if __name__ == "__main__": main(sys.argv[1])
