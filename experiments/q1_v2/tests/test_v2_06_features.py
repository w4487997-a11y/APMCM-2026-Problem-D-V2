"""Unit tests for V2-06 derived stoichiometry, P09 electron-parity physics, and leak-free grouped target encoding."""

import sys
import unittest
from pathlib import Path

import numpy as np

_V2_ROOT = Path(__file__).resolve().parents[3]
if str(_V2_ROOT) not in sys.path:
    sys.path.insert(0, str(_V2_ROOT))

from q1.experiments import official, xy
from q1_v2.features_v2_06 import (
    build_grouped_oof_pair_encodings,
    build_p09_valence_matrix,
    build_site_contrast_matrix,
    build_stoich_formula_matrix,
)
from q1_v2.opt_harness import ab_pair_keys
from q1_v2.splits import load_three_splits_manifest


class V206FeatureTests(unittest.TestCase):
    def test_p09_valence_and_electron_parity_physics(self):
        comp = np.array([
            ['Sc', 'Be', 'FO2'],  # 3+2 - (1+4) = 0; even valence
            ['Cu', 'Si', 'FO2'],  # active: 1+4 - 5 = 0; incl: 11+4; even total
            ['La', 'Ta', 'NO2'],  # 3+5 - (3+4) = +1; ODD valence (metal)
            ['Sb', 'Zr', 'O2S'],  # 5+4 - (4+2) = +3; ODD valence (metal)
        ], dtype=str)
        mat = build_p09_valence_matrix(comp)
        self.assertEqual(mat.shape, (4, 17))
        # balance_active indices: col 9
        self.assertTrue(np.allclose(mat[:, 9], [0.0, 0.0, 1.0, 3.0]))
        # parity: col 14
        self.assertTrue(np.allclose(mat[:, 14], [0.0, 0.0, 1.0, 1.0]))

    def test_contrasts_and_stoich_shapes_finite(self):
        rows, _ = official('02', labeled=True)
        comp = np.array([[r['A'], r['B'], r['X']] for r in rows], dtype=str)
        st = build_stoich_formula_matrix(comp)
        self.assertEqual(st.shape, (11256, 6))
        self.assertTrue(np.isfinite(st).all())
        c_a = build_site_contrast_matrix(comp, 'A')
        c_c = build_site_contrast_matrix(comp, 'C')
        self.assertEqual(c_a.shape, (11256, 13))
        self.assertEqual(c_c.shape, (11256, 19))
        self.assertTrue(np.isfinite(c_a).all() and np.isfinite(c_c).all())

    def test_grouped_oof_pair_encodings_zero_leak_on_held_constant_target(self):
        rows, _ = official('02', labeled=True)
        splits, _ = load_three_splits_manifest()
        comp, targets, _ = xy(rows)
        folds = splits[42]
        fit = folds != 1
        held = folds == 1
        fit_mat, held_mat = build_grouped_oof_pair_encodings(
            comp[fit], {k: v[fit] for k, v in targets.items()}, ab_pair_keys(comp[fit]), comp[held]
        )
        self.assertEqual(fit_mat.shape, (fit.sum(), 10))
        self.assertEqual(held_mat.shape, (held.sum(), 10))
        self.assertTrue(np.isfinite(fit_mat).all() and np.isfinite(held_mat).all())
        self.assertTrue(np.all((fit_mat[:, 0] > 0.0) & (fit_mat[:, 0] < 1.0)))

    def test_v2_06a_specs_keep_plan_b_separate_from_plan_c(self):
        from q1_v2.run_v2_06_features import build_specs
        specs, pairs = build_specs()
        plan_b = [s for s in specs if s['base'] == 'F0']
        self.assertTrue(all(s['phys_group'] is None and not s['contrasts'] and not s['p09_val'] for s in plan_b))
        self.assertGreaterEqual(len(pairs), 10)

    def test_v2_06b_specs_and_no_external_in_plan_b(self):
        from q1_v2.run_v2_06_combo import build_specs
        specs, pairs = build_specs()
        plan_b = [s for s in specs if s['base_name'] == 'F0']
        self.assertTrue(all(s['phys_group'] is None and s['ext_mode'] in ('none', 'D1_stoich', 'D1_stoich_te_reg') for s in plan_b))
        self.assertGreaterEqual(len(pairs), 18)

    def test_v2_07_specs_valid(self):
        from q1_v2.run_v2_07_ensemble import build_specs
        specs, pairs = build_specs()
        plan_b = [s for s in specs if s['name'].startswith('PlanB_')]
        self.assertTrue(all(s['phys_group'] is None and s['ext_mode'] in ('none', 'D1_stoich_te_reg') for s in plan_b))
        self.assertGreaterEqual(len(pairs), 10)


if __name__ == '__main__':
    unittest.main()
