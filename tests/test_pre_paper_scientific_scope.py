"""Check the paper evidence without fitting models or running solvers."""

import csv
import json
import unittest
from decimal import Decimal
from math import ceil
from pathlib import Path

import numpy as np

from audit.baseline_check import exact_violation
from q1.violation import penalty_terms
from q1_v2.opt_harness import assemble_violation


ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "handoff/final"
Q3 = ROOT / "experiments/q3"
GAP16 = Q3 / "hardware_followup/a1_b6_g-3_u-1_b0_x2"


def read_json(path):
    return json.loads(path.read_bytes())


class PrePaperScientificScopeTests(unittest.TestCase):
    def test_exact_signed_gap_and_surrogate_support_are_distinct(self):
        for gap, expected in ((-0.5, "14.44"), (0, "7.84"), (1.4, "0"), (3.1, "0"), (4.7, "10.24")):
            with self.subTest(gap=gap):
                row = {"e_form": "0.21", "gap": str(gap), "vbm": "5.73", "cbm": "4.50"}
                self.assertEqual(exact_violation(row), Decimal(expected))
                self.assertAlmostEqual(sum(penalty_terms(0.21, gap, 5.73, 4.50)), float(expected))

        parts = {"e_form": [0.21, 0.21], "vbm": [5.73, 5.73], "cbm": [4.50, 4.50],
                 "positive": [0.0, 1.0], "gap_positive": [1.4, -0.5]}
        predicted, _ = assemble_violation(parts)
        np.testing.assert_allclose(predicted, [7.84, 7.84], atol=1e-14, rtol=0)
        formula = (FINAL / "paper/MATHEMATICAL_FORMULAS.md").read_text(encoding="utf-8")
        self.assertNotIn(r"g \le 0", formula)
        self.assertIn("14.44", formula)

    def test_oof_evidence_is_empirical_and_independent_calibration_is_separate(self):
        summary = read_json(FINAL / "uncertainty/conformal_02_validation.json")
        mirror = read_json(FINAL / "evaluation/formal_model_selection_evidence.json")
        note = summary["statistical_note"]
        self.assertIn("empirical OOF", note)
        self.assertNotIn("is a finite-sample marginal guarantee", note)
        self.assertEqual(mirror["conformal_02_summary"]["statistical_note"], note)
        self.assertAlmostEqual(summary["marginal_3split_mean"]["normalized_cov"], 0.8999086889)
        self.assertAlmostEqual(summary["subgroup_3split_mean"]["V_true_lt_5"]["normalized_cov"], 0.8123123123)

        independent = read_json(FINAL / "uncertainty/independent_conformal_audit.json")
        self.assertIn("method='higher'", independent["statistical_note"])
        self.assertIn("one rank above", independent["statistical_note"])
        self.assertAlmostEqual(independent["q1_02_mean_overall_cov"], 0.9013, places=4)
        self.assertAlmostEqual(independent["q23_02plus03_independent_split_conformal"]["overall"]["cov"], 0.8975, places=4)
        q1 = independent["q1_02_independent_split_conformal_3seeds"]
        q23 = independent["q23_02plus03_independent_split_conformal"]
        for n in {record["n_cal"] for record in [*q1, q23]}:
            nominal_rank = ceil((n + 1) * 0.90)
            rank = np.quantile(np.arange(1, n + 1), nominal_rank / n, method="higher")
            self.assertEqual(rank, nominal_rank + 1)

    def test_historical_pool12_sdk_residual_is_not_gap16(self):
        mapping = read_json(Q3 / "pool_12/ising_mapping.json")
        with (Q3 / "pool_12/ising_equivalence.csv").open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 1587)
        self.assertEqual(max(abs(float(row["kaiwu"]) - float(row["ising"])) for row in rows),
                         mapping["maximum_sdk_residual"])
        self.assertEqual(max(abs(float(row["qubo"]) - float(row["recovered"])) for row in rows),
                         mapping["maximum_qubo_residual"])
        gap16_summary = read_json(GAP16 / "apmcm_q3_gap16_b6/pool_08/spqc_hardware/spqc_summary.json")
        self.assertEqual(gap16_summary["max_reported_energy_diff"], 0.0)
        self.assertEqual(gap16_summary["matrix_sha256"], read_json(GAP16 / "certificate.json")["matrix_sha256"])

        with (FINAL / "evaluation/p0_conflict_reconciliation.csv").open(encoding="utf-8", newline="") as stream:
            row = next(row for row in csv.DictReader(stream) if row["id"] == "P0-04")
        self.assertIn("historical Q3 Pool 12 maximum_sdk_residual", row["verified_ground_truth_and_root_cause"])
        self.assertIn(str(mapping["maximum_sdk_residual"]), row["verified_ground_truth_and_root_cause"])


if __name__ == "__main__":
    unittest.main()
