import csv
import unittest
from pathlib import Path

from backend.services.rating_rule import estimate_rating
from scripts.import_ratings import TIER_OF_LEVEL, validate_row

DATASET = Path(__file__).resolve().parents[1] / "data" / "raw" / "dataset.csv"


class RatingRuleTests(unittest.TestCase):
    def test_tiers(self):
        self.assertEqual(estimate_rating(5, 5, 5).risk_level, "Low")
        self.assertEqual(estimate_rating(10, 8, 7).risk_level, "Medium")
        self.assertEqual(estimate_rating(15, 12, 10).risk_level, "High")

    def test_boundary_flag(self):
        self.assertTrue(estimate_rating(10, 5, 5).near_boundary)
        self.assertFalse(estimate_rating(8, 5, 5).near_boundary)

    @unittest.skipUnless(DATASET.is_file(), "local dataset not present")
    def test_rule_matches_snapshot(self):
        checked = mismatches = 0
        with DATASET.open(encoding="utf-8", newline="") as handle:
            for raw in csv.DictReader(handle):
                row, errors, _ = validate_row(raw)
                self.assertEqual(errors, [])
                parts = [row["environment_risk_score"], row["social_risk_score"], row["governance_risk_score"]]
                if None in parts or row["total_esg_risk_score"] is None:
                    continue
                checked += 1
                estimate = estimate_rating(*parts)
                if estimate.risk_level != TIER_OF_LEVEL[row["esg_risk_level"]] and not estimate.near_boundary:
                    mismatches += 1
        self.assertEqual(checked, 430)
        self.assertEqual(mismatches, 0)


class ValidationTests(unittest.TestCase):
    base = {"Symbol": "AAA", "Name": "A Corp", "Environment Risk Score": "5", "Social Risk Score": "5",
            "Governance Risk Score": "5", "Total ESG Risk score": "15", "ESG Risk Level": "Low",
            "Controversy Score": "N/A", "Full Time Employees": "1,200"}

    def test_valid_row_keeps_missing_as_none(self):
        row, errors, warnings = validate_row(self.base)
        self.assertEqual((errors, warnings), ([], []))
        self.assertIsNone(row["controversy_score"])
        self.assertEqual(row["full_time_employees"], 1200)

    def test_out_of_range_is_rejected(self):
        row, errors, _ = validate_row({**self.base, "Environment Risk Score": "140"})
        self.assertIsNone(row)
        self.assertTrue(errors)

    def test_inconsistent_total_warns(self):
        _, _, warnings = validate_row({**self.base, "Total ESG Risk score": "40"})
        self.assertTrue(warnings)


if __name__ == "__main__":
    unittest.main()
