import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/office-sheet-audit/scripts/profile_csv.py"
spec = importlib.util.spec_from_file_location("profile_csv", SCRIPT)
qa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qa)


class CsvTests(unittest.TestCase):
    def file(self, text, encoding="utf-8"):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        file = Path(directory.name) / "input.csv"
        file.write_text(text, encoding=encoding, newline="")
        return file

    def test_leading_zero_identifiers_remain_distinct_and_source_unchanged(self):
        file = self.file("id,amount\n001,0\n1,-2.5\n")
        before = file.read_bytes()
        report = qa.profile_csv(file, keys=["id"], numeric=["amount"])
        self.assertEqual(report["issues"], {})
        self.assertEqual(report["columns"][1]["blank_or_missing"], 0)
        self.assertEqual(file.read_bytes(), before)

    def test_duplicate_key_and_conflict_are_flagged_without_dropping_rows(self):
        report = qa.profile_csv(self.file("id,amount\n001,1\n001,2\n"), keys=["id"])
        self.assertEqual(report["rows_scanned"], 2)
        self.assertEqual(report["issues"]["duplicate_key"]["count"], 1)
        self.assertNotIn("duplicate_row", report["issues"])

    def test_composite_keys(self):
        report = qa.profile_csv(self.file("a,b\n1,2\n1,3\n1,2\n"), keys=["a", "b"])
        self.assertEqual(report["issues"]["duplicate_key"]["count"], 1)

    def test_whitespace_and_missing_fields_are_blanks_not_zero(self):
        report = qa.profile_csv(self.file("id,amount\n1,0\n2, \n3\n"), numeric=["amount"])
        self.assertEqual(report["columns"][1]["blank_or_missing"], 2)
        self.assertEqual(report["issues"]["row_width"]["count"], 1)

    def test_multiline_record_tracks_physical_lines(self):
        report = qa.profile_csv(self.file('id,note\n1,"a\nb"\n1,x\n'), keys=["id"])
        sample = report["issues"]["duplicate_key"]["samples"][0]
        self.assertEqual((sample["record"], sample["line_start"], sample["line_end"]), (3, 4, 4))

    def test_duplicate_and_empty_headers_reported(self):
        report = qa.profile_csv(self.file("id,id,\n1,2,3\n"))
        self.assertEqual(report["duplicate_headers"], ["id"])
        self.assertEqual(report["empty_header_columns"], [3])

    def test_ambiguous_column_selection_rejected(self):
        with self.assertRaises(qa.ProfileError):
            qa.profile_csv(self.file("id,id\n1,2\n"), keys=["id"])

    def test_numeric_format_does_not_silently_convert_currency_or_percent(self):
        report = qa.profile_csv(self.file('n\n10%\nNaN\nInfinity\n"1,200"\n-5.1\n'), numeric=["n"])
        self.assertEqual(report["issues"]["invalid_number"]["count"], 4)

    def test_formula_detection_keeps_negative_numbers(self):
        self.assertFalse(qa.formula_like("-12.5"))
        self.assertFalse(qa.formula_like("+1e2"))
        for value in (" =1+1", "@SUM(A1:A2)", "+cmd", "-cmd"):
            self.assertTrue(qa.formula_like(value))

    def test_row_limit_sets_partial(self):
        report = qa.profile_csv(self.file("id\n1\n2\n"), max_rows=1)
        self.assertTrue(report["partial"])
        self.assertEqual(report["rows_scanned"], 1)

    def test_encoding_must_be_explicit_when_not_utf8(self):
        file = self.file("编号,金额\n001,10\n", encoding="gb18030")
        with self.assertRaises(qa.ProfileError):
            qa.profile_csv(file)
        self.assertEqual(qa.profile_csv(file, encoding="gb18030")["header"], ["编号", "金额"])

    def test_input_cannot_be_overwritten_by_report_even_with_force(self):
        file = self.file("id\n001\n")
        before = file.read_bytes()
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            qa.main([str(file), "--out", str(file), "--force"])
        self.assertEqual(file.read_bytes(), before)

    def test_output_excludes_values_from_issue_samples(self):
        report = qa.profile_csv(self.file("id,amount\nprivate-name,secret-value\n"), numeric=["amount"])
        self.assertNotIn("private-name", json.dumps(report))
        self.assertNotIn("secret-value", json.dumps(report))

    def test_malformed_csv_and_empty_file_fail_clearly(self):
        for text in ("", 'id,note\n1,"not closed'):
            with self.subTest(text=text), self.assertRaises(qa.ProfileError):
                qa.profile_csv(self.file(text))

    def test_sample_limit_bounds_report_but_counts_all_issues(self):
        report = qa.profile_csv(self.file("id\n1\n1\n1\n1\n"), keys=["id"], sample_limit=1)
        self.assertEqual(report["issues"]["duplicate_key"]["count"], 3)
        self.assertEqual(len(report["issues"]["duplicate_key"]["samples"]), 1)


if __name__ == "__main__":
    unittest.main()
