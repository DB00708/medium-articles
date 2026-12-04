"""Step 1b. Dev.to's own top-of-the-year feed for tag #ai (ordered by reactions, highest first).
Usage: python3 -I fetch_top.py RAW_DIR      stops when a page's last post has under 25 reactions.
Saves numbers only (id, published_at, reactions, language)."""
import json, os, subprocess, sys, time
def get(url):
    for attempt in range(8):
        p = subprocess.run(["curl", "-s", "-w", "\n%{http_code}", "-A", "opening-words-study", url], capture_output=True)
        body, _, code = p.stdout.rpartition(b"\n")
        if code == b"200": return json.loads(body)
        time.sleep(10 * (attempt + 1))
    sys.exit("giving up on " + url)
def main(raw):
    rows, pg = [], 1
    while True:
        r = get(f"https://dev.to/api/articles?tag=ai&top=365&per_page=1000&page={pg}")
        if not r: break
        rows += [{"id": x["id"], "published_at": x["published_at"], "reactions": x["public_reactions_count"],
                  "language": x.get("language")} for x in r]
        print("page", pg, len(r), "reactions first", r[0]["public_reactions_count"], "last", r[-1]["public_reactions_count"], flush=True)
        if r[-1]["public_reactions_count"] < 25: break
        pg += 1; time.sleep(3)
    json.dump(rows, open(os.path.join(raw, "top_ai.json"), "w")); print("rows", len(rows))
if __name__ == "__main__": main(sys.argv[1])
