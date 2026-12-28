import unittest
import json
import tempfile
from contextlib import redirect_stdout
from io import StringIO

import offline_validation as validation


class OfflineValidationTests(unittest.TestCase):
    def test_cycle_variants_use_time_ordered_holdout_only(self):
        rows = []
        for ts in range(100):
            outcome = ts >= 80
            rows.append({"ts": ts, "outcome": outcome,
                         "conservative": outcome if ts >= 80 else False,
                         "sensitive": (ts % 2 == 0)})
        result = validation.validate_cycle_variants(rows, ["sensitive", "conservative"])
        self.assertEqual(result["status"], "evaluated")
        self.assertEqual(result["train_count"], 80)
        self.assertEqual(result["holdout_count"], 20)
        self.assertEqual(result["holdout_from"], 80)
        self.assertEqual(result["recommended_variant"], "conservative")
        self.assertEqual(result["variants"]["conservative"]["f1"], 1.0)
        self.assertTrue(result["read_only"])

    def test_curve_correction_only_candidate_with_large_enough_holdout_gain(self):
        rows = [{"ts": i, "baseline_error_c": 1.0,
                 "corrected_error_c": 0.5 if i >= 80 else 0.2} for i in range(100)]
        result = validation.validate_curve_comfort(rows)
        self.assertEqual(result["holdout_from"], 80)
        self.assertEqual(result["baseline_mae_c"], 1.0)
        self.assertEqual(result["corrected_mae_c"], 0.5)
        self.assertEqual(result["correction_status"], "candidate_improved_on_chronological_holdout")

    def test_insufficient_or_unscored_history_withholds_recommendation(self):
        short = [{"ts": i, "outcome": True, "v": True,
                  "baseline_error_c": 1, "corrected_error_c": 0} for i in range(39)]
        cycle = validation.validate_cycle_variants(short, ["v"])
        comfort = validation.validate_curve_comfort(short)
        self.assertIsNone(cycle["recommended_variant"])
        self.assertEqual(cycle["recommendation_status"], "withheld_insufficient_evidence")
        self.assertEqual(comfort["correction_status"], "withheld_insufficient_evidence")
        unscored = validation.validate_cycle_variants(
            [{"ts": i, "outcome": None, "v": True} for i in range(50)], ["v"])
        self.assertEqual(unscored["status"], "insufficient_scored_holdout")
        self.assertIsNone(unscored["recommended_variant"])

    def test_duplicate_timestamps_stay_on_one_side_and_inputs_are_unchanged(self):
        rows = [{"ts": i // 2, "outcome": False, "a": False, "b": True}
                for i in range(100)]
        original = [dict(row) for row in rows]
        result = validation.validate_cycle_variants(rows, ["a", "b"])
        self.assertLess(result["holdout_from"], result["holdout_to"] + 1)
        self.assertEqual(rows, original)

    def test_json_cli_runs_supplied_historical_rows(self):
        rows = [{"ts": i, "outcome": i >= 80, "weak": i % 2 == 0,
                 "strong": i >= 80} for i in range(100)]
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8") as source:
            json.dump({"rows": rows}, source)
            source.flush()
            output = StringIO()
            with redirect_stdout(output):
                validation.main(["--kind", "cycle", "--input", source.name,
                                 "--variants", "weak,strong"])
        result = json.loads(output.getvalue())
        self.assertEqual(result["recommended_variant"], "strong")
        self.assertTrue(result["read_only"])


if __name__ == "__main__":
    unittest.main()
