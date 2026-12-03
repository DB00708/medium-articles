"""Pick 40 FLORES-200 devtest sentences (5-25 English words), stratified by domain (wikinews 14, wikivoyage 13, wikibooks 13), seed 7.
Usage: python3 -I select_sentences.py <path-to-flores200_dataset> ; writes data/flores_selected.jsonl
(Hinglish and the 10 everyday questions are added by hand-written files, see README.)"""
import json, random, sys, os
root = sys.argv[1]
LANGS = {"en":"eng_Latn","hi":"hin_Deva","ta":"tam_Taml","te":"tel_Telu","bn":"ben_Beng","mr":"mar_Deva",
         "ar":"arb_Arab","ja":"jpn_Jpan","es":"spa_Latn","de":"deu_Latn"}
rd = lambda c: [l.rstrip("\n") for l in open(f"{root}/devtest/{c}.devtest", encoding="utf8")]
txt = {k: rd(v) for k, v in LANGS.items()}
meta = [l.rstrip("\n").split("\t") for l in open(f"{root}/metadata_devtest.tsv", encoding="utf8")][1:]
assert len(meta) == len(txt["en"]) == 1012
by = {}
for i, s in enumerate(txt["en"]):
    if 5 <= len(s.split()) <= 25:
        by.setdefault(meta[i][1], []).append(i)
rng = random.Random(7)
quota = {"wikinews": 14, "wikivoyage": 13, "wikibooks": 13}
pick = []
for dom, n in quota.items():
    pick += rng.sample(by[dom], n)
pick.sort()
os.makedirs("data", exist_ok=True)
with open("data/flores_selected.jsonl", "w", encoding="utf8") as f:
    for j, i in enumerate(pick, 1):
        f.write(json.dumps({"id": f"F{j:02d}", "flores_devtest_line": i + 1, "domain": meta[i][1],
                            **{k: txt[k][i] for k in LANGS}}, ensure_ascii=False) + "\n")
print(len(pick), {d: len(v) for d, v in by.items()})
