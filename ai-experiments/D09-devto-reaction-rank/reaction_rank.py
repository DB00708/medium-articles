"""Where does my Dev.to post sit? Compares your reaction count with other posts that have the same tag.
Public Dev.to API. No key, no login. Python 3.8+, standard library only.

  python3 -I reaction_rank.py python 20          # tag, your reactions
  python3 -I reaction_rank.py --tags python,rust,webdev --reactions 20 --cache cache   # several tags, saves pages

It only counts posts that are at least 14 days old, so new posts have had time to collect reactions.
It cannot know: your audience size, why a post did well, or other platforms (a Dev.to reaction is not a Medium clap).
"""
import argparse, calendar, json, os, subprocess, sys, time, urllib.error, urllib.request

API = "https://dev.to/api/articles/latest?tag=%s&per_page=1000&page=%d"
KEEP = ("id", "published_at", "public_reactions_count", "comments_count", "reading_time_minutes")


def get(url):
    """urllib first. If python.org Python on macOS has no root certificates, fall back to curl.
    Dev.to answers HTTP 429 'Retry later' when you ask too fast, so wait and try again."""
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "reaction-rank/0.1"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
        except urllib.error.URLError as e:
            if "CERTIFICATE_VERIFY_FAILED" not in str(e):
                raise
            out = subprocess.run(["curl", "-sL", "-m", "40", "-w", "\n%{http_code}", url],
                                 capture_output=True, text=True).stdout
            body, code = out.rsplit("\n", 1)
            if code == "200":
                return json.loads(body)
            if code != "429":
                raise SystemExit("HTTP %s from %s" % (code, url))
        wait = 15 * (attempt + 1)
        print("  rate limited, waiting %d s" % wait, flush=True)
        time.sleep(wait)
    raise SystemExit("Dev.to kept saying 'Retry later'. Try again in a few minutes.")


def page(tag, n, cache):
    path = os.path.join(cache, "%s_p%d.json" % (tag, n)) if cache else None
    if path and os.path.exists(path):
        return json.load(open(path, encoding="utf8")), False
    d = get(API % (tag, n))
    d = [{k: a.get(k) for k in KEEP} for a in d]       # keep numbers only: no titles, no names, no links
    if path:
        os.makedirs(cache, exist_ok=True)
        json.dump(d, open(path, "w", encoding="utf8"))
    return d, True


def old_posts(tag, cache, want=2000, max_pages=30, now=None):
    cut = (now or time.time()) - 14 * 86400
    ts = lambda a: calendar.timegm(time.strptime(a["published_at"][:19], "%Y-%m-%dT%H:%M:%S"))
    seen, rows = set(), []
    for n in range(1, max_pages + 1):
        d, fresh = page(tag, n, cache)
        for a in d:
            if a["id"] not in seen:
                seen.add(a["id"]); rows.append(a)
        old = [a for a in rows if ts(a) < cut]
        print("  #%s page %d: %d rows, %d old enough" % (tag, n, len(d), len(old)), flush=True)
        if len(d) < 1000 or len(old) >= want:
            break
        if fresh:
            time.sleep(3)
    old.sort(key=ts)
    span = (time.strftime("%Y-%m-%d", time.gmtime(ts(old[0]))), time.strftime("%Y-%m-%d", time.gmtime(ts(old[-1])))) if old else ("", "")
    return [a["public_reactions_count"] for a in old], span


def down(x):
    """Round DOWN to one decimal, so 99.96 never shows as 100."""
    return "%.1f" % (int(x * 10) / 10)


def summarise(tag, r, span, mine):
    r = sorted(r); n = len(r)
    q = lambda p: r[int(p * (n - 1))]
    beat = 100 * sum(x < mine for x in r) / n          # strictly fewer reactions than you
    tie = 100 * sum(x == mine for x in r) / n
    nz = [x for x in r if x > 0]
    beat_nz = 100 * sum(x < mine for x in nz) / len(nz) if nz else 0.0   # rank among posts with at least 1 reaction
    return {"tag": tag, "n": n, "from": span[0], "to": span[1], "median": q(.5), "p75": q(.75), "p90": q(.9), "p99": q(.99),
            "max": r[-1], "zero_pct": 100 * sum(x == 0 for x in r) / n, "reach_pct": 100 * sum(x >= mine for x in r) / n,
            "beat_pct": beat, "tie_pct": tie, "nonzero_n": len(nz), "beat_nonzero_pct": beat_nz, "reach_n": sum(x >= mine for x in r)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag", nargs="?"); ap.add_argument("reactions", nargs="?", type=int)
    ap.add_argument("--tags"); ap.add_argument("--reactions", dest="rx", type=int); ap.add_argument("--cache")
    ap.add_argument("--csv", help="write the summary rows to this file")
    ap.add_argument("--as-of", help="YYYY-MM-DD: count 14 days back from this date (00:00 UTC) so a saved run can be repeated")
    a = ap.parse_args()
    tags = a.tags.split(",") if a.tags else [a.tag or "python"]
    mine = a.rx if a.rx is not None else (a.reactions if a.reactions is not None else 20)
    now = calendar.timegm(time.strptime(a.as_of, "%Y-%m-%d")) if a.as_of else None
    out = []
    for t in tags:
        r, span = old_posts(t.strip().lower().lstrip("#"), a.cache, now=now)
        if len(r) < 100:
            print("#%s: only %d old posts, too few to say anything." % (t, len(r))); continue
        out.append(summarise(t.strip().lower().lstrip("#"), r, span, mine))
    print()
    for s in out:
        print("Checked %d posts tagged #%s, published %s to %s, at least 14 days old." % (s["n"], s["tag"], s["from"], s["to"]))
        print("  Median %d | p75 %d | p90 %d | p99 %d | max %d" % (s["median"], s["p75"], s["p90"], s["p99"], s["max"]))
        print("  %d posts got zero reactions (%.0f%%)." % (round(s["zero_pct"] * s["n"] / 100), s["zero_pct"]))
        if s["reach_n"] == 0:
            print("  Your %d reactions: more than every one of them." % mine)
        else:
            print("  Your %d reactions: more than %s%% of all of them." % (mine, down(s["beat_pct"])))
            print("  Only counting the %d posts with at least 1 reaction: more than %s%%." % (s["nonzero_n"], down(s["beat_nonzero_pct"])))
        print("  Posts with at least %d reactions: %d of %d." % (mine, s["reach_n"], s["n"]))
    if a.csv and out:
        keys = list(out[0])
        with open(a.csv, "w", encoding="utf8") as f:
            f.write(",".join(keys) + "\n")
            for s in out:
                f.write(",".join(("%.1f" % s[k]) if isinstance(s[k], float) else str(s[k]) for k in keys) + "\n")
    print("\nCannot know: your audience size, why a post did well, other platforms, or posts deleted before today.")


if __name__ == "__main__":
    main()
