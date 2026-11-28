"""Unit tests for SPQC preflight and spin decoding invariants."""

from __future__ import annotations

import unittest
import numpy as np

from spqc.spqc_runner import (
    POOL_SPECS,
    _load_pool_axes,
    decode_spins_array,
    file_sha256,
    load_ising_csv,
    preflight_pool,
)


class TestSpqcRunner(unittest.TestCase):
    def _build_oracle_spin(self, pool: str, ref_val: int) -> np.ndarray:
        spec = POOL_SPECS[pool]
        g1, b_elems, ref_idx, _ = _load_pool_axes(spec)
        oa, ob, ox = spec["oracle_tuple"]
        idx1 = g1.index((oa, ox))
        idx2 = spec["group1_size"] + b_elems.index(ob)
        s = np.full(spec["spins"], -ref_val, dtype=np.int8)
        s[ref_idx] = ref_val
        s[idx1] = ref_val
        s[idx2] = ref_val
        return s

    def test_preflight_offline_all_pools(self):
        for pool in ("07", "08", "11", "12"):
            res = preflight_pool(pool, check_remote=False)
            self.assertTrue(res["sdk_int8_preflight_exact"])
            self.assertEqual(res["reference_spin_index"], res["spins"] - 1)

    def test_pool_08_and_12_identical_matrix_and_axes(self):
        s8 = file_sha256(POOL_SPECS["08"]["dir"] / "ising_hardware_int8.csv")
        s12 = file_sha256(POOL_SPECS["12"]["dir"] / "ising_hardware_int8.csv")
        self.assertEqual(s8, s12)
        g8, b8, r8, m8 = _load_pool_axes(POOL_SPECS["08"])
        g12, b12, r12, m12 = _load_pool_axes(POOL_SPECS["12"])
        self.assertEqual(g8, g12)
        self.assertEqual(b8, b12)
        self.assertEqual(r8, r12)
        self.assertGreater(int(m8.sum()), int(m12.sum()))

    def test_decode_spin_flip_invariance_and_invalid_filtering(self):
        for pool, expected_e in (("07", -10510), ("08", -14310)):
            J = load_ising_csv(POOL_SPECS[pool]["dir"] / "ising_hardware_int8.csv")
            s_pos = self._build_oracle_spin(pool, 1)
            s_neg = self._build_oracle_spin(pool, -1)
            bad_onehot = s_pos.copy()
            bad_onehot[0] = 1  # two active variables in group 1

            arr = np.vstack([s_pos, s_neg, bad_onehot])
            rep_e = -((arr.astype(np.int64) @ J) * arr.astype(np.int64)).sum(axis=1).astype(np.float64)
            res = decode_spins_array(pool, arr, reported_energies=rep_e)
            self.assertEqual(res["raw_samples"], 3)
            self.assertEqual(res["one_hot_samples"], 2)
            self.assertEqual(res["legal_samples"], 2)
            self.assertEqual(res["oracle_hits"], 2)
            self.assertEqual(res["min_raw_ising_energy"], expected_e)
            self.assertEqual(res["max_reported_energy_diff"], 0.0)
            self.assertEqual(res["best_legal_candidate"]["id"], "13153")

    def test_pool_12_legality_filtering(self):
        # Construct an assignment present in 08 but absent from blind subset 12.
        g8, b8, ref8, m8 = _load_pool_axes(POOL_SPECS["08"])
        _, _, _, m12 = _load_pool_axes(POOL_SPECS["12"])
        only_in_08 = np.argwhere(m8 & (~m12))[0]
        s = np.full(209, -1, dtype=np.int8)
        s[ref8] = 1
        s[int(only_in_08[0])] = 1
        s[156 + int(only_in_08[1])] = 1
        d8 = decode_spins_array("08", s.reshape(1, -1))
        d12 = decode_spins_array("12", s.reshape(1, -1))
        self.assertEqual(d8["legal_samples"], 1)
        self.assertEqual(d12["one_hot_samples"], 1)
        self.assertEqual(d12["legal_samples"], 0)


if __name__ == "__main__":
    unittest.main()
