"""D24 analyze: who gets the downloads on Hugging Face? Reads data/models.json + data/owners.json, writes results/summary.json.
Aggregates only: no model ids, no owner names. Run: python3 -I analyze.py
Groups (fixed before looking at the split): personal = a user account; small org = an organization with fewer than 10 members;
large org = an organization with 10 or more members. 'downloads' = the API's 30-day download count at fetch time."""
import json, os, random, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(HERE, "data", "models.json")))
O = json.load(open(os.path.join(HERE, "data", "owners.json")))
CUT = 10
def group(owner):
    o = O[owner]
    if o["type"] == "user": return "personal"
    return "small_org" if o["numUsers"] < CUT else "large_org"
for i, m in enumerate(M):
    m["rank"] = i + 1; m["owner"] = m["id"].split("/")[0]; m["group"] = group(m["owner"])
    m["derived"] = any(t.split(":")[1] in ("finetune", "quantized", "adapter", "merge") for t in m["tags"] if t.count(":") >= 2)
assert all(M[i]["downloads"] >= M[i + 1]["downloads"] for i in range(len(M) - 1))
TOT = sum(m["downloads"] for m in M)
G = ["personal", "small_org", "large_org"]
def pct(a, b): return round(100 * a / b, 1)
def block(rows, dl_total=None):
    d = [r["downloads"] for r in rows]
    return {"models": len(rows), "owners": len({r["owner"] for r in rows}), "downloads": sum(d), "median_downloads": st.median(d) if d else None,
            "share_of_downloads": pct(sum(d), dl_total or TOT), "share_derived": pct(sum(r["derived"] for r in rows), len(rows)) if rows else None}
S = {"n_models": len(M), "n_owners": len(O), "fetched": "2026-12-03", "min_downloads_in_sample": M[-1]["downloads"], "total_downloads": TOT, "org_member_cut": CUT}
S["owners_by_group"] = {g: len({m["owner"] for m in M if m["group"] == g}) for g in G}
S["groups"] = {g: block([m for m in M if m["group"] == g]) for g in G}
S["share_of_models"] = {g: pct(sum(m["group"] == g for m in M), len(M)) for g in G}
# rank bands: does the mix change down the list?
bands = [("1-100", 1, 100), ("101-1000", 101, 1000), ("1001-3000", 1001, 3000)]
S["bands"] = {}
for name, lo, hi in bands:
    rows = [m for m in M if lo <= m["rank"] <= hi]; t = sum(r["downloads"] for r in rows)
    S["bands"][name] = {g: {"models": sum(r["group"] == g for r in rows), "share_of_models": pct(sum(r["group"] == g for r in rows), len(rows)),
                            "share_of_downloads": pct(sum(r["downloads"] for r in rows if r["group"] == g), t)} for g in G}
# concentration inside each group: top 10 owners' share of the group's downloads
S["top10_owner_share_within_group"] = {}
for g in G:
    by = {}
    for m in M:
        if m["group"] == g: by[m["owner"]] = by.get(m["owner"], 0) + m["downloads"]
    v = sorted(by.values(), reverse=True)
    S["top10_owner_share_within_group"][g] = pct(sum(v[:10]), sum(v))
# owners: median downloads per owner (sum of their listed models) and models per owner
S["per_owner"] = {}
for g in G:
    by, n = {}, {}
    for m in M:
        if m["group"] == g: by[m["owner"]] = by.get(m["owner"], 0) + m["downloads"]; n[m["owner"]] = n.get(m["owner"], 0) + 1
    S["per_owner"][g] = {"median_downloads": st.median(by.values()), "median_models": st.median(n.values()), "owners_with_one_model": pct(sum(1 for x in n.values() if x == 1), len(n))}
# new models: created in the last 12 months before the fetch
rec = [m for m in M if (m["createdAt"] or "") >= "2025-12-03"]; trec = sum(r["downloads"] for r in rec)
S["created_last_12_months"] = {"models": len(rec), "share_of_sample": pct(len(rec), len(M)),
    **{g: {"models": sum(r["group"] == g for r in rec), "share_of_downloads": pct(sum(r["downloads"] for r in rec if r["group"] == g), trec)} for g in G}}
# bootstrap 95% range for each group's share of downloads (resample owners, 1,000 times, seed 7)
random.seed(7)
owners = sorted({m["owner"] for m in M}); by_o = {o: [m for m in M if m["owner"] == o] for o in owners}
boots = {g: [] for g in G}
for _ in range(1000):
    pick = [random.choice(owners) for _ in owners]; tot = {g: 0 for g in G}
    for o in pick:
        for m in by_o[o]: tot[m["group"]] += m["downloads"]
    s = sum(tot.values())
    for g in G: boots[g].append(100 * tot[g] / s)
S["ci95_share_of_downloads"] = {g: [round(sorted(b)[25], 1), round(sorted(b)[974], 1)] for g, b in boots.items()}
# sensitivity: other member cuts
S["sensitivity_member_cut"] = {}
for cut in (5, 10, 20, 50):
    S["sensitivity_member_cut"][str(cut)] = {"small_org": pct(sum(m["downloads"] for m in M if O[m["owner"]]["type"] == "org" and O[m["owner"]]["numUsers"] < cut), TOT),
                                              "large_org": pct(sum(m["downloads"] for m in M if O[m["owner"]]["type"] == "org" and O[m["owner"]]["numUsers"] >= cut), TOT)}
# the single biggest owner's share (no name)
by = {}
for m in M: by[m["owner"]] = by.get(m["owner"], 0) + m["downloads"]
v = sorted(by.values(), reverse=True)
S["top1_owner_share"] = pct(v[0], TOT); S["top10_owner_share"] = pct(sum(v[:10]), TOT)
# two-way split: personal account vs any organization (no member cut needed)
S["two_way"] = {}
for name, rows in (("personal", [m for m in M if m["group"] == "personal"]), ("org", [m for m in M if m["group"] != "personal"])):
    orig = [r for r in rows if not r["derived"]]; der = [r for r in rows if r["derived"]]
    S["two_way"][name] = {**block(rows), "owners_in_sample": len({r["owner"] for r in rows}),
        "share_of_models": pct(len(rows), len(M)), "original_models": len(orig), "derived_models": len(der),
        "original_share_of_all_downloads": pct(sum(r["downloads"] for r in orig), TOT), "derived_share_of_all_downloads": pct(sum(r["downloads"] for r in der), TOT),
        "median_downloads_original": st.median(r["downloads"] for r in orig), "median_downloads_derived": st.median(r["downloads"] for r in der)}
S["owners_in_sample_share_personal"] = pct(S["owners_by_group"]["personal"], len(O))
S["downloads_at_rank"] = {str(r): M[r - 1]["downloads"] for r in (100, 1000, 3000)}
S["personal_models_in_top100_rank_list"] = sorted(m["rank"] for m in M if m["group"] == "personal")[:5]
bo = {}
for g_name, pred in (("personal", lambda m: m["group"] == "personal"), ("org", lambda m: m["group"] != "personal")):
    bo[g_name] = [[round(100 * sum(r["downloads"] for r in M if lo <= r["rank"] <= hi and pred(r)) / sum(r["downloads"] for r in M if lo <= r["rank"] <= hi), 1)] for _, lo, hi in bands]
S["two_way_band_download_share"] = {k: [x[0] for x in v] for k, v in bo.items()}
json.dump(S, open(os.path.join(HERE, "results", "summary.json"), "w"), indent=1)
print(json.dumps(S, indent=1))
