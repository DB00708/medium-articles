"""Are your comments earning anything? Reactions per 1,000 impressions, with a range.
Python 3.9+, standard library only, no internet. Your numbers never leave your machine.
CSV columns (header required): date,label,impressions,reactions,replies   (no names, no comment text)
Run: python3 -I comment_log.py my_comments.csv [--boot 2000]
The range is a bootstrap: resample your comments with replacement, recompute the rate, keep the middle 95%."""
import argparse, csv, random, statistics

def rate(rows):
    imp = sum(r["impressions"] for r in rows)
    return 1000 * sum(r["reactions"] for r in rows) / imp if imp else 0.0

def boot_range(rows, B=2000, seed=23):
    rng = random.Random(seed)
    xs = sorted(rate(rng.choices(rows, k=len(rows))) for _ in range(B))
    return xs[int(0.025 * B)], xs[int(0.975 * B) - 1]

def gap_range(a, b, B=2000, seed=23):
    rng = random.Random(seed)
    xs = sorted(rate(rng.choices(a, k=len(a))) - rate(rng.choices(b, k=len(b))) for _ in range(B))
    return xs[int(0.025 * B)], xs[int(0.975 * B) - 1]

def load(path):
    rows = []
    for r in csv.DictReader(open(path)):
        rows.append({"date": r["date"], "label": r["label"].strip(),
                     "impressions": int(r["impressions"]), "reactions": int(r["reactions"]),
                     "replies": int(r["replies"])})
    return [r for r in rows if r["impressions"] > 0]

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("file")
    p.add_argument("--boot", type=int, default=2000)
    a = p.parse_args()
    rows = load(a.file)
    lo, hi = boot_range(rows, a.boot)
    per = [1000 * r["reactions"] / r["impressions"] for r in rows]
    zero = sum(1 for r in rows if r["reactions"] == 0)
    print(f"comments: {len(rows)}    impressions: {sum(r['impressions'] for r in rows):,}    reactions: {sum(r['reactions'] for r in rows)}    replies: {sum(r['replies'] for r in rows)}")
    print(f"pooled: {rate(rows):.1f} reactions per 1,000 impressions (95% range {lo:.1f} to {hi:.1f})")
    print(f"single comments: lowest {min(per):.0f}, median {statistics.median(per):.0f}, highest {max(per):.0f} per 1,000;  {zero} of {len(rows)} got 0 reactions")
    labels = sorted({r["label"] for r in rows})
    groups = {l: [r for r in rows if r["label"] == l] for l in labels}
    for l in labels:
        g = groups[l]; glo, ghi = boot_range(g, a.boot)
        print(f"  {l:<10} {len(g):>3} comments  {rate(g):5.1f} per 1,000  (range {glo:.1f} to {ghi:.1f})")
    if len(labels) == 2:
        g0, g1 = groups[labels[0]], groups[labels[1]]
        glo, ghi = gap_range(g0, g1, a.boot)
        d = rate(g0) - rate(g1)
        print(f"gap {labels[0]} minus {labels[1]}: {d:+.1f} per 1,000 (95% range {glo:+.1f} to {ghi:+.1f})")
        print("verdict:", "a clear gap" if glo > 0 or ghi < 0 else "can't tell yet, keep logging")
