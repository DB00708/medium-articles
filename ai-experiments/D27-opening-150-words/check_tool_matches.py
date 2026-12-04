"""Check: does the 32-line reader tool (opening_check.py) give the same answers as the study counter (measure.py)?
Usage: python3 -I check_tool_matches.py RAW_DIR      Prints agreement per feature over all fetched posts."""
import json, os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure
HERE = os.path.dirname(os.path.abspath(__file__))
MAP = {"asks a question": "question_in_opening", "has a heading (a # line)": "heading_in_opening", "first sentence <= 15 words": "short_first_sentence",
       "says you or your": "you_in_opening", "first sentence starts I or My": "starts_with_I"}
def main(raw):
    bodies = json.load(open(os.path.join(raw, "bodies.json"))); agree = {k: 0 for k in MAP}; n = 0
    for v in bodies.values():
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f: f.write(v["body_markdown"])
        out = subprocess.run([sys.executable, "-I", os.path.join(HERE, "opening_check.py"), f.name], capture_output=True, text=True).stdout.splitlines()
        os.unlink(f.name); n += 1
        tool = {l[:32].strip(): l[32:38].strip() == "yes" for l in out[2:]}
        ref = measure.features(v["body_markdown"])
        for k, m in MAP.items(): agree[k] += tool.get(k) == ref[m]
    print(f"posts: {n}")
    for k in MAP: print(f"{k:32} agree {agree[k]} of {n}  ({100 * agree[k] / n:.1f}%)")
if __name__ == "__main__": main(sys.argv[1])
