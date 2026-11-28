"""Unit and end-to-end integration tests for APMCM 2026 Problem D — V2.2 Final Integration (Portable / Self-Contained)."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "1")

import joblib
import numpy as np

V22_ROOT = Path(__file__).resolve().parents[1]
if str(V22_ROOT) not in sys.path:
    sys.path.insert(0, str(V22_ROOT))

from audit.baseline_check import exact_violation
from q1.experiments import official
from q1.surrogates import ZERO_GAP_PENALTY, gap_penalty
from q1_v2.opt_harness import assemble_violation
from q2.model import energy, load_pool as load_q2_pool, one_hot as q2_one_hot
from q2.precision import from_spins, int8_matrix, to_spins
from q3.model import load_pool as load_q3_pool
from v2_2 import EXP_V22_DIR, HANDOFF_FINAL_DIR, HANDOFF_V2_DIR


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class TestV22FinalIntegration(unittest.TestCase):
    def test_paths_self_contained_no_directory_coupling(self):
        # Strictly relative checks — independent of checkout directory name or sibling folders
        self.assertEqual(EXP_V22_DIR.resolve(), (V22_ROOT / "experiments" / "final_integration").resolve())
        self.assertEqual(HANDOFF_FINAL_DIR.resolve(), (V22_ROOT / "handoff" / "final").resolve())
        prov_dir = HANDOFF_FINAL_DIR / "provenance"
        for fn in (
            "V2_ELEMENT_PROPERTIES_CANDIDATE.csv",
            "element_provenance.json",
            "V2_ELEMENT_SOURCE_AND_CONVENTION.md",
            "V2_P08_ATOMIC_RADIUS_VERIFICATION.md",
        ):
            self.assertTrue((prov_dir / fn).exists(), f"Missing closed provenance file: {fn}")

    def test_official_formula_zero_gap_endpoints_and_assembly_parity(self):
        self.assertAlmostEqual(ZERO_GAP_PENALTY, (1.4 / 0.5) ** 2, places=12)
        self.assertAlmostEqual(ZERO_GAP_PENALTY, 7.84, places=12)

        # Threshold endpoints give exact 0.0 (both positive gap=1.4 and gap=3.1)
        for g_val in ("1.4", "3.1", "2.2"):
            v_zero = float(exact_violation({"e_form": "0.21", "gap": g_val, "vbm": "5.73", "cbm": "4.50"}))
            self.assertEqual(v_zero, 0.0)

        # Zero-gap metallic sample with remaining 3 properties satisfied gives 7.84
        self.assertAlmostEqual(
            float(exact_violation({"e_form": "0.21", "gap": "0.0", "vbm": "5.73", "cbm": "4.50"})),
            7.84,
            places=12,
        )
        # Deterministic assembly negative-gap check
        v_neg, _ = assemble_violation(
            {
                "positive": np.array([0.0]),
                "gap_positive": np.array([-0.5]),
                "e_form": np.array([0.21]),
                "vbm": np.array([5.73]),
                "cbm": np.array([4.50]),
            },
            mode="standard",
        )
        self.assertAlmostEqual(float(v_neg[0]), 7.84, places=12)

        # Multi-property worked example (0.1 violation on each of 4 bounds -> 4 * (0.1/0.5)^2 = 0.16)
        self.assertAlmostEqual(
            float(exact_violation({"e_form": "0.31", "gap": "1.3", "vbm": "5.63", "cbm": "4.60"})),
            0.16,
            places=12,
        )
        # Wide-gap worked example (gap=4.7 -> 4 * (1.6)^2 = 10.24)
        self.assertAlmostEqual(
            float(exact_violation({"e_form": "0.10", "gap": "4.7", "vbm": "8.17", "cbm": "3.47"})),
            10.24,
            places=12,
        )

        # Four-property assembly exact parity against 200 labeled rows from split 02
        rows02, _ = official("02", labeled=True)
        sub = rows02[:200]
        p_ind = np.array([1.0 if float(r["gap"]) > 0.0 else 0.0 for r in sub], dtype=np.float64)
        assembled, _ = assemble_violation(
            {
                "positive": p_ind,
                "gap_positive": np.array([float(r["gap"]) for r in sub]),
                "e_form": np.array([float(r["e_form"]) for r in sub]),
                "vbm": np.array([float(r["vbm"]) for r in sub]),
                "cbm": np.array([float(r["cbm"]) for r in sub]),
            },
            mode="standard",
        )
        expected = np.array([float(exact_violation(r)) for r in sub])
        np.testing.assert_allclose(assembled, expected, rtol=0, atol=1e-12)

    def test_official_predictions_byte_identical_and_frozen_replay(self):
        manifest = json.loads((HANDOFF_FINAL_DIR / "FINAL_MANIFEST.json").read_text(encoding="utf-8"))
        for fname, info in manifest["official_predictions"].items():
            p_final = HANDOFF_FINAL_DIR / info["path"]
            p_v2 = HANDOFF_V2_DIR / fname
            self.assertTrue(p_final.exists(), f"Missing {p_final}")
            self.assertEqual(sha256_file(p_final), sha256_file(p_v2), f"Mismatch with V2: {fname}")
            self.assertEqual(sha256_file(p_final), info["sha256"])

        elem_table = HANDOFF_FINAL_DIR / "provenance" / "V2_ELEMENT_PROPERTIES_CANDIDATE.csv"
        q1_art = joblib.load(HANDOFF_V2_DIR / "models" / "q1_v2_final.joblib")
        q23_art = joblib.load(HANDOFF_V2_DIR / "models" / "q23_v2_final.joblib")
        for pcode, fname, art in (
            ("04", "q1_holdout_predictions.csv", q1_art),
            ("07", "q2_pool_predictions.csv", q23_art),
            ("11", "q2_blind_predictions.csv", q23_art),
            ("08", "q3_pool_predictions.csv", q23_art),
            ("12", "q3_blind_predictions.csv", q23_art),
        ):
            raw_rows, _ = official(pcode, labeled=False)
            comp = np.array([[r["A"], r["B"], r["X"]] for r in raw_rows], dtype=object)
            pred_v, _, _ = art.predict_details(comp, element_table_path=elem_table)
            with (HANDOFF_FINAL_DIR / "predictions" / fname).open(encoding="utf-8", newline="") as f:
                csv_v = np.array([float(r["V_hat"]) for r in csv.DictReader(f)], dtype=np.float64)
            self.assertEqual(float(np.max(np.abs(pred_v - csv_v))), 0.0)

    def test_uncertainty_tables_contract_and_dual_ranking_consensus(self):
        unc_files = [
            ("q1_04_uncertainty_and_risk.csv", 3703, "CALIBRATED_02_OOF_NORM_SPLIT_CONFORMAL"),
            ("q2_07_uncertainty_and_risk.csv", 2704, "INHERITED_02_OOF_DIAGNOSTIC_ON_02_03_RETRAIN"),
            ("q2_11_uncertainty_and_risk.csv", 529, "INHERITED_02_OOF_DIAGNOSTIC_ON_02_03_RETRAIN"),
            ("q3_08_uncertainty_and_risk.csv", 8112, "INHERITED_02_OOF_DIAGNOSTIC_ON_02_03_RETRAIN"),
            ("q3_12_uncertainty_and_risk.csv", 1587, "INHERITED_02_OOF_DIAGNOSTIC_ON_02_03_RETRAIN"),
        ]
        for fname, n_rows, exp_scope in unc_files:
            with (HANDOFF_FINAL_DIR / "uncertainty" / fname).open(encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), n_rows, fname)
            top_vhat = [r for r in rows if int(r["official_v_hat_rank"]) == 1]
            top_ucb = [r for r in rows if int(r["aux_ucb_rank"]) == 1]
            top_q80 = [r for r in rows if int(r["aux_q80_5_rank"]) == 1]
            self.assertEqual(len(top_vhat), 1)
            self.assertEqual(int(top_vhat[0]["id"]), 13153)
            self.assertEqual(int(top_ucb[0]["id"]), 13153)
            self.assertEqual(int(top_q80[0]["id"]), 13153)
            self.assertEqual(top_vhat[0]["calibration_scope"], exp_scope)

    def test_truth_boundaries_nested_cv_conformal_and_spqc_ledger(self):
        with (HANDOFF_FINAL_DIR / "evaluation" / "pool_truth_boundary.csv").open(encoding="utf-8", newline="") as f:
            pool_bounds = {r["pool_code"]: r for r in csv.DictReader(f)}
        self.assertEqual(int(pool_bounds["07"]["overlap_with_02_or_03"]), 2175)
        self.assertEqual(int(pool_bounds["08"]["overlap_with_02_or_03"]), 6525)
        self.assertEqual(int(pool_bounds["04"]["overlap_with_02_or_03"]), 0)
        self.assertEqual(int(pool_bounds["11"]["overlap_with_02_or_03"]), 0)
        self.assertEqual(int(pool_bounds["12"]["overlap_with_02_or_03"]), 0)

        with (HANDOFF_FINAL_DIR / "quantum" / "spqc_hardware_ledger.csv").open(encoding="utf-8", newline="") as f:
            spqc = list(csv.DictReader(f))
        self.assertEqual(len(spqc), 4)

        with (HANDOFF_FINAL_DIR / "evaluation" / "nested_02_top1_cv_summary.csv").open(encoding="utf-8", newline="") as f:
            ncv = {(r["method"], r["subspace"]): r for r in csv.DictReader(f)}
        base_regret = float(ncv[("V_hat_baseline", "ALL_02")]["mean_top1_regret"])
        sl_regret = float(ncv[("Shortlist_nested_selected", "ALL_02")]["mean_top1_regret"])
        self.assertLess(sl_regret, base_regret)
        self.assertGreaterEqual(
            float(ncv[("Shortlist_nested_selected", "ALL_02")]["mean_top50_overlap"]),
            float(ncv[("V_hat_baseline", "ALL_02")]["mean_top50_overlap"]),
        )

        indep_conf = json.loads((HANDOFF_FINAL_DIR / "uncertainty" / "independent_conformal_audit.json").read_text(encoding="utf-8"))
        self.assertAlmostEqual(indep_conf["q1_02_mean_overall_cov"], 0.90, delta=0.02)

    def test_q2_q3_primary_and_blind12_independent_invariants(self):
        manifest = HANDOFF_V2_DIR / "manifest.json"
        for pcode, exp_e in (("07", -10510), ("11", -11238)):
            pdir = V22_ROOT / "experiments" / "q2" / f"pool_{pcode}"
            mat = np.loadtxt(pdir / "ising_hardware_int8.csv", delimiter=",", dtype=np.int64)
            self.assertTrue(int8_matrix(mat))
            spins = np.load(pdir / "spqc_hardware" / "raw_spins.npy").astype(np.int64)
            e_rep = np.load(pdir / "spqc_hardware" / "raw_reported_energies.npy")
            e_calc = -energy(mat, spins)
            self.assertEqual(float(np.max(np.abs(e_calc - e_rep))), 0.0)
            self.assertEqual(int(e_calc.min()), exp_e)

        pool08 = load_q3_pool("08", manifest_path=manifest)
        pool12 = load_q3_pool("12", manifest_path=manifest)
        coords08 = pool08.coordinates()
        coords12 = pool12.coordinates()
        p12_set = set(coords12)
        coords_out12 = [c for c in coords08 if c not in p12_set]
        spins12 = to_spins(q2_one_hot(coords12, pool12.legal.shape)).astype(np.int64)
        spins_out12 = to_spins(q2_one_hot(coords_out12, pool08.legal.shape)).astype(np.int64)
        ids12 = np.array([int(pool12.cells[c]["id"]) for c in coords12], dtype=int)

        mat12_ind = np.loadtxt(
            EXP_V22_DIR / "q3_prelocked_benchmark" / "matrices" / "blind12_independent_gap8.csv",
            delimiter=",",
            dtype=np.int64,
        )
        self.assertTrue(int8_matrix(mat12_ind))
        e12_leg = -energy(mat12_ind, spins12)
        e12_forb = -energy(mat12_ind, spins_out12)
        self.assertLess(int(e12_leg.max()), int(e12_forb.min()))
        self.assertEqual(int((e12_leg == e12_leg.min()).sum()), 1)
        self.assertEqual(int(ids12[int(np.argmin(e12_leg))]), 13153)

        with (HANDOFF_FINAL_DIR / "quantum" / "q3_rank_fidelity_benchmark.csv").open(encoding="utf-8", newline="") as f:
            rf = {r["encoding_name"]: r for r in csv.DictReader(f)}
        self.assertGreater(float(rf["prelocked_L3_phys"]["top25_overlap_Vhat"]), 0.80)
        self.assertGreater(float(rf["prelocked_L3_phys"]["spearman_top100_Vhat"]), 0.90)

        with (HANDOFF_FINAL_DIR / "quantum" / "q3_kaiwu_fair_budget_benchmark.csv").open(encoding="utf-8", newline="") as f:
            kb = {r["config"]: r for r in csv.DictReader(f)}
        self.assertGreater(int(kb["prelocked_L3_phys"]["legal_samples_returned"]), 500)
        self.assertGreater(int(kb["blind12_independent_gap8"]["legal_samples_returned"]), 500)
        self.assertGreaterEqual(int(kb["blind12_independent_gap8"]["oracle_13153_hits"]), 1)

    def test_p0_reconciliation_and_output_hashes_complete(self):
        with (HANDOFF_FINAL_DIR / "evaluation" / "p0_conflict_reconciliation.csv").open(encoding="utf-8", newline="") as f:
            p0_rows = list(csv.DictReader(f))
        self.assertEqual({r["id"] for r in p0_rows}, {"P0-01", "P0-02", "P0-03", "P0-04", "P0-05", "P0-06", "S9.5"})
        hashes = json.loads((HANDOFF_FINAL_DIR / "OUTPUT_HASHES.json").read_text(encoding="utf-8"))
        for rel_path, expected in hashes.items():
            p = HANDOFF_FINAL_DIR / rel_path
            self.assertTrue(p.exists(), f"Missing hashed file {rel_path}")
            self.assertEqual(sha256_file(p), expected, f"Hash mismatch for {rel_path}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
