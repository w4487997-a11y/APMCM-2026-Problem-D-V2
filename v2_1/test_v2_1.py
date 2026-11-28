"""Unit & verification tests for APMCM 2026 Problem D V2.1 (isolation, Q3 exactness, feature leakage, reproducibility)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import numpy as np

V21_ROOT = Path(__file__).resolve().parents[1]
if str(V21_ROOT) not in sys.path:
    sys.path.insert(0, str(V21_ROOT))

from q2.model import energy, one_hot
from q2.precision import from_spins, int8_matrix, to_spins
from q3.model import load_pool
from v2_1 import V21_EXP_DIR, V21_ROOT as PKG_ROOT, V21_TRACK1_DIR, V21_TRACK2_DIR, V21_TRACK3_DIR
from v2_1.track1_track2_cache import build_design_matrix
from v2_1.track3_quantum_audit import Penalty, build_ising_from_cost


class TestV21IsolationAndQ3(unittest.TestCase):
    def test_isolation_paths_inside_v21_worktree(self):
        self.assertEqual(PKG_ROOT.resolve(), V21_ROOT.resolve())
        for d in (V21_EXP_DIR, V21_TRACK1_DIR, V21_TRACK2_DIR, V21_TRACK3_DIR):
            self.assertIn("apmcmdq1-v2.1", str(d.resolve()))
            self.assertNotIn("apmcmdq1-v2\\", str(d.resolve()))

    def test_all_exported_q3_candidates_valid_int8_and_certificate(self):
        cand_dir = V21_TRACK3_DIR / "candidates"
        cands = json.loads((cand_dir / "candidates_manifest.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(cands), 15)
        manifest = V21_ROOT / "handoff" / "v2" / "manifest.json"
        pool08 = load_pool("08", manifest_path=manifest)
        pool12 = load_pool("12", manifest_path=manifest)
        coords08 = pool08.coordinates()
        spins08 = to_spins(one_hot(coords08, pool08.legal.shape)).astype(np.int64)
        ids08 = np.array([int(pool08.cells[c]["id"]) for c in coords08], dtype=int)
        opt08_id = int(ids08[pool08.raw[pool08.legal].argmin()])

        coords12 = pool12.coordinates()
        spins12 = to_spins(one_hot(coords12, pool12.legal.shape)).astype(np.int64)
        ids12 = np.array([int(pool12.cells[c]["id"]) for c in coords12], dtype=int)
        opt12_id = int(ids12[pool12.raw[pool12.legal].argmin()])

        for c in cands:
            mat = np.loadtxt(c["csv_path"], delimiter=",", dtype=np.int64)
            self.assertTrue(int8_matrix(mat), msg=f"Invalid int8 matrix: {c['name']}")
            self.assertLess(int(c["optimum_ising_energy"]), 0, msg=f"Unexpected positive opt energy (overflow?): {c['name']}")
            self.assertGreater(int(c["global_illegal_gap_lb"]), 0, msg=f"Non-positive gap_lb: {c['name']}")
            e08 = -energy(mat, spins08)
            self.assertEqual(int(e08.min()), int(c["optimum_ising_energy"]))
            # Antipodal invariance check
            np.testing.assert_array_equal(-energy(mat, -spins08[:25]), e08[:25])
            np.testing.assert_array_equal(from_spins(-spins08[:25]), from_spins(spins08[:25]))
            if int(c["opt_ties"]) == 1:
                self.assertEqual(int(ids08[e08.argmin()]), opt08_id)
                e12 = -energy(mat, spins12)
                self.assertEqual(int((e12 == e12.min()).sum()), 1)
                self.assertEqual(int(ids12[e12.argmin()]), opt12_id)

    def test_l3_exact_ising_conversion_and_illegal_probes(self):
        manifest = V21_ROOT / "handoff" / "v2" / "manifest.json"
        pool08 = load_pool("08", manifest_path=manifest)
        coords08 = pool08.coordinates()
        raw08 = pool08.raw[pool08.legal]
        ids08 = np.array([int(pool08.cells[c]["id"]) for c in coords08], dtype=int)
        raw_order = np.lexsort((ids08, raw08))
        cost = np.full(pool08.legal.shape, 3, dtype=np.int64)
        top_ids = raw_order[:50]
        cuts = np.quantile(raw08[top_ids[1:]], np.linspace(0, 1, 3))
        for r_idx in top_ids:
            cost[coords08[r_idx]] = 0 if r_idx == raw_order[0] else min(int(np.searchsorted(cuts[1:-1], raw08[r_idx], side="right")) + 1, 3)
        pen = Penalty(4, 32, -13, -1, 6, 1)
        q, offset, _, bias, mat_f = build_ising_from_cost(cost, pen)
        self.assertTrue(int8_matrix(mat_f))
        mat = mat_f.astype(np.int64)

        spins08 = to_spins(one_hot(coords08, pool08.legal.shape)).astype(np.int64)
        bits08 = from_spins(spins08)
        e_qubo = np.array([float(b @ q @ b + offset) for b in bits08])
        e_ising = -energy(mat, spins08)
        np.testing.assert_allclose(e_ising / 8.0 + bias + offset, e_qubo, rtol=0, atol=1e-9)

        opt_e = int(e_ising.min())
        rng = np.random.default_rng(2026)
        # Stress probe all invalid occupancy families (0,0), (0,1), (1,0), (2,1), (1,2), (2,2), (3,1)
        for m_cnt, n_cnt in ((0, 0), (0, 1), (1, 0), (2, 1), (1, 2), (2, 2), (3, 1)):
            for _ in range(40):
                b = np.zeros(208, dtype=np.int64)
                if m_cnt > 0:
                    b[rng.choice(156, size=m_cnt, replace=False)] = 1
                if n_cnt > 0:
                    b[156 + rng.choice(52, size=n_cnt, replace=False)] = 1
                sp = np.concatenate([2 * b - 1, [1]])
                pe = int(round(float(-sp @ mat @ sp)))
                self.assertGreaterEqual(pe - opt_e, 20, msg=f"Gap violation at ({m_cnt},{n_cnt}): {pe - opt_e}")

    def test_q1_design_matrix_permutation_invariant_and_leakage_free(self):
        comp = np.array(
            [
                ["La", "Ti", "NO2"],
                ["Sr", "Ti", "O3"],
                ["Ba", "Ta", "NO2"],
                ["Ca", "Nb", "FO2"],
            ],
            dtype=object,
        )
        prop_c = ("P01", "P02", "P03", "P04", "P05", "P06", "P07", "P08", "P09")
        x1, n1 = build_design_matrix(comp, prop_c, True, True)
        perm = np.array([2, 0, 3, 1])
        x2, n2 = build_design_matrix(comp[perm], prop_c, True, True)
        self.assertEqual(n1, n2)
        self.assertEqual(x1.shape, (4, 71))
        np.testing.assert_allclose(x1[perm], x2, rtol=0, atol=1e-12)
        self.assertTrue(np.isfinite(x1).all())

    def test_v21_experiment_tables_complete_and_consistent(self):
        import csv
        t2_csv = V21_TRACK2_DIR / "controlled_mean_summary.csv"
        self.assertTrue(t2_csv.exists())
        with t2_csv.open("r", encoding="utf-8") as fh:
            rows2 = list(csv.DictReader(fh))
        by_vs = {(r["variant"], r["space"]): r for r in rows2}
        # Verify HGB determinism theorem at max_features=1.0
        self.assertAlmostEqual(
            float(by_vs[("A_58d_single_mf1.0", "ALL_02")]["mae_mean"]),
            float(by_vs[("E_58d_bag5_mf1.0", "ALL_02")]["mae_mean"]),
            places=12,
        )
        self.assertAlmostEqual(
            float(by_vs[("B_74d_single_mf1.0", "ALL_02")]["mae_mean"]),
            float(by_vs[("F_74d_bag5_mf1.0", "ALL_02")]["mae_mean"]),
            places=12,
        )
        # Verify Track 1 and Track 3 deliverables exist and show no SPQC submissions in V2.1
        pref = json.loads((V21_TRACK3_DIR / "spqc_preflight_proposal.json").read_text(encoding="utf-8"))
        self.assertFalse(pref["spqc_submission_executed_in_v2_1"])
        self.assertTrue((V21_TRACK1_DIR / "posthoc_03_historical_summary.csv").exists())
        self.assertTrue((V21_TRACK1_DIR / "conformal_calibration_02.json").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
