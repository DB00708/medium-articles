"""Step 1. Dev.to public API (no key, no login): the #ai feed, newest first, pages FIRST..LAST of 1,000 posts.
Dev.to refuses offsets past 30,000 rows without a key, so page 30 (about 6 Nov) is as far back as the feed goes.
Usage: python3 -I fetch_feed.py RAW_DIR      (about 1 min per 20 pages; 3 s between pages)
Saves numbers only (id, published_at, reactions, language)."""
import json, os, subprocess, sys, time
FIRST, LAST = 12, 30
def get(url):
    for attempt in range(8):
        p = subprocess.run(["curl", "-s", "-w", "\n%{http_code}", "-A", "opening-words-study", url], capture_output=True)
        body, _, code = p.stdout.rpartition(b"\n")
        if code == b"200": return json.loads(body)
        time.sleep(10 * (attempt + 1))
    sys.exit("giving up on " + url)
def main(raw):
    os.makedirs(raw, exist_ok=True); rows = []
    for pg in range(FIRST, LAST + 1):
        r = get(f"https://dev.to/api/articles?tag=ai&per_page=1000&page={pg}")
        rows += [{"id": x["id"], "published_at": x["published_at"], "reactions": x["public_reactions_count"],
                  "language": x.get("language")} for x in r]
        print("page", pg, len(r), "oldest", min(x["published_at"] for x in r)[:10], "newest", max(x["published_at"] for x in r)[:10], flush=True)
        time.sleep(3)
    json.dump(rows, open(os.path.join(raw, "feed_ai.json"), "w"))
    print("rows", len(rows))
if __name__ == "__main__": main(sys.argv[1])
