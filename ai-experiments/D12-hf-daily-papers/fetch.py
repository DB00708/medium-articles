"""Fetch Hugging Face daily-papers lists for a range of weekdays. Public API, no login.
Run from any folder:  python3 -I fetch.py 2026-09-01 2026-11-19
Writes data/raw_YYYY-MM-DD.json (full API answer, kept local, not published)."""
import datetime as dt, json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
def get(url):
    out = subprocess.run(["curl", "-sL", "-m", "40", "-w", "\n%{http_code}", url], capture_output=True, text=True).stdout
    body, code = out.rsplit("\n", 1)
    return int(code), body
a, b = (dt.date.fromisoformat(x) for x in sys.argv[1:3])
os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
d = a
while d <= b:
    p = os.path.join(HERE, "data", "raw_%s.json" % d)
    if d.weekday() < 5 and not os.path.exists(p):
        rows = []
        for pg in range(0, 10):                    # the API caps one answer at 100 rows; p= pages through the rest
            for _ in range(3):
                code, body = get("https://huggingface.co/api/daily_papers?date=%s&limit=100&p=%d" % (d, pg))
                if code == 200: break
                time.sleep(2)
            if code != 200: sys.exit("HTTP %s on %s" % (code, d))
            part = json.loads(body); rows += part
            if len(part) < 100: break
        ids = [x["paper"]["id"] for x in rows]
        assert len(ids) == len(set(ids)), "duplicate ids on %s" % d
        open(p, "w").write(json.dumps(rows)); print(d, len(rows))
        time.sleep(0.3)
    d += dt.timedelta(days=1)
