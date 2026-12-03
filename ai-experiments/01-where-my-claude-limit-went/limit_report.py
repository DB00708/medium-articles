#!/usr/bin/env python3
"""Where did my Claude Code tokens go? Offline, stdlib only.

Reads ~/.claude/projects/**/*.jsonl and uses ONLY: record type, timestamp,
sessionId (to group), message.id, message.model, message.usage numbers.
It never reads, prints or stores message text, tool data, paths or ids.
Sessions are numbered 1..N by start time.

De-duplication: Claude Code writes one record per content block of an
assistant message, all with the same message.id and identical input/cache
numbers; output_tokens grows as the stream finishes. Resumed/forked sessions
also copy old records into new files. We count each message.id ONCE across
all files, keeping the largest output_tokens seen, and credit it to the
session where it first appeared.
"""
import argparse, glob, json, os, statistics, sys
from collections import defaultdict
from datetime import datetime

TYPES = ["input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"]
LABEL = {"input_tokens": "fresh input", "cache_creation_input_tokens": "cache write",
         "cache_read_input_tokens": "cache read", "output_tokens": "output"}


def parse_ts(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def load(root):
    files = glob.glob(os.path.join(root, "**", "*.jsonl"), recursive=True)
    best = {}          # message id -> dict
    per_file = []      # for turn-growth: list of (is_main, [(ts, id)])
    raw_records = 0
    for f in files:
        is_main = "/subagents/" not in f.replace(os.sep, "/")
        seen_in_file = {}
        try:
            fh = open(f, errors="ignore")
        except OSError:
            continue
        with fh:
            for line in fh:
                if '"assistant"' not in line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("type") != "assistant":
                    continue
                m = r.get("message") or {}
                u = m.get("usage")
                mid = m.get("id")
                model = m.get("model") or "unknown"
                if not u or not mid or model == "<synthetic>":
                    continue
                raw_records += 1
                ts = parse_ts(r.get("timestamp") or "")
                sid = r.get("sessionId") or os.path.basename(f)
                nums = {k: int(u.get(k) or 0) for k in TYPES}
                cc = u.get("cache_creation") if isinstance(u.get("cache_creation"), dict) else {}
                nums["cache_write_1h_tokens"] = int(cc.get("ephemeral_1h_input_tokens") or 0)
                cur = best.get(mid)
                if cur is None:
                    best[mid] = dict(ts=ts, sid=sid, model=model, **nums)
                else:
                    if nums["output_tokens"] > cur["output_tokens"]:
                        cur["output_tokens"] = nums["output_tokens"]
                    if ts is not None and (cur["ts"] is None or ts < cur["ts"]):
                        cur["ts"], cur["sid"] = ts, sid
                prev = seen_in_file.get(mid)
                if prev is None:
                    seen_in_file[mid] = [ts, nums["cache_read_input_tokens"], sum(nums[k] for k in TYPES)]
                else:
                    prev[2] = max(prev[2], sum(nums[k] for k in TYPES))
        per_file.append((is_main, sorted(seen_in_file.values(), key=lambda x: (x[0] is None, x[0]))))
    return best, per_file, raw_records, len(files)


def pct(a, b):
    return 100.0 * a / b if b else 0.0


def median(xs):
    return statistics.median(xs) if xs else None


def build(root):
    best, per_file, raw, nfiles = load(root)
    msgs = list(best.values())
    tot = {k: sum(m[k] for m in msgs) for k in TYPES}
    grand = sum(tot.values())
    by_model = defaultdict(lambda: dict.fromkeys(TYPES, 0) | {"messages": 0, "cache_write_1h_tokens": 0})
    by_day = defaultdict(lambda: dict.fromkeys(TYPES, 0) | {"messages": 0})
    sess = defaultdict(list)
    for m in msgs:
        bm = by_model[m["model"]]; bm["messages"] += 1; bm["cache_write_1h_tokens"] += m["cache_write_1h_tokens"]
        d = datetime.fromtimestamp(m["ts"]).strftime("%Y-%m-%d") if m["ts"] else "unknown"
        bd = by_day[d]; bd["messages"] += 1
        for k in TYPES:
            bm[k] += m[k]; bd[k] += m[k]
        sess[m["sid"]].append(m)
    order = sorted(sess.values(), key=lambda v: min((x["ts"] or 1e18) for x in v))
    sessions = []
    for i, v in enumerate(order, 1):
        t = {k: sum(x[k] for x in v) for k in TYPES}
        total = sum(t.values())
        ts = [x["ts"] for x in v if x["ts"]]
        sessions.append(dict(session=i, turns=len(v), total_tokens=total, cache_read_tokens=t["cache_read_input_tokens"],
                             cache_read_share_pct=round(pct(t["cache_read_input_tokens"], total), 2),
                             output_tokens=t["output_tokens"],
                             hours_span=round((max(ts) - min(ts)) / 3600, 2) if ts else None,
                             start_day=datetime.fromtimestamp(min(ts)).strftime("%Y-%m-%d") if ts else None))
    # turn growth: per log file (one context window each), main conversations only
    marks = [1, 10, 50, 100, 200, 500]
    growth = {}
    for mk in marks:
        reads = [t[mk - 1][1] for ismain, t in per_file if ismain and len(t) >= mk]
        growth[mk] = dict(files=len(reads), median_cache_read_per_turn=median(reads),
                          median_total_per_turn=median([t[mk - 1][2] for ismain, t in per_file if ismain and len(t) >= mk]))
    # cache-read share by session-length bucket
    buckets = [(1, 10), (11, 50), (51, 200), (201, 1000), (1001, 10**9)]
    bk = []
    for lo, hi in buckets:
        ss = [s for s in sessions if lo <= s["turns"] <= hi]
        tt = sum(s["total_tokens"] for s in ss); rr = sum(s["cache_read_tokens"] for s in ss)
        bk.append(dict(turns=f"{lo}-{hi}" if hi < 10**9 else f"{lo}+", sessions=len(ss), total_tokens=tt,
                       cache_read_share_pct=round(pct(rr, tt), 2),
                       median_session_cache_read_share_pct=median([s["cache_read_share_pct"] for s in ss])))
    days = sorted(d for d in by_day if d != "unknown")
    return dict(
        log_files=nfiles, assistant_records_read=raw, unique_assistant_messages=len(msgs), sessions=len(sessions),
        date_range=[days[0], days[-1]] if days else None,
        totals=tot, grand_total_tokens=grand,
        shares_pct={LABEL[k]: round(pct(tot[k], grand), 3) for k in TYPES},
        by_model=by_model, by_day=dict(sorted(by_day.items())), sessions_detail=sessions,
        longest_sessions=sorted(sessions, key=lambda s: -s["turns"])[:10],
        turn_growth=growth, cache_read_share_by_session_length=bk)


def report(R, out=sys.stdout):
    p = lambda *a: print(*a, file=out)
    p("CLAUDE CODE TOKEN REPORT (offline; numbers only)")
    p(f"log files: {R['log_files']}  assistant records read: {R['assistant_records_read']}  "
      f"unique messages: {R['unique_assistant_messages']}  sessions: {R['sessions']}")
    p(f"date range: {R['date_range'][0]} to {R['date_range'][1]}" if R["date_range"] else "date range: n/a")
    p("\nTOTAL TOKENS BY TYPE")
    for k in TYPES:
        p(f"  {LABEL[k]:<12}{R['totals'][k]:>16,}  {R['shares_pct'][LABEL[k]]:>8.3f}%")
    p(f"  {'all':<12}{R['grand_total_tokens']:>16,}")
    p("\nBY MODEL (tokens: input / cache write / cache read / output; messages)")
    for m, v in sorted(R["by_model"].items(), key=lambda x: -sum(x[1][k] for k in TYPES)):
        p(f"  {m:<28}{v['input_tokens']:>12,}{v['cache_creation_input_tokens']:>14,}{v['cache_read_input_tokens']:>16,}{v['output_tokens']:>12,}  {v['messages']:>7,} msgs")
    p("\nBY DAY (total tokens, cache-read share, messages)")
    for d, v in R["by_day"].items():
        t = sum(v[k] for k in TYPES)
        p(f"  {d}{t:>16,}  {pct(v['cache_read_input_tokens'], t):>6.1f}%  {v['messages']:>6,}")
    p("\nCACHE-READ SHARE BY SESSION LENGTH (turns = unique assistant messages)")
    for b in R["cache_read_share_by_session_length"]:
        p(f"  {b['turns']:>8} turns  sessions {b['sessions']:>4}  tokens {b['total_tokens']:>16,}  cache-read share {b['cache_read_share_pct']:>6.2f}%  median per-session {b['median_session_cache_read_share_pct']}")
    p("\nLONGEST SESSIONS (numbered by start order)")
    for s in R["longest_sessions"]:
        p(f"  #{s['session']:<5} turns {s['turns']:>6,}  total {s['total_tokens']:>14,}  cache-read {s['cache_read_share_pct']:>6.2f}%  span {s['hours_span']} h")
    p("\nCOST OF A TURN AS A CONVERSATION GROWS (one log file = one context; main conversations)")
    for mk, g in R["turn_growth"].items():
        if g["files"]:
            p(f"  turn {mk:>4}: files {g['files']:>5}  median cache read {g['median_cache_read_per_turn']:>10,.0f}  median total {g['median_total_per_turn']:>10,.0f}")
        else:
            p(f"  turn {mk:>4}: no file that long")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=os.path.expanduser("~/.claude/projects"))
    ap.add_argument("--json", metavar="OUT.json")
    a = ap.parse_args()
    R = build(a.root)
    report(R)
    if a.json:
        with open(a.json, "w") as f:
            json.dump(R, f, indent=1)


if __name__ == "__main__":
    main()
