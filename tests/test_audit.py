import unittest
from hashlib import sha256
from xml.etree import ElementTree

import pandas as pd

import audit


class MarginTests(unittest.TestCase):
    def test_precision_boundary(self):
        df = pd.DataFrame(dict(sales=[100., 100.], margin=[.1, .1], profit=[10.05, 10.051],
                               units=[1, 1], price=[100., 90.]))
        result = audit.annotate(df)
        self.assertEqual(result.margin_flag.tolist(), [False, True])
        self.assertEqual(result.price_flag.tolist(), [False, True])

    def test_invalid_denominator(self):
        df = pd.DataFrame(dict(sales=[0.], units=[1], price=[1.]))
        with self.assertRaises(ValueError):
            audit.annotate(df)


class WorkbookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d, cls.pivots = audit.load()
        cls.d = audit.annotate(d)
        cls.tables = audit.reports(cls.d)

    def test_pivots_match_and_detect_a_changed_card(self):
        self.assertEqual(len(audit.check_pivots(self.d, self.pivots)), 64)
        bad = self.pivots.copy()
        bad["KPI"] = list(bad["KPI"])
        bad["KPI"][0] = (0,) + bad["KPI"][0][1:]
        with self.assertRaisesRegex(ValueError, "KPI"):
            audit.check_pivots(self.d, bad)

    def test_conflicting_statuses(self):
        by_scope = self.tables["scope"].set_index("scope")
        self.assertEqual(by_scope.at["Mixed status IDs", "order_ids"], 17507)
        self.assertEqual(by_scope.at["COMPLETE rows", "order_ids"], 22102)
        self.assertEqual(by_scope.at["All rows of ID are COMPLETE", "order_ids"], 10242)
        self.assertEqual(self.tables["status"].rows.sum(), len(self.d))

    def test_reconciliation(self):
        total = self.tables["scope"].iloc[0]
        self.assertAlmostEqual(total.implied_less_recorded, 360387.14, places=2)
        self.assertAlmostEqual(total.weighted_margin_pct - total.profit_sales_pct,
                               total.implied_less_recorded * 100 / total.sales)
        self.assertEqual(self.d.margin_flag.sum(), 7416)
        self.assertEqual(self.d.price_flag.sum(), 20815)
        self.assertFalse((self.d.margin_flag & ~self.d.price_flag).any())
        self.assertEqual(self.d.loc[self.d.margin_flag, "category"].nunique(), 3)

    def test_scope_ranking_and_basis(self):
        scoped = self.tables["scope_categories"]
        leaders = scoped[scoped.absolute_rank == 1]
        self.assertEqual(leaders.category.tolist(), ["Cardio Equipment"] * 4)
        for label, group in scoped.groupby("scope"):
            control = self.tables["scope"].set_index("scope").loc[label]
            self.assertEqual(group.rows.sum(), control.rows)
            self.assertAlmostEqual(group.signed_difference.sum(), control.implied_less_recorded, places=5)
        bases = self.tables["basis_comparison"]
        self.assertEqual(bases.exceptions.tolist(), [7416, 103320, 15553])
        self.assertTrue((bases.exceptions == 7416 - bases.flags_cleared + bases.flags_added).all())

    def test_private_sample_coverage(self):
        from controls import review_sample
        sample = review_sample(self.d)
        self.assertEqual(len(set(sample.data_row)), 30)
        self.assertEqual(sample.bucket.value_counts().to_dict(),
                         {"both": 12, "price_only": 9, "neither": 9})
        self.assertTrue((sample.groupby("category").size() == 10).all())
        self.assertTrue((sample.index + 2 == sample.data_row).all())

    def test_committed_outputs(self):
        for name, table in self.tables.items():
            saved = pd.read_csv(audit.REPORTS / f"{name}.csv")
            pd.testing.assert_frame_equal(table.reset_index(drop=True), saved, atol=.000051, rtol=0)
        ElementTree.parse(audit.REPORTS / "margin.svg")
        self.assertEqual(sha256(audit.SOURCE.read_bytes()).hexdigest(), audit.SOURCE_SHA)


if __name__ == "__main__":
    unittest.main()
