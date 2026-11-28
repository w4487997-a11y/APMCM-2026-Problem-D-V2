"""Unit and end-to-end integration tests for APMCM 2026 Problem D — V2.2 Final Integration."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
import unittest
from pathlib import Path

import numpy as np

V22_ROOT = Path(__file__).resolve().parents[1]
if str(V22_ROOT) not in sys.path:
    sys.path.insert(0, str(V22_ROOT))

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
    def test_paths_isolated_in_v22_worktree(self):
        self.assertEqual(EXP_V22_DIR.resolve(), (V22_ROOT / "experiments" / "final_integration").resolve())
        self.assertEqual(HANDOFF_FINAL_DIR.resolve(), (V22_ROOT / "handoff" / "final").resolve())
        self.assertIn("apmcmdq1-v2.2", str(V22_ROOT.resolve()))

    def test_official_predictions_byte_identical_to_v2(self):
        manifest = json.loads((HANDOFF_FINAL_DIR / "FINAL_MANIFEST.json").read_text(encoding="utf-8"))
        for fname, info in manifest["official_predictions"].items():
            p_final = HANDOFF_FINAL_DIR / info["path"]
            p_v2 = HANDOFF_V2_DIR / fname
            self.assertTrue(p_final.exists(), f"Missing {p_final}")
            self.assertEqual(sha256_file(p_final), sha256_file(p_v2), f"Mismatch with V2: {fname}")
            self.assertEqual(sha256_file(p_final), info["sha256"])

    def test_uncertainty_tables_contract_and_dual_ranking_consensus(self):
        unc_files = [
            ("q1_04_uncertainty_and_risk.csv", 3703, "CALIBRATED_02_OOF_NORM_SPLIT_CONFORMAL"),
            ("q2_07_uncertainty_and_risk.csv", 2704, "INHERITED_02_OOF_DIAGNOSTIC_ON_02_03_RETRAIN"),
            ("q2_11_uncertainty_and_risk.csv", 529, "INHERITED_02_OOF_DIAGNOSTIC_ON_02_03_RETRAIN"),
            ("q3_08_uncertainty_and_risk.csv", 8112, "INHERITED_02_OOF_DIAGNOSTIC_ON_02_03_RETRAIN"),
            ("q3_12_uncertainty_and_risk.csv", 1587, "INHERITED_02_OOF_DIAGNOSTIC_ON_02_03_RETRAIN"),
        ]
        for fname, n_rows, exp_scope in unc_files:
            rows = list(csv.DictReader((HANDOFF_FINAL_DIR / "uncertainty" / fname).open(encoding="utf-8")))
            self.assertEqual(len(rows), n_rows, fname)
            top_vhat = [r for r in rows if int(r["official_v_hat_rank"]) == 1]
            top_ucb = [r for r in rows if int(r["aux_ucb_rank"]) == 1]
            top_q80 = [r for r in rows if int(r["aux_q80_5_rank"]) == 1]
            self.assertEqual(len(top_vhat), 1)
            self.assertEqual(int(top_vhat[0]["id"]), 13153)
            self.assertEqual(int(top_ucb[0]["id"]), 13153)
            self.assertEqual(int(top_q80[0]["id"]), 13153)
            self.assertEqual(top_vhat[0]["calibration_scope"], exp_scope)
            for r in rows[:200]:
                lo = float(r["conformal_90_lower"])
                hi = float(r["conformal_90_upper"])
                vh = float(r["V_hat"])
                self.assertGreaterEqual(lo, 0.0)
                self.assertLessEqual(lo, vh + 1e-12)
                self.assertGreaterEqual(hi, vh - 1e-12)

    def test_conformal_subgroups_and_hist_03_non_independence(self):
        ev = json.loads((EXP_V22_DIR / "formal_model_selection_evidence.json").read_text(encoding="utf-8"))
        self.assertEqual(ev["decision"]["primary_model"], "PlanC_C5__bag5")
        self.assertIn("NON_INDEPENDENT_HISTORICAL_03", ev["historical_03_frozen_evaluation"]["disclosure"])
        conf = ev["conformal_02_summary"]
        self.assertAlmostEqual(conf["marginal_3split_mean"]["normalized_cov"], 0.90, delta=0.01)
        # Ensure conditional coverage inside low-V is strictly lower & honestly recorded
        self.assertLess(conf["subgroup_3split_mean"]["V_true_lt_5"]["normalized_cov"], 0.90)
        # Ensure historical 03 Top-1 improvement preserves dual ranking separation
        h03 = ev["historical_03_frozen_evaluation"]
        self.assertGreater(h03["PlanC_C5__bag5_official_V_hat"]["subspaces"]["ALL_02"]["top_1_true_V"], 40.0)
        self.assertLess(h03["PlanC_C5__bag5_aux_UCB_Vstd5_a1.00"]["subspaces"]["ALL_02"]["top_1_true_V"], 1.0)
        self.assertLess(h03["PlanC_C5__bag5_aux_5seed_q80"]["subspaces"]["ALL_02"]["top_1_true_V"], 1.0)

    def test_q2_q3_primary_and_supplementary_quantum_invariants(self):
        manifest = HANDOFF_V2_DIR / "manifest.json"
        # Q2 SPQC parity
        for pcode, exp_e in (("07", -10510), ("11", -11238)):
            pdir = V22_ROOT / "experiments" / "q2" / f"pool_{pcode}"
            mat = np.loadtxt(pdir / "ising_hardware_int8.csv", delimiter=",", dtype=np.int64)
            self.assertTrue(int8_matrix(mat))
            spins = np.load(pdir / "spqc_hardware" / "raw_spins.npy").astype(np.int64)
            e_rep = np.load(pdir / "spqc_hardware" / "raw_reported_energies.npy")
            e_calc = -energy(mat, spins)
            self.assertEqual(float(np.max(np.abs(e_calc - e_rep))), 0.0)
            self.assertEqual(int(e_calc.min()), exp_e)

        # Q3 primary apmcm_q3_gap16_b6 + supplementary catalog enumeration parity
        pool08 = load_q3_pool("08", manifest_path=manifest)
        pool12 = load_q3_pool("12", manifest_path=manifest)
        coords08 = pool08.coordinates()
        coords12 = pool12.coordinates()
        spins08 = to_spins(q2_one_hot(coords08, pool08.legal.shape)).astype(np.int64)
        spins12 = to_spins(q2_one_hot(coords12, pool12.legal.shape)).astype(np.int64)
        ids08 = np.array([int(pool08.cells[c]["id"]) for c in coords08], dtype=int)
        ids12 = np.array([int(pool12.cells[c]["id"]) for c in coords12], dtype=int)

        f_dir = V22_ROOT / "experiments" / "q3" / "hardware_followup" / "a1_b6_g-3_u-1_b0_x2" / "apmcm_q3_gap16_b6"
        f_mat = np.loadtxt(f_dir / "pool_08" / "ising_hardware_int8.csv", delimiter=",", dtype=np.int64)
        self.assertTrue(int8_matrix(f_mat))
        spqc_spins = np.load(f_dir / "pool_08" / "spqc_hardware" / "raw_spins.npy").astype(np.int64)
        spqc_rep = np.load(f_dir / "pool_08" / "spqc_hardware" / "raw_reported_energies.npy")
        self.assertEqual(float(np.max(np.abs(-energy(f_mat, spqc_spins) - spqc_rep))), 0.0)

        for cname, exp_e in (
            ("v21_sparse_top50_L3_a4_b32_g-13_u-1_b6_x1.csv", -25764),
            ("v21_oracle_free_vcap0.02_L2_a1_b9_g-5_u-1_b-1_x10.csv", -18680),
        ):
            m = np.loadtxt(V22_ROOT / "experiments" / "v2_1" / "03_quantum_stability" / "candidates" / cname, delimiter=",", dtype=np.int64)
            self.assertTrue(int8_matrix(m))
            e08 = -energy(m, spins08)
            e12 = -energy(m, spins12)
            self.assertEqual(int(e08.min()), exp_e)
            self.assertEqual(int(e12.min()), exp_e)
            self.assertEqual(int((e08 == exp_e).sum()), 1)
            self.assertEqual(int((e12 == exp_e).sum()), 1)
            self.assertEqual(int(ids08[np.argmin(e08)]), 13153)
            self.assertEqual(int(ids12[np.argmin(e12)]), 13153)

    def test_p0_reconciliation_and_output_hashes_complete(self):
        p0_rows = list(csv.DictReader((HANDOFF_FINAL_DIR / "evaluation" / "p0_conflict_reconciliation.csv").open(encoding="utf-8")))
        self.assertEqual({r["id"] for r in p0_rows}, {"P0-01", "P0-02", "P0-03", "P0-04", "P0-05", "P0-06", "S9.5"})
        hashes = json.loads((HANDOFF_FINAL_DIR / "OUTPUT_HASHES.json").read_text(encoding="utf-8"))
        for rel_path, expected in hashes.items():
            p = HANDOFF_FINAL_DIR / rel_path
            self.assertTrue(p.exists(), f"Missing hashed file {rel_path}")
            self.assertEqual(sha256_file(p), expected, f"Hash mismatch for {rel_path}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
