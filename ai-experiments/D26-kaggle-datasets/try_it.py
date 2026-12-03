"""Try it: how many notebooks do top-voted Kaggle datasets have? Public list, no login, about 10 seconds.
Run: python3 -I try_it.py   (needs curl)"""
import json, statistics, subprocess
def pages(first, last):
    rows = []
    for p in range(first, last + 1):
        url = f"https://www.kaggle.com/api/v1/datasets/list?sortBy=votes&pageSize=20&page={p}"
        rows += json.loads(subprocess.run(["curl", "-s", url], capture_output=True, text=True).stdout)
    return rows
YOUR_NOTEBOOKS = 12                      # put the notebook count of your own dataset here
top, mid = pages(1, 5), pages(451, 455)  # ranks 1-100 and ranks 9,001-9,100
for name, rows in [("ranks 1-100", top), ("ranks 9,001-9,100", mid)]:
    nb = [r["kernelCount"] for r in rows]
    print(f"{name:18} datasets={len(nb)}  median votes={statistics.median(r['voteCount'] for r in rows):g}"
          f"  median notebooks={statistics.median(nb):g}  with 20+ notebooks={sum(n >= 20 for n in nb)}")
below = sum(r["kernelCount"] <= YOUR_NOTEBOOKS for r in mid)
print(f"{YOUR_NOTEBOOKS} notebooks is at or above {below} of the 100 datasets near rank 9,000")
