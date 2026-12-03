"""Fetch Dev.to's public 'latest' feed, oldest pages last. No key, no login.
Usage: python3 -I fetch.py RAW_DIR FIRST_PAGE LAST_PAGE
Each page = 1000 posts, newest first. Waits 3 s between calls and retries on HTTP 429.
Falls back to curl if Python's HTTPS fails (some macOS installs)."""
import json, os, subprocess, sys, time, urllib.request
URL = "https://dev.to/api/articles/latest?per_page=1000&page=%d"
def get(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "reaction-count-study"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception:
        p = subprocess.run(["curl", "-s", "-w", "\n%{http_code}", url], capture_output=True)
        body, _, code = p.stdout.rpartition(b"\n")
        return int(code or 0), body
def main(raw, a, b):
    os.makedirs(raw, exist_ok=True)
    for page in range(a, b + 1):
        path = os.path.join(raw, "latest_p%d.json" % page)
        for attempt in range(8):
            code, body = get(URL % page)
            if code == 200:
                rows = json.loads(body)
                with open(path, "w") as f:
                    json.dump(rows, f)
                print("page", page, "HTTP 200", len(rows), "rows", rows[-1]["published_at"] if rows else "")
                break
            print("page", page, "HTTP", code, "retry in", 10 * (attempt + 1), "s")
            time.sleep(10 * (attempt + 1))
        else:
            sys.exit("giving up on page %d" % page)
        time.sleep(3)
if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
