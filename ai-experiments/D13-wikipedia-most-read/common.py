"""Shared helpers. Stdlib only. Run scripts with: python3 -I script.py (from this folder)."""
import json, os, subprocess, time, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
RES = os.path.join(HERE, "results")
UA = "analysis-script/0.1"
NAMESPACES = ("Wikipedia:", "Special:", "File:", "Portal:", "Help:", "Category:", "Template:", "Talk:", "User:", "Draft:")

def is_page(title):
    """True for ordinary articles. Drops the front page and project pages, keeps film titles like 'Pushpa_2:_The_Rule'."""
    return title != "Main_Page" and not title.startswith(NAMESPACES) and not title.startswith("-")

def get_json(url, tries=4):
    """curl is used on purpose: it works on macOS Pythons that lack root certificates. Waits and retries on HTTP 429."""
    for i in range(tries):
        out = subprocess.run(["curl", "-s", "-m", "30", "-A", UA, "-w", "\n%{http_code}", url],
                             capture_output=True, text=True).stdout
        body, code = out.rsplit("\n", 1)
        if code == "200":
            return json.loads(body)
        if code == "429":
            time.sleep(30 * (i + 1)); continue
        return None
    return None

def load_months():
    """{month: {title: views}} from raw/top-2025-MM.json (all traffic types, as the top-list API gives it)."""
    M = {}
    for m in range(1, 13):
        d = json.load(open(os.path.join(RAW, "top-2025-%02d.json" % m)))["items"][0]["articles"]
        M[m] = {a["article"]: a["views"] for a in d}
    return M
