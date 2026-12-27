import datetime as dt
import json
import unittest

from modifiercheck.check import build_report
from modifiercheck.render import build_html, money, render_csv, render_json, render_text


def report():
    return build_report([
        {"claim_id": "A", "cpt": "71046", "modifiers": "26,TC", "charge": "62"},
        {"claim_id": "B", "cpt": "93000", "modifiers": "ZZ", "charge": "28"},
        {"claim_id": "C", "cpt": "99213", "modifiers": "25", "charge": "145"},
        {"claim_id": "C", "cpt": "20610", "modifiers": "LT", "charge": "82"},
    ])


class TextTests(unittest.TestCase):
    def test_header_and_counts(self):
        text = render_text(report())
        self.assertIn("modifiercheck 1.0.0", text)
        self.assertIn("4 lines on 3 claims", text)
        self.assertIn("1 errors", text)

    def test_verdict(self):
        self.assertIn("fix the errors first", render_text(report()))

    def test_findings_are_readable(self):
        text = render_text(report())
        self.assertIn("professional and technical component", text)
        self.assertIn("not in the table", text)

    def test_clean_file_verdict(self):
        clean = build_report([{"claim_id": "A", "cpt": "99213"}])
        self.assertIn("clean enough to submit", render_text(clean))

    def test_money(self):
        self.assertEqual(money(1450.0), "$1,450.00")


class JsonTests(unittest.TestCase):
    def setUp(self):
        self.payload = json.loads(render_json(report()))

    def test_totals(self):
        self.assertEqual(self.payload["tool"], "modifiercheck")
        self.assertEqual(self.payload["totals"]["lines"], 4)
        self.assertEqual(self.payload["totals"]["claims"], 3)
        self.assertFalse(self.payload["totals"]["ready"])

    def test_by_rule(self):
        rules = {item["rule"]: item for item in self.payload["by_rule"]}
        self.assertEqual(rules["both_26_and_tc"]["severity"], "error")

    def test_line_findings(self):
        line = [item for item in self.payload["lines"] if item["cpt"] == "71046"][0]
        self.assertEqual(line["findings"][0]["rule"], "both_26_and_tc")
        self.assertEqual(line["modifiers"], ["26", "TC"])


class CsvTests(unittest.TestCase):
    def test_one_row_per_finding(self):
        lines = render_csv(report()).strip().splitlines()
        self.assertTrue(lines[0].startswith("row,claim_id,cpt"))
        self.assertEqual(len(lines), 3)

    def test_clean_lines_are_absent(self):
        clean = build_report([{"claim_id": "A", "cpt": "99213"}])
        self.assertEqual(len(render_csv(clean).strip().splitlines()), 1)


class HtmlTests(unittest.TestCase):
    def test_self_contained_and_light_first(self):
        page = build_html(report(), source="claims.csv", generated_at=dt.datetime(2026, 12, 27, 21, 0))
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        self.assertIn("Codifyre AI", page)
        self.assertIn("theme-toggle", page)
        self.assertIn("codifyre-modifiercheck-theme", page)
        self.assertNotIn('<body class="dark"', page)

    def test_cards_and_panels(self):
        page = build_html(report())
        self.assertIn("Verdict", page)
        self.assertIn("Findings by rule", page)
        self.assertIn("what is wrong", page)

    def test_status_pills(self):
        page = build_html(report())
        self.assertIn('class="pill error"', page)
        self.assertIn('class="pill warning"', page)
        self.assertIn('class="pill clean"', page)

    def test_escapes_data(self):
        rows = [{"claim_id": "<script>x</script>", "cpt": "99213"}]
        page = build_html(build_report(rows))
        self.assertNotIn("<script>x</script>", page)
        self.assertIn("&lt;script&gt;x&lt;/script&gt;", page)

    def test_only_external_assets_are_fonts(self):
        page = build_html(report())
        self.assertNotIn("<img", page)
        self.assertEqual(page.count("https://"), 3)


if __name__ == "__main__":
    unittest.main()
