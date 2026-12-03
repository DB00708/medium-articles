import json, re, subprocess, time, datetime
day = "2024-07-01"                      # any day at least a year old
t0 = int(datetime.datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc).timestamp())
rows = []
for page in (1, 2, 3):
    url = ("https://api.stackexchange.com/2.3/questions?pagesize=100&order=asc&sort=creation&site=stackoverflow"
           f"&filter=withbody&fromdate={t0}&todate={t0 + 86399}&page={page}")
    rows += json.loads(subprocess.run(["curl", "-s", "--compressed", url], capture_output=True, text=True).stdout)["items"]
    time.sleep(2)
for name, has in [("no image", False), ("has image", True)]:
    s = [r["score"] for r in rows if bool(re.search(r"<img", r["body"])) == has]
    share = 100 * sum(x >= 3 for x in s) / len(s)
    print(f"{name:10} questions={len(s):3}  with 3+ votes={share:4.1f}%")
