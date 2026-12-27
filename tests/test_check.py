import os
import tempfile
import unittest

from modifiercheck.check import (
    ERROR,
    WARNING,
    ClaimError,
    Finding,
    build_report,
    parse_money,
    read_rows,
)


def line(**overrides):
    base = {"claim_id": "C1", "cpt": "99213", "modifiers": "", "charge": "100"}
    base.update(overrides)
    return base


def rules(report):
    return [finding.rule for item in report.lines for finding in item.findings]


class MoneyTests(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(parse_money("120"), 120.0)

    def test_dollars_and_commas(self):
        self.assertEqual(parse_money("$1,450.00"), 1450.0)

    def test_parentheses(self):
        self.assertEqual(parse_money("(40.00)"), -40.0)

    def test_blank(self):
        self.assertEqual(parse_money(""), 0.0)

    def test_nonsense(self):
        with self.assertRaises(ValueError):
            parse_money("a lot")


class FindingTests(unittest.TestCase):
    def test_bad_severity(self):
        with self.assertRaises(ValueError):
            Finding("fatal", "x", "y")

    def test_label_comes_from_the_table(self):
        self.assertEqual(Finding(ERROR, "both_26_and_tc", "").label, "professional and technical component on the same line")

    def test_unknown_rule_label_falls_back_to_the_rule(self):
        self.assertEqual(Finding(ERROR, "made_up", "").label, "made_up")


class LineRuleTests(unittest.TestCase):
    def test_clean_line(self):
        report = build_report([line(modifiers="25"), line(cpt="20610", modifiers="LT")])
        self.assertEqual(rules(report), [])

    def test_bad_format(self):
        self.assertIn("bad_format", rules(build_report([line(modifiers="123")])))

    def test_unknown_modifier_is_a_warning(self):
        report = build_report([line(modifiers="ZZ")])
        self.assertIn("unknown_modifier", rules(report))
        self.assertEqual(report.lines[0].findings[0].severity, WARNING)

    def test_duplicate_modifier(self):
        self.assertIn("duplicate_modifier", rules(build_report([line(modifiers="LT,LT")])))

    def test_too_many_modifiers(self):
        self.assertIn("too_many_modifiers", rules(build_report([line(modifiers="LT,59,50,51,XS")])))

    def test_25_on_a_non_em_code(self):
        self.assertIn("em_25_on_non_em", rules(build_report([line(cpt="20610", modifiers="25")])))

    def test_59_with_an_x_modifier(self):
        self.assertIn("59_with_x", rules(build_report([line(cpt="29881", modifiers="59,XS")])))

    def test_26_and_tc_together(self):
        self.assertIn("both_26_and_tc", rules(build_report([line(cpt="71046", modifiers="26,TC")])))

    def test_lt_and_rt_together(self):
        self.assertIn("both_lt_and_rt", rules(build_report([line(cpt="73562", modifiers="LT,RT")])))

    def test_50_with_a_side(self):
        self.assertIn("bilateral_with_side", rules(build_report([line(cpt="69210", modifiers="50,LT")])))

    def test_50_with_51(self):
        self.assertIn("bilateral_with_51", rules(build_report([line(cpt="69210", modifiers="50,51")])))

    def test_51_on_an_add_on(self):
        self.assertIn("51_on_add_on", rules(build_report([line(cpt="96375", modifiers="51")])))

    def test_76_and_77_together(self):
        self.assertIn("both_76_and_77", rules(build_report([line(cpt="93000", modifiers="76,77")])))

    def test_clean_em_with_procedure(self):
        report = build_report([line(modifiers="25"), line(cpt="20610", modifiers="LT")])
        self.assertTrue(report.lines[0].clean)


class ClaimRuleTests(unittest.TestCase):
    def test_25_without_a_procedure(self):
        report = build_report([line(modifiers="25")])
        self.assertIn("25_without_procedure", rules(report))

    def test_25_with_a_procedure_is_fine(self):
        report = build_report([line(modifiers="25"), line(cpt="20610")])
        self.assertNotIn("25_without_procedure", rules(report))

    def test_duplicate_line(self):
        report = build_report([line(cpt="93000"), line(cpt="93000")])
        self.assertEqual(rules(report).count("duplicate_line"), 2)

    def test_same_code_different_modifiers_is_not_a_duplicate(self):
        report = build_report([line(cpt="93000", modifiers="LT"), line(cpt="93000", modifiers="RT")])
        self.assertNotIn("duplicate_line", rules(report))

    def test_59_on_every_line(self):
        report = build_report([
            line(cpt="29881", modifiers="59"),
            line(cpt="29880", modifiers="59"),
            line(cpt="29876", modifiers="59"),
        ])
        self.assertEqual(rules(report).count("59_on_every_line"), 3)

    def test_two_lines_with_59_is_not_every_line(self):
        report = build_report([
            line(cpt="29881", modifiers="59"),
            line(cpt="29880", modifiers="59"),
        ])
        self.assertNotIn("59_on_every_line", rules(report))

    def test_repeat_without_original(self):
        report = build_report([line(cpt="97110", modifiers="76")])
        self.assertIn("repeat_without_original", rules(report))

    def test_repeat_with_original_is_fine(self):
        report = build_report([line(cpt="97110"), line(cpt="97110", modifiers="76")])
        self.assertNotIn("repeat_without_original", rules(report))

    def test_claims_are_grouped(self):
        report = build_report([line(claim_id="A"), line(claim_id="B"), line(claim_id="A")])
        self.assertEqual(sorted(report.claims()), ["A", "B"])
        self.assertEqual(len(report.claims()["A"]), 2)


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.report = build_report([
            line(claim_id="A", cpt="71046", modifiers="26,TC"),
            line(claim_id="B", cpt="93000", modifiers="ZZ"),
            line(claim_id="C", cpt="99213"),
        ])

    def test_counts(self):
        counts = self.report.counts()
        self.assertEqual(counts[ERROR], 1)
        self.assertEqual(counts[WARNING], 1)

    def test_ready(self):
        self.assertFalse(self.report.ready())

    def test_clean_when_only_warnings(self):
        report = build_report([line(modifiers="ZZ")])
        self.assertTrue(report.ready())

    def test_clean_lines(self):
        self.assertEqual(len(self.report.clean_lines()), 1)

    def test_by_rule(self):
        rules_found = {rule: count for rule, _, count in self.report.by_rule()}
        self.assertEqual(rules_found["both_26_and_tc"], 1)

    def test_sorted_puts_errors_first(self):
        self.assertEqual(self.report.sorted_lines()[0].claim_id, "A")

    def test_bad_row_is_reported_not_fatal(self):
        report = build_report([{"claim_id": "X", "cpt": "", "modifiers": "25"}])
        self.assertEqual(len(report.lines), 0)
        self.assertEqual(len(report.problems), 1)

    def test_bad_charge_is_reported(self):
        report = build_report([{"claim_id": "X", "cpt": "99213", "charge": "lots"}])
        self.assertEqual(len(report.problems), 1)

    def test_units_default_to_one(self):
        report = build_report([{"cpt": "99213"}])
        self.assertEqual(report.lines[0].units, 1.0)


class ReadRowsTests(unittest.TestCase):
    def _write(self, text):
        handle, path = tempfile.mkstemp(suffix=".csv")
        os.close(handle)
        with open(path, "w", encoding="utf-8") as stream:
            stream.write(text)
        self.addCleanup(os.unlink, path)
        return path

    def test_reads_and_normalises(self):
        rows = read_rows(self._write("Claim_ID,CPT,Modifiers\nC1,99213,25\n"))
        self.assertEqual(rows[0]["modifiers"], "25")

    def test_blank_rows_skipped(self):
        self.assertEqual(len(read_rows(self._write("cpt\n99213\n,\n"))), 1)

    def test_missing_cpt_column(self):
        with self.assertRaises(ClaimError) as caught:
            read_rows(self._write("claim_id,modifiers\nC1,25\n"))
        self.assertIn("cpt", str(caught.exception))

    def test_empty_file(self):
        with self.assertRaises(ClaimError):
            read_rows(self._write(""))


if __name__ == "__main__":
    unittest.main()
