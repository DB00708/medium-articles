import random, statistics
def longest(flags):
    best = run = 0
    for f in flags:
        run = run + 1 if f else 0
        best = max(best, run)
    return best
rng = random.Random(1)
print(statistics.median(longest([rng.random() < 5 / 7 for _ in range(31)]) for _ in range(20000)))
