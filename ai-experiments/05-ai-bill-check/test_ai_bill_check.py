import io, os, sys, tempfile, unittest, contextlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_bill_check as m

def run(*argv, env=None):
    out = io.StringIO()
    old = dict(os.environ)
    if env is not None: os.environ.pop("GEMINI_API_KEY", None); os.environ.update(env)
    try:
        with contextlib.redirect_stdout(out): m.main(list(argv))
    finally: os.environ.clear(); os.environ.update(old)
    return out.getvalue()

class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); self.addCleanup(self.d.cleanup)
    def f(self, name, text):
        p = os.path.join(self.d.name, name); p_ = open(p, "w", encoding="utf8"); p_.write(text); p_.close(); return p
    def test_flesch_matches_experiment_03(self):
        # reference value computed with repo-v3/03-simple-english-prompt-test/readability.py
        self.assertEqual(m.flesch("The cat sat on the mat. It was happy."), (108.3, 9))
        self.assertEqual(m.flesch("!!!"), (None, 0))
    def test_flesch_equals_experiment_03_if_present(self):
        d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "03-simple-english-prompt-test")
        if not os.path.isdir(d): self.skipTest("experiment 03 not next to this folder")
        sys.path.insert(0, d)
        import readability
        for t in ["Water boils at 100 degrees Celsius at sea level.", "**Yes.** 17 * 23 = 391\n- one\n- two", "A DNS is a phone book for the web. It maps names to numbers."]:
            st = readability.stats(t); self.assertEqual(m.flesch(t), (st["flesch"], st["words"]))
    def test_variants_text(self):
        self.assertEqual(m.VARIANTS["plain"]("Q"), "Q")
        self.assertEqual(m.VARIANTS["brief"]("Q"), "Q\n\nBe brief.")
        self.assertTrue(m.VARIANTS["STE-style"]("Q").endswith("Give the answer first.\n\nQ"))
    def test_count_cost_math(self):
        p = self.f("a.txt", "one two three four")
        o = run("count", "--file", p, "--price-in", "1000000")  # $1M per 1M tokens = $1 per token
        tok = int(next(l for l in o.splitlines() if l.startswith("tokens:")).split()[-1])
        self.assertIn(f"per call ${tok:.6f}", o); self.assertIn("input only", o)
    def test_no_price_message(self):
        self.assertIn("no prices given", run("count", "--file", self.f("a.txt", "hello world")))
    def test_estimate_when_no_tiktoken(self):
        sys.modules["tiktoken"] = None  # makes import fail
        try: self.assertEqual(m.count_tokens("a b c d e f g h i j")[1], "ESTIMATE (no tiktoken)")
        finally: del sys.modules["tiktoken"]
    def test_compare_ratio(self):
        a, b = self.f("a.txt", "x " * 10), self.f("b.txt", "x " * 20)
        sys.modules["tiktoken"] = None
        try: o = run("compare", "--file", a, "--file", b)
        finally: del sys.modules["tiktoken"]
        self.assertIn("1.00x", o); self.assertIn("2.00x", o)
    def test_variants_dry_run_without_key(self):
        o = run("variants", "--question", "What is 2+2?", env={})
        self.assertIn("exactly 3", o); self.assertIn("DRY RUN", o); self.assertIn("Be brief.", o)

if __name__ == "__main__": unittest.main()
