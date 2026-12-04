"""time_checks.py: run the five checks from the D30 post in a clean temp folder and time each one.
Run: python3 -I time_checks.py     (needs network for rank.py and check_topic.py; Pillow for thumb_test.py)
Copies each script from its own experiment folder (../D09-.., ../D10-.., ../D13-.., ../D16-.., ../D18-..),
runs it as the post says, and saves seconds and the last output line to results/timings.json and each full output to results/out_<key>.txt.
Aggregate numbers only: no names, no URLs."""
import json, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..")
CHECKS = [  # (key, source folder, files to copy, command after python3 -I)
    ("row",   "D09-devto-reaction-rank", ["rank.py"],                                ["rank.py", "rust", "20"]),
    ("luck",  "D10-noise-test",          ["noise_test.py"],                          ["noise_test.py"]),
    ("topic", "D13-wikipedia-most-read", ["check_topic.py"],                         ["check_topic.py", "Superman_(2025_film)"]),
    ("cover", "D16-thumb-test",          ["thumb_test.py", "demo/demo1_banner.png"], ["thumb_test.py", "demo1_banner.png"]),
    ("days",  "D18-streak-log",          ["streak_log.py", "demo_log.txt"],          ["streak_log.py", "demo_log.txt"]),
]
out = {}
for key, folder, files, cmd in CHECKS:
    with tempfile.TemporaryDirectory() as tmp:
        for f in files:
            shutil.copy(os.path.join(R, folder, f), os.path.join(tmp, os.path.basename(f)))
        t0 = time.time()
        p = subprocess.run([sys.executable, "-I"] + cmd, cwd=tmp, capture_output=True, text=True)
        secs = time.time() - t0
    open(os.path.join(HERE, "results", f"out_{key}.txt"), "w").write(p.stdout or p.stderr)
    lines = [l for l in (p.stdout or p.stderr).splitlines() if l.strip()]
    out[key] = {"seconds": round(secs, 2), "exit_code": p.returncode, "lines": len(lines), "last_line": lines[-1][:120] if lines else ""}
    print(f"{key:6} {secs:6.2f} s  exit {p.returncode}  {out[key]['last_line']}")
json.dump(out, open(os.path.join(HERE, "results", "timings.json"), "w"), indent=1)
