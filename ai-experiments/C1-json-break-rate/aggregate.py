"""Reads results/rows.jsonl, writes results/summary.json. python3 -I aggregate.py (standard library only)."""
import json, os, math, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(HERE, "results", "rows.jsonl"))]
ok_rows = [r for r in rows if not r["error"]]

def wilson(k, n, z=1.96):
    if n == 0: return (None, None)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0, c - h), 3), round(min(1, c + h), 3))

def block(rs):
    n = len(rs); k = {x: sum(r["kind"] == x for r in rs) for x in ("clean", "fenced", "prose", "broken")}
    breaks = n - k["clean"]          # a bare json.loads() on the reply fails
    wrong = sum(1 for r in rs if r["kind"] != "broken" and not r["content_ok"])
    return dict(n=n, **k, bare_json_loads_fails=breaks, bare_break_rate=round(breaks / n, 3), bare_break_ci95=wilson(breaks, n),
                unparseable_even_after_cleanup=k["broken"], unparseable_ci95=wilson(k["broken"], n),
                parsed_but_content_wrong=wrong,
                truncated=sum(1 for r in rs if r["finish_reason"] and "MAX_TOKENS" in r["finish_reason"]),
                median_seconds=round(st.median(r["seconds"] for r in rs), 2) if rs else None,
                median_output_tokens=st.median(r["output_tokens"] for r in rs) if rs else None,
                median_thought_tokens=st.median(r["thought_tokens"] for r in rs) if rs else None)

out = dict(models={}, by_group={}, pooled=block(ok_rows), calls_ok=len(ok_rows), calls_error=len(rows) - len(ok_rows),
           total_attempts=sum(r["attempts"] for r in rows), http_429=sum(r["n429"] for r in rows), failures=[])
for m in sorted({r["model"] for r in ok_rows}):
    rs = [r for r in ok_rows if r["model"] == m]
    out["models"][m] = block(rs)
    out["by_group"][m] = {g: block([r for r in rs if r["group"] == g])["bare_json_loads_fails"] for g in ("flat", "tricky", "big")}
for r in ok_rows:
    if r["kind"] != "clean" or not r["content_ok"]:
        out["failures"].append(dict(model=r["model"], prompt=r["prompt_id"], kind=r["kind"], content_ok=r["content_ok"], finish=r["finish_reason"]))
json.dump(out, open(os.path.join(HERE, "results", "summary.json"), "w"), indent=1)
for m, d in out["models"].items():
    print(m, "n", d["n"], "clean", d["clean"], "fenced", d["fenced"], "prose", d["prose"], "broken", d["broken"], "wrong", d["parsed_but_content_wrong"], "CI", d["bare_break_ci95"])
print("pooled", out["pooled"]); print(out["by_group"])
for f in out["failures"]: print(f)
