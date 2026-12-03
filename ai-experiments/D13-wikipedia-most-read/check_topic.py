"""Is my topic a flash or steady? Reads one English Wikipedia page's 12 monthly human view counts for 2025 (public API, no key).
Run: python3 -I check_topic.py "Superman_(2025_film)"      (needs python3 and curl)"""
import json, statistics as st, subprocess, sys, urllib.parse

title = (sys.argv[1] if len(sys.argv) > 1 else "Superman_(2025_film)").replace(" ", "_")
url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/%s/monthly/20250101/20251231"
       % urllib.parse.quote(title, safe=""))
out = subprocess.run(["curl", "-s", "-A", "topic-check/0.1", url], capture_output=True, text=True).stdout
try:
    views = [i["views"] for i in json.loads(out)["items"]]
except (ValueError, KeyError):
    sys.exit("No data. Check the page title spelling (copy it from the page's web address).")
ratio = max(views) / st.median(views)
print("months with data:", len(views), "| busiest month:", max(views), "| typical month (median):", int(st.median(views)))
print("busiest / typical = %.1f" % ratio)
print("FLASH: ship within the month" if ratio >= 3 else "STEADY: take your time" if ratio < 2 else "MIXED: a steady base with a bump")
