import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from silencescope.__main__ import main

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"


class CLITest(unittest.TestCase):
    def run_cli(self, name, *flags):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main([str(EX / "policy.json"), str(EX / name), *flags])
        return code, out.getvalue(), err.getvalue()

    def test_pass(self):
        code, out, err = self.run_cli("approved.json")
        self.assertEqual((code,err), (0,""))
        self.assertIn("PASS",out)

    def test_golden(self):
        code, out, err = self.run_cli("candidate.json","--baseline",str(EX/"baseline.json"),"--json")
        self.assertEqual((code,err), (1,""))
        self.assertEqual(json.loads(out), json.loads((EX/"report.json").read_text()))

    def test_block(self):
        code, out, err = self.run_cli("candidate.json","--baseline",str(EX/"baseline.json"))
        self.assertEqual((code,err), (1,""))
        for expected in ["SS04 checkout","unapproved m3","added=900s","worst"]:
            self.assertIn(expected,out)

    def test_invalid(self):
        for name in ["missing", "policy.json"]:
            code, out, err = self.run_cli(name)
            self.assertEqual((code,out), (2,""))
            self.assertIn("INVALID",err)

    def test_require_baseline(self):
        self.assertEqual(self.run_cli("approved.json","--deny-new")[0], 2)

    def test_private_values(self):
        rows = json.loads((EX/"baseline.json").read_text())
        rows[0].update(comment="SECRET",createdBy="SECRET")
        rows[0]["matchers"][0]["value"] = "SECRET"
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "SECRET.json"
            for regex in [False, True]:
                rows[0]["matchers"][0].update(value="SECRET+", isRegex=regex)
                path.write_text(json.dumps(rows))
                code, out, err = self.run_cli(path, "--json")
                self.assertEqual(code, 2 if regex else 0)
                self.assertNotIn("SECRET",out+err)
