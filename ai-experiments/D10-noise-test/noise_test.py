"""Noise test: could luck alone make the gap between your two groups of posts?
  python3 -I noise_test.py                                   # demo with made-up numbers
  python3 -I noise_test.py "41 12 30 55 9 27 33 18" "60 22 15 70 11 48 29 95"   # your numbers
  python3 -I noise_test.py --mean "..." "..."                # compare averages, not medians"""
import random, statistics as st, sys

def shuffle_p(a, b, stat, shuffles, rng):
    """Share of label shuffles whose gap is at least as big as the real gap."""
    gap, pool, n, hits = abs(stat(b) - stat(a)), list(a) + list(b), len(a), 0
    for _ in range(shuffles):
        rng.shuffle(pool)
        hits += abs(stat(pool[n:]) - stat(pool[:n])) >= gap - 1e-12
    return hits / shuffles

def main(args):
    rng, stat, name = random.Random(7), st.median, "Median"
    if args[:1] == ["--mean"]:
        stat, name, args = st.mean, "Average", args[1:]
    if len(args) == 2:
        try:
            a, b = [[float(x.replace(",", "")) for x in s.split()] for s in args]
        except ValueError:
            sys.exit("Each group must be numbers separated by spaces, e.g. \"41 12 30\"")
    else:
        a = [41, 12, 30, 55, 9, 27, 33, 18]    # MADE UP: views of 8 posts with a long intro
        b = [60, 22, 15, 70, 11, 48, 29, 95]   # MADE UP: views of 8 posts with a short intro
        print("(demo: made-up numbers)")
    p = shuffle_p(a, b, stat, 20000, rng)
    boots = sorted(stat(rng.choices(b, k=len(b))) - stat(rng.choices(a, k=len(a))) for _ in range(5000))
    print("Checked: %d vs %d posts, 20,000 shuffles" % (len(a), len(b)))
    print("%s A %.1f | %s B %.1f | gap %+.1f" % (name, stat(a), name, stat(b), stat(b) - stat(a)))
    print("Shuffled labels alone gave a gap this big in %s of runs" % ("under 0.5%" if p < 0.005 else "%.0f%%" % (100 * p)))
    print("95%% range for the gap: %.1f to %.1f" % (boots[125], boots[4875]))
    if min(len(a), len(b)) < 8:
        print("VERDICT: TOO FEW POSTS. Keep logging until each group has 8.")
    elif p > 0.10:
        print("VERDICT: WITHIN NOISE. Do not change your habit because of this gap yet.")
    elif p < 0.05:
        print("VERDICT: UNLIKELY TO BE ONLY NOISE. Repeat it once on new posts.")
    else:
        print("VERDICT: UNCLEAR. Add posts to both groups and run again.")
    print("Cannot know: why the gap exists, or whether your next post will repeat it.")

if __name__ == "__main__":
    main(sys.argv[1:])
