import contextlib
import io
import json
import os
import tempfile
import unittest

from modifiercheck.cli import main

CLAIMS = """claim_id,cpt,modifiers,units,charge,pos
A,71046,"26,TC",1,62.00,22
B,93000,ZZ,1,28.00,11
C,99213,25,1,145.00,11
C,20610,LT,1,82.00,11
"""

CLEAN = """claim_id,cpt,modifiers,charge
A,99213,,145.00
"""


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "claims.csv")
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write(CLAIMS)
        self.clean_path = os.path.join(self.tmp, "clean.csv")
        with open(self.clean_path, "w", encoding="utf-8") as handle:
            handle.write(CLEAN)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_text_output(self):
        code, out, _ = self.run_cli(self.path)
        self.assertEqual(code, 1)
        self.assertIn("4 lines on 3 claims", out)

    def test_json_output(self):
        code, out, _ = self.run_cli(self.path, "--format", "json", "--fail-on", "never")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["totals"]["claims"], 3)

    def test_csv_output(self):
        code, out, _ = self.run_cli(self.path, "--format", "csv", "--fail-on", "never")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("row,claim_id,cpt"))

    def test_html_written(self):
        target = os.path.join(self.tmp, "report.html")
        code, _, err = self.run_cli(self.path, "--html", target, "--fail-on", "never")
        self.assertEqual(code, 0)
        self.assertIn("Codifyre AI", open(target, encoding="utf-8").read())
        self.assertIn("wrote", err)

    def test_quiet_writes_html_only(self):
        target = os.path.join(self.tmp, "quiet.html")
        code, out, _ = self.run_cli(self.path, "--html", target, "--quiet", "--fail-on", "never")
        self.assertEqual(code, 0)
        self.assertEqual(out, "")
        self.assertTrue(os.path.exists(target))

    def test_fail_on_error_is_default(self):
        code, _, err = self.run_cli(self.path)
        self.assertEqual(code, 1)
        self.assertIn("with errors", err)

    def test_fail_on_warning(self):
        code, _, err = self.run_cli(self.path, "--fail-on", "warning")
        self.assertEqual(code, 1)
        self.assertIn("with errors", err)

    def test_fail_on_never(self):
        self.assertEqual(self.run_cli(self.path, "--fail-on", "never")[0], 0)

    def test_clean_file_exits_zero(self):
        code, out, _ = self.run_cli(self.clean_path)
        self.assertEqual(code, 0)
        self.assertIn("clean enough to submit", out)

    def test_explain_one_modifier(self):
        code, out, _ = self.run_cli("--modifier", "59")
        self.assertEqual(code, 0)
        self.assertIn("Distinct procedural service", out)

    def test_explain_unknown_modifier_exits_one(self):
        code, _, err = self.run_cli("--modifier", "ZZ")
        self.assertEqual(code, 1)
        self.assertIn("not in the table", err)

    def test_list_modifiers(self):
        code, out, _ = self.run_cli("--list-modifiers")
        self.assertEqual(code, 0)
        self.assertGreater(len(out.splitlines()), 50)

    def test_missing_file_exits_two(self):
        code, _, err = self.run_cli(os.path.join(self.tmp, "nope.csv"))
        self.assertEqual(code, 2)
        self.assertIn("modifiercheck:", err)

    def test_missing_cpt_column_exits_two(self):
        thin = os.path.join(self.tmp, "thin.csv")
        with open(thin, "w", encoding="utf-8") as handle:
            handle.write("claim_id,modifiers\nA,25\n")
        code, _, err = self.run_cli(thin)
        self.assertEqual(code, 2)
        self.assertIn("cpt", err)

    def test_no_arguments_errors(self):
        with self.assertRaises(SystemExit) as caught:
            main([])
        self.assertEqual(caught.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
