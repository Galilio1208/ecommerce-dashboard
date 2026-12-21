"""Exercise the release gate using disposable fictional ledger rows."""
import csv
import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from audit import SOURCE_SHA, annotate
from controls import basis_tests
from ledger_gate import FIELDS, inspect, request


class LedgerGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "ledger.csv"
        self.data = annotate(pd.DataFrame(dict(
            sales=[100., 200.], item_total=[95., 180.], margin=[.1, .15],
            profit=[10., 29.], units=[1, 2], price=[100., 95.])))
        self.rows = [dict(workbook_sha256=SOURCE_SHA, data_row=2+i, source_line_id=f"TEST{i}",
                          ledger_sales=str(sales), ledger_profit=str(profit),
                          profit_definition_ref="test-definition", status_policy_ref="test-policy",
                          exception_ref="test-case" if i else "")
                     for i, (sales, profit) in enumerate([(100, 10), (200, 29)])]

    def check(self):
        with self.path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(self.rows)
        return inspect(self.data, self.path)

    def test_perfect_match_and_tolerance(self):
        self.assertEqual(self.check()[0], {})
        self.rows[0]["ledger_sales"] = "100.01"
        self.assertEqual(self.check()[0], {})
        self.rows[1]["ledger_sales"] = "200.01"
        self.assertIn("sales_net_outside_cent", self.check()[0])

    def test_offsetting_errors_block(self):
        self.rows[0]["ledger_profit"] = "11"
        self.rows[1]["ledger_profit"] = "28"
        issues, differences = self.check()
        self.assertEqual(issues["profit_outside_cent"], 2)
        self.assertEqual(differences["profit_net"], 0)
        self.assertEqual(differences["profit_absolute"], Decimal("2"))

    def test_blank_request_never_passes(self):
        request(self.data, self.path)
        issues, _ = inspect(self.data, self.path)
        self.assertEqual(issues["missing_source_key"], 2)
        self.assertEqual(issues["missing_exception_evidence"], 1)
        self.assertEqual(issues["missing_definition_or_scope"], 2)
        with self.assertRaises(FileExistsError):
            request(self.data, self.path)

    def test_duplicate_mapping_or_stale_version(self):
        for key in ("source_line_id", "data_row", "workbook_sha256", "ledger_sales"):
            orig = self.rows[1][key]
            self.rows[1][key] = {"workbook_sha256": "outdated", "ledger_sales": "NaN"}.get(
                key, self.rows[0][key])
            with self.assertRaises(ValueError):
                self.check()
            self.rows[1][key] = orig

    def test_mixed_versions_and_missing_rows(self):
        self.rows[1]["status_policy_ref"] = "different"
        self.assertIn("mixed_policy_versions", self.check()[0])
        self.rows.pop()
        self.assertEqual(self.check()[0]["unsubmitted_rows"], 1)

    def test_basis_comparison_rejects_zero(self):
        self.data.loc[0, "item_total"] = 0
        with self.assertRaisesRegex(ValueError, "Invalid denominator"):
            basis_tests(self.data)
