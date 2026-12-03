"""Fetch daily Wikipedia page views (humans only, all access) for 8 AI launch articles.
Public Wikimedia REST API, no key. Writes data/<slug>.json. Run: python3 -I fetch.py"""
import json, subprocess, datetime as dt, os, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
# slug, Wikipedia article title, public launch date (day 0)
LAUNCHES = [
 ("stable-diffusion", "Stable_Diffusion", "2022-08-22"),
 ("chatgpt", "ChatGPT", "2022-11-30"),
 ("gpt-4", "GPT-4", "2023-03-14"),
 ("gemini", "Gemini_(language_model)", "2023-12-06"),
 ("sora", "Sora_(text-to-video_model)", "2024-02-15"),
 ("gpt-4o", "GPT-4o", "2024-05-13"),
 ("deepseek", "DeepSeek", "2025-01-20"),
 ("gpt-5", "GPT-5", "2025-08-07"),
]
PRE, POST = 14, 120
for slug, title, day0 in LAUNCHES:
    d0 = dt.date.fromisoformat(day0)
    a, b = d0 - dt.timedelta(days=PRE), d0 + dt.timedelta(days=POST)
    url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/"
           f"{urllib.parse.quote(title, safe='()_')}/daily/{a:%Y%m%d}/{b:%Y%m%d}")
    out = subprocess.run(["curl", "-s", "-m", "30", "-A", "d17-research-script", url], capture_output=True, text=True).stdout
    j = json.loads(out)
    rows = [(x["timestamp"][:8], x["views"]) for x in j.get("items", [])]
    json.dump({"slug": slug, "article": title, "launch": day0, "rows": rows}, open(os.path.join(HERE, "data", slug + ".json"), "w"))
    print(slug, len(rows), rows[:1], rows[-1:])
