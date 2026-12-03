import glob, json, os

root = os.path.expanduser("~/.claude/projects")
keys = ["input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"]
best = {}  # message id -> token numbers, counted once
for path in glob.glob(root + "/**/*.jsonl", recursive=True):
    for line in open(path, errors="ignore"):
        if '"assistant"' not in line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        msg = rec.get("message") if isinstance(rec, dict) else None
        if not isinstance(msg, dict) or not msg.get("usage") or not msg.get("id"):
            continue
        if msg.get("model") == "<synthetic>":
            continue
        row = [int(msg["usage"].get(k) or 0) for k in keys]
        if msg["id"] not in best or row[3] > best[msg["id"]][3]:
            best[msg["id"]] = row

totals = [sum(r[i] for r in best.values()) for i in range(4)]
grand = sum(totals)
print("calls:", len(best), " tokens:", f"{grand:,}")
for name, v in zip(["fresh input", "cache write", "cache read", "output"], totals):
    print(f"{name:<12}{v:>18,}{100 * v / grand:>9.3f}%")
