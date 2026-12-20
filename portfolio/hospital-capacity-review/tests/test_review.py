import sqlite3
import unittest
from dataclasses import replace
from itertools import product

from review import allocate, history, matched, warehouse


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.db = warehouse()
        self.addCleanup(self.db.close)

    def test_snapshot_reconciles_to_public_release(self):
        months = history(self.db)
        self.assertEqual(len(months), 10)
        latest = months[-1]
        self.assertEqual(len(latest), 15)
        self.assertEqual(sum(b.waiting for b in latest.values()), 24123)
        self.assertEqual(sum(b.over_6w for b in latest.values()), 4809)
        self.assertEqual(sum(b.over_13w for b in latest.values()), 945)
        self.assertEqual(sum(b.tests for b in latest.values()), 17372)
        self.assertEqual(latest["S08000031"].median_tests, 4519)

    def test_zero_is_distinct_from_missing(self):
        self.db.execute("DELETE FROM observation WHERE n=0")
        with self.assertRaisesRegex(ValueError, "missing"):
            history(self.db)

    def test_reconciliation_detects_offsetting_age_band_errors(self):
        self.db.execute("""
            UPDATE observation
            SET n=n+CASE measure WHEN '0-7 days' THEN -1 ELSE 1 END
            WHERE board='S08000031' AND measure IN ('0-7 days','92-182 days')
        """)
        with self.assertRaisesRegex(ValueError, "mismatches"):
            history(self.db)

    def test_duplicate_and_invalid_counts_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO observation SELECT * FROM observation LIMIT 1")
        for bad in (None, "", -1, 0.5):
            with self.assertRaises(sqlite3.IntegrityError):
                self.db.execute("UPDATE observation SET n=?", (bad,))


class PolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db = warehouse()
        cls.months = history(db)
        db.close()
        cls.latest = cls.months[-1]

    def test_base_case_and_tight_capacity(self):
        self.assertEqual(sum(allocate(self.latest).values()), 400)
        self.assertEqual(matched(allocate(self.latest, policy="activity"), self.latest), 284)
        self.assertEqual(sum(allocate(self.latest, cap_pct=2).values()), 239)
        self.assertEqual(sum(allocate(self.latest, cap_pct=0).values()), 0)

    def test_constraints_and_budget_conservation(self):
        for month, pct, budget in product(self.months, [2, 5, 8], [0, 200, 400, 600]):
            plan = allocate(month, budget, pct)
            capacity = {k: min(b.over_13w, b.median_tests * pct // 100) for k, b in month.items()}
            self.assertEqual(sum(plan.values()), min(budget, sum(capacity.values())))
            for k in month:
                self.assertTrue(0 <= plan[k] <= capacity[k])

    def test_capped_integer_solution_against_exhaustive_search(self):
        sample = next(iter(self.latest.values()))
        boards = {str(i): replace(sample, median_tests=10*cap, over_13w=waits)
                  for i, (cap, waits) in enumerate([(3, 6), (2, 3), (3, 10)])}
        plan = allocate(boards, 6, 10)
        def loss(slots):
            return sum(x*x / b.over_13w for x, b in zip(slots, boards.values()))
        best = min(loss(s) for s in product(range(4), range(3), range(4)) if sum(s) == 6)
        self.assertAlmostEqual(loss(plan.values()), best)

    def test_replay_has_eight_observations_per_policy(self):
        for policy, total in [("activity", 2507), ("long", 3069)]:
            outcomes = [matched(allocate(plan, policy=policy), check)
                        for plan, check in zip(self.months, self.months[2:])]
            self.assertEqual(len(outcomes), 8)
            self.assertEqual(sum(outcomes), total)


if __name__ == "__main__":
    unittest.main()
