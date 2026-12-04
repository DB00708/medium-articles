"""verify_article_blocks.py: run every code block of the D30 article and compare the pasted output with a fresh run.
Run: python3 -I verify_article_blocks.py    Reads ../../articles-v3/D30-popularity-toolkit.md.
rank.py reads live Dev.to data, so only its shape is compared (same lines, numbers may drift)."""
import os, re, shlex, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..")
md = open(os.path.join(HERE, "..", "..", "articles-v3", "D30-popularity-toolkit.md"), encoding="utf-8").read()
blocks = re.findall(r"```(\w*)\n(.*?)```", md, flags=re.S)
SRC = {"rank.py": "D09-devto-reaction-rank", "noise_test.py": "D10-noise-test", "check_topic.py": "D13-wikipedia-most-read",
       "thumb_test.py": "D16-thumb-test", "streak_log.py": "D18-streak-log"}
ok = True
def run(cmd, tmp):
    p = subprocess.run([sys.executable] + shlex.split(cmd)[1:], cwd=tmp, capture_output=True, text=True)
    return (p.stdout or p.stderr).rstrip("\n")
with tempfile.TemporaryDirectory() as tmp:
    for f, d in SRC.items(): shutil.copy(os.path.join(R, d, f), tmp)
    shutil.copy(os.path.join(R, "D18-streak-log", "demo_log.txt"), tmp); shutil.copy(os.path.join(R, "D16-thumb-test", "demo", "demo1_banner.png"), tmp)
    py = [b for l, b in blocks if l == "python"]; assert len(py) == 1
    assert py[0].rstrip("\n") == open(os.path.join(HERE, "first_check.py")).read().rstrip("\n"), "first_check.py block differs from file"
    shutil.copy(os.path.join(HERE, "first_check.py"), tmp)
    cmds = [(i, b.strip()) for i, (l, b) in enumerate(blocks) if l == "" and b.strip().startswith("python3 -I")]
    for i, cmd in cmds:
        want = blocks[i + 1][1].rstrip("\n"); assert blocks[i + 1][0] == "text"
        got = run(cmd, tmp)
        if cmd.startswith("python3 -I rank.py"):
            same = [re.sub(r"\d+", "#", x) for x in want.splitlines()] == [re.sub(r"\d+", "#", x) for x in got.splitlines()]
        else:
            same = want == got
        print(("OK   " if same else "DIFF ") + cmd); ok &= same
print("all blocks match" if ok else "SOME BLOCKS DIFFER"); raise SystemExit(0 if ok else 1)
