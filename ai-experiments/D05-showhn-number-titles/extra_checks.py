"""Extra checks on the Show HN number result. Stdlib only. Reads features.csv (no titles, no names, no links).
Run from any folder:  python3 -I extra_checks.py features.csv > results/extra_checks.txt"""
import csv, random, sys
rows = list(csv.DictReader(open(sys.argv[1] if len(sys.argv) > 1 else "features.csv")))
for r in rows:
    for k in r:
        r[k] = int(r[k])
random.seed(11)
pct = lambda g, k: 100 * sum(d["points"] >= k for d in g) / len(g)
def boot(a, b, k, reps=2000):
    out = []
    for _ in range(reps):
        ra = [random.choice(a)["points"] >= k for _ in a]; rb = [random.choice(b)["points"] >= k for _ in b]
        out.append(100 * (sum(ra) / len(ra) - sum(rb) / len(rb)))
    out.sort(); return out[int(.025 * reps)], out[int(.975 * reps)]
num = [d for d in rows if d["number"]]; plain = [d for d in rows if not d["number"]]
print("Posts: %d. With a number: %d. Without: %d." % (len(rows), len(num), len(plain)))
print("\nThreshold check (share of posts at or above N points)")
for k in (2, 5, 10, 50):
    lo, hi = boot(num, plain, k)
    print("  >=%-3d points: with number %5.1f%%, without %5.1f%%, gap %+.1f (95%% interval %+.1f..%+.1f)" % (k, pct(num, k), pct(plain, k), pct(num, k) - pct(plain, k), lo, hi))
# permutation: shuffle the number label, how often does a gap this big appear by luck?
obs = pct(num, 10) - pct(plain, 10)
hit = [d["points"] >= 10 for d in rows]; lab = [d["number"] for d in rows]; beat = 0
for _ in range(2000):
    random.shuffle(lab)
    a = [h for h, l in zip(hit, lab) if l]; b = [h for h, l in zip(hit, lab) if not l]
    beat += 100 * (sum(a) / len(a) - sum(b) / len(b)) >= obs
print("\nLabels shuffled 2000 times: a gap of %.1f points or more appeared %d times (%.2f%%)." % (obs, beat, 100 * beat / 2000))
print("\nWhat kind of number (compared with titles with no digit at all, n=%d, %.1f%% hit 10+)" % (len(plain), pct(plain, 10)))
for nm, g in (("figure on its own, e.g. 50 or 1,000", [d for d in rows if d["number_on_its_own"]]),
              ("digit only inside a name, e.g. GPT-5 or v2", [d for d in rows if d["number_only_inside_a_name"]])):
    lo, hi = boot(g, plain, 10)
    print("  %-42s n=%4d  %5.1f%% hit 10+, gap %+.1f (%+.1f..%+.1f)" % (nm, len(g), pct(g, 10), pct(g, 10) - pct(plain, 10), lo, hi))
print("\nInside AI-word titles and non-AI titles")
for nm, flag in (("title mentions AI", 1), ("title does not mention AI", 0)):
    g = [d for d in rows if d["mentions_AI"] == flag]
    a = [d for d in g if d["number"]]; b = [d for d in g if not d["number"]]
    lo, hi = boot(a, b, 10)
    print("  %-26s with number %5.1f%% (n=%d), without %5.1f%% (n=%d), gap %+.1f (%+.1f..%+.1f)" % (nm, pct(a, 10), len(a), pct(b, 10), len(b), pct(a, 10) - pct(b, 10), lo, hi))
print("\nPoints buckets (all posts)")
for nm, a, b in (("0-1", 0, 1), ("2-4", 2, 4), ("5-9", 5, 9), ("10+", 10, 10 ** 9)):
    c = sum(a <= d["points"] <= b for d in rows); print("  %-5s %5d  %5.1f%%" % (nm, c, 100 * c / len(rows)))
print("  4 points or fewer: %.1f%%" % (100 * sum(d["points"] <= 4 for d in rows) / len(rows)))
