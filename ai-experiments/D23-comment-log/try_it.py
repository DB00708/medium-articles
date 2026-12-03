import csv, random
rows = [r for r in csv.DictReader(open("demo_log.csv")) if int(r["impressions"]) > 0]   # your file: date,label,impressions,reactions,replies
def per1000(rs): return 1000 * sum(int(r["reactions"]) for r in rs) / sum(int(r["impressions"]) for r in rs)
rng = random.Random(23)
runs = sorted(per1000(rng.choices(rows, k=len(rows))) for _ in range(2000))
print(f"{len(rows)} comments: {per1000(rows):.1f} reactions per 1,000 impressions, "
      f"95% range {runs[50]:.1f} to {runs[1949]:.1f}")
