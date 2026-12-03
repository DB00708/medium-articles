"""Aggregate results: which question features go with votes (score) on Stack Overflow."""
import json, re, random, statistics as st, collections
rows = json.load(open("data/questions.json"))
def feat(r):
    b = r["body"]
    code = len(re.findall(r"<pre", b))
    img = len(re.findall(r"<img", b))
    text = re.sub(r"<pre.*?</pre>", " ", b, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    return {"score": r["score"], "tw": len(r["title"].split()), "code": code, "img": img,
            "bw": len(text.split()), "q": r["title"].strip().endswith("?"), "ans": r["answers"] > 0,
            "tags": r["tags"], "day": r["day"]}
F = [feat(r) for r in rows]
random.seed(7)
def med(xs): return st.median(xs) if xs else None
def pos(xs): return round(100*sum(1 for x in xs if x >= 1)/len(xs), 1) if xs else None
def boot(a, b, n=2000):
    d = []
    for _ in range(n):
        d.append(st.mean(random.choices(a, k=len(a))) - st.mean(random.choices(b, k=len(b))))
    d.sort(); return round(d[int(.025*n)], 3), round(d[int(.975*n)], 3)
def group(name, pred_list):
    out = {}
    for lab, p in pred_list:
        s = [f["score"] for f in F if p(f)]
        out[lab] = {"n": len(s), "median": med(s), "mean": round(st.mean(s), 3), "pct_score_1plus": pos(s),
                    "pct_score_3plus": round(100*sum(1 for x in s if x >= 3)/len(s), 1) if s else None}
    return out
R = {"n": len(F), "days": sorted(set(f["day"] for f in F))}
allsc = [f["score"] for f in F]
R["overall"] = {"median": med(allsc), "mean": round(st.mean(allsc), 3), "pct_zero_or_less": round(100*sum(1 for x in allsc if x <= 0)/len(allsc), 1),
                "pct_1plus": pos(allsc), "pct_3plus": round(100*sum(1 for x in allsc if x >= 3)/len(allsc), 1),
                "max": max(allsc), "min": min(allsc),
                "top10pct_share_of_positive_votes": None}
pv = sorted([x for x in allsc if x > 0], reverse=True)
k = max(1, len(F)//10)
R["overall"]["top10pct_share_of_positive_votes"] = round(100*sum(sorted(allsc, reverse=True)[:k])/sum(pv), 1)
R["title_words"] = group("tw", [("3-6", lambda f: f["tw"] <= 6), ("7-9", lambda f: 7 <= f["tw"] <= 9), ("10-12", lambda f: 10 <= f["tw"] <= 12), ("13+", lambda f: f["tw"] >= 13)])
R["body_words"] = group("bw", [("under 50", lambda f: f["bw"] < 50), ("50-99", lambda f: 50 <= f["bw"] < 100), ("100-199", lambda f: 100 <= f["bw"] < 200), ("200+", lambda f: f["bw"] >= 200)])
R["code"] = group("code", [("no code block", lambda f: f["code"] == 0), ("1 block", lambda f: f["code"] == 1), ("2 blocks", lambda f: f["code"] == 2), ("3+ blocks", lambda f: f["code"] >= 3)])
R["image"] = group("img", [("no image", lambda f: f["img"] == 0), ("has image", lambda f: f["img"] >= 1)])
R["question_mark"] = group("q", [("no ? in title", lambda f: not f["q"]), ("title ends in ?", lambda f: f["q"])])
R["tags"] = group("tags", [("1-2 tags", lambda f: f["tags"] <= 2), ("3 tags", lambda f: f["tags"] == 3), ("4-5 tags", lambda f: f["tags"] >= 4)])
# image gap inside code groups
R["image_within_code"] = {}
for lab, cp in [("no code", lambda f: f["code"] == 0), ("code", lambda f: f["code"] >= 1)]:
    R["image_within_code"][lab] = group("i", [("no image", lambda f, cp=cp: cp(f) and f["img"] == 0), ("has image", lambda f, cp=cp: cp(f) and f["img"] >= 1)])
R["code_within_body"] = {}
for lab, bp in [("under 100 words", lambda f: f["bw"] < 100), ("100+ words", lambda f: f["bw"] >= 100)]:
    R["code_within_body"][lab] = group("c", [("no code", lambda f, bp=bp: bp(f) and f["code"] == 0), ("code", lambda f, bp=bp: bp(f) and f["code"] >= 1)])
# bootstrap CI for difference in mean score, and in 1+ share
def ci_mean(pa, pb):
    a = [f["score"] for f in F if pa(f)]; b = [f["score"] for f in F if pb(f)]
    return boot(a, b)
R["ci_mean_gap"] = {
  "code_minus_nocode": ci_mean(lambda f: f["code"] >= 1, lambda f: f["code"] == 0),
  "image_minus_noimage": ci_mean(lambda f: f["img"] >= 1, lambda f: f["img"] == 0),
  "body200_minus_under50": ci_mean(lambda f: f["bw"] >= 200, lambda f: f["bw"] < 50),
  "title13_minus_3to6": ci_mean(lambda f: f["tw"] >= 13, lambda f: f["tw"] <= 6),
  "qmark_minus_none": ci_mean(lambda f: f["q"], lambda f: not f["q"]),
}
def ci_share(pa, pb, thr, n=2000):
    a = [f["score"] >= thr for f in F if pa(f)]; b = [f["score"] >= thr for f in F if pb(f)]
    d = sorted(100*(st.mean(random.choices(a, k=len(a))) - st.mean(random.choices(b, k=len(b)))) for _ in range(n))
    return round(d[int(.025*n)], 1), round(d[int(.975*n)], 1)
R["ci_pct_gap_image"] = {"3plus": ci_share(lambda f: f["img"] >= 1, lambda f: f["img"] == 0, 3),
                         "1plus": ci_share(lambda f: f["img"] >= 1, lambda f: f["img"] == 0, 1)}
R["ci_pct_gap_code"] = {"3plus": ci_share(lambda f: f["code"] >= 1, lambda f: f["code"] == 0, 3),
                        "1plus": ci_share(lambda f: f["code"] >= 1, lambda f: f["code"] == 0, 1)}
R["ci_pct_gap_body200"] = {"3plus": ci_share(lambda f: f["bw"] >= 200, lambda f: f["bw"] < 50, 3)}
R["image_by_day_pct_3plus"] = {d: [round(100*sum(1 for f in F if f["day"]==d and (f["img"]>=1)==flag and f["score"]>=3)/max(1,sum(1 for f in F if f["day"]==d and (f["img"]>=1)==flag)),1) for flag in (False, True)] for d in R["days"]}
R["image_share_of_questions_pct"] = round(100*sum(1 for f in F if f["img"]>=1)/len(F),1)
R["score_buckets_pct"] = {lab: round(100*sum(1 for x in allsc if p(x))/len(allsc), 1) for lab, p in
    [("0 or below", lambda x: x <= 0), ("1-2", lambda x: 1 <= x <= 2), ("3-9", lambda x: 3 <= x <= 9), ("10+", lambda x: x >= 10)]}
R["gap_3plus_pts"] = {}
for lab, pa, pb in [("image vs none", lambda f: f["img"]>=1, lambda f: f["img"]==0),
                    ("200+ words vs under 50", lambda f: f["bw"]>=200, lambda f: f["bw"]<50),
                    ("13+ title words vs 3-6", lambda f: f["tw"]>=13, lambda f: f["tw"]<=6),
                    ("code block vs none", lambda f: f["code"]>=1, lambda f: f["code"]==0),
                    ("title ends in ? vs not", lambda f: f["q"], lambda f: not f["q"]),
                    ("4-5 tags vs 1-2", lambda f: f["tags"]>=4, lambda f: f["tags"]<=2)]:
    a = [f["score"]>=3 for f in F if pa(f)]; b = [f["score"]>=3 for f in F if pb(f)]
    R["gap_3plus_pts"][lab] = {"gap": round(100*(st.mean(a)-st.mean(b)), 1), "ci95": ci_share(pa, pb, 3), "n_a": len(a), "n_b": len(b)}
R["per_day_pct_1plus"] = {d: pos([f["score"] for f in F if f["day"] == d]) for d in R["days"]}
json.dump(R, open("results/summary.json", "w"), indent=1)
print(json.dumps(R, indent=1))
